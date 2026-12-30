"""Tests for v1.5 Character Canon freeze/load and Same-Character variant compilation."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

from PIL import Image
import pytest

from runtime.character_canon import (
    CharacterCanonError,
    compile_same_character_request,
    freeze_canon_from_session,
    freeze_character_canon,
    load_character_canon,
)
from runtime.interaction_runtime import CreationMode, InteractionRuntime


def _make_png(path: Path, size: tuple[int, int] = (32, 48), color: tuple[int, int, int, int] = (140, 90, 170, 255)) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGBA", size, color).save(path, format="PNG")
    return path


def _sample_brief() -> dict[str, str]:
    return {
        "concept_hook": "Midnight biker courier in her own plum-ivory racing colors.",
        "face_and_expression": "Refined East Asian gacha anime face with luminous jade eyes and confident smile.",
        "hair_design": "High smoky lavender ponytail with split bangs, cheek locks, and lime lightning hair clasp.",
        "silhouette_and_proportion": "Tall feminine adult anime hourglass proportions with slim waist and slender limbs.",
        "costume_architecture": "Cropped plum leather biker jacket with ivory racing panels, exposed waist, asymmetric hot pants, and tall moto boots.",
        "iconic_anchor": "Closed ivory motorcycle helmet with plum sweep and lime lightning stripe.",
        "palette_and_materials": "60% plum leather, 30% ivory racing panels, 10% lime accent.",
    }


def test_freeze_load_lineage_and_tamper_detection(tmp_path: Path) -> None:
    src_img = _make_png(tmp_path / "outputs" / "biker_master.png", (64, 96))
    canon_root = tmp_path / "canons"

    canon, json_path = freeze_character_canon(
        canon_root=canon_root,
        character_id="midnight_biker",
        character_name="Midnight Biker",
        master_image_path=src_img,
        canon_version="v1",
        game_style_id="zenless_zone_zero",
        original_user_input="画一位赛博街头机车女骑手，按绝区零画风",
        creative_brief=_sample_brief(),
    )
    assert json_path.is_file()
    assert Path(canon.master_image_path).is_file()
    assert canon.master_image_width == 64 and canon.master_image_height == 96
    assert canon.game_style_id == "zenless_zone_zero"

    reloaded = load_character_canon(json_path.parent)
    assert reloaded.character_id == "midnight_biker"
    assert reloaded.master_image_sha256 == canon.master_image_sha256
    assert reloaded.creative_brief["hair_design"] == _sample_brief()["hair_design"]

    # Refuses silent overwrite of an existing approved version.
    with pytest.raises(CharacterCanonError, match="already exists"):
        freeze_character_canon(
            canon_root=canon_root,
            character_id="midnight_biker",
            character_name="Midnight Biker",
            master_image_path=src_img,
            canon_version="v1",
        )

    # New version preserves lineage without touching v1.
    v1_1, _ = freeze_character_canon(
        canon_root=canon_root,
        character_id="midnight_biker",
        character_name="Midnight Biker",
        master_image_path=src_img,
        canon_version="v1.1",
        previous_canon="midnight_biker:v1",
    )
    assert v1_1.lineage["previous_canon"] == "midnight_biker:v1"

    # Tampering with master_character.png fails closed on load.
    _make_png(Path(canon.master_image_path), (64, 96), color=(10, 20, 30, 255))
    with pytest.raises(CharacterCanonError, match="SHA-256 mismatch"):
        load_character_canon(json_path)


def test_freeze_from_session_extracts_brief_and_game_style(tmp_path: Path) -> None:
    rt = InteractionRuntime(tmp_path / "sessions")
    brief = _sample_brief()
    resp = rt.create_session(
        "画一位赛博街头机车女骑手，按绝区零画风",
        CreationMode.AI_DECIDE,
        creative_brief=brief,
    )
    session_json = tmp_path / "sessions" / resp.session_id / "session.json"
    master_png = _make_png(tmp_path / "biker.png")

    canon, _ = freeze_canon_from_session(
        session_json_path=session_json,
        master_image_path=master_png,
        canon_root=tmp_path / "canons",
        character_id="midnight_biker",
        character_name="Midnight Biker",
    )
    assert canon.game_style_id == "zenless_zone_zero"
    assert canon.lineage["source_session_id"] == resp.session_id
    assert "smoky lavender ponytail" in canon.creative_brief["hair_design"]


def test_four_same_character_variants_preserve_identity_and_route_changes(tmp_path: Path) -> None:
    src_img = _make_png(tmp_path / "biker.png", (64, 96))
    canon, _ = freeze_character_canon(
        canon_root=tmp_path / "canons",
        character_id="midnight_biker",
        character_name="Midnight Biker",
        master_image_path=src_img,
        game_style_id="zenless_zone_zero",
        creative_brief=_sample_brief(),
    )

    # 1. Pose variant: locks costume & prop, changes pose, transparent=True.
    pose_req = compile_same_character_request(
        canon,
        variant_type="pose_variant",
        variant_request="Resting helmet over one hip while leaning forward with a playful wave",
        include_style_references=False,
    )
    assert pose_req.task_type == "pose_variant"
    assert pose_req.canon_id == "midnight_biker:v1"
    assert pose_req.transparent_background is True
    assert pose_req.reference_image_paths == (canon.master_image_path,)
    assert "Costume architecture (strictly locked to Image 1):" in pose_req.prompt_text
    assert "Signature prop/anchor" in pose_req.prompt_text
    assert "ONLY CHANGE — New Pose Variant:" in pose_req.prompt_text
    assert "uncrossed legs" in pose_req.prompt_text

    # 2. Expression variant: default bust framing, keeps costume/hair, changes expression.
    expr_req = compile_same_character_request(
        canon,
        variant_type="expression_variant",
        variant_request="Flustered shy blush with averted gaze and one hand near collar",
        include_style_references=False,
    )
    assert expr_req.task_type == "expression_variant"
    assert expr_req.reference_metadata["framing"] == "bust"
    assert "bust-up portrait standee framing" in expr_req.prompt_text
    assert "ONLY CHANGE — Expression Variant:" in expr_req.prompt_text

    # 3. Outfit variant: locks face/hair/body, explicitly unlocks old costume!
    outfit_req = compile_same_character_request(
        canon,
        variant_type="outfit_variant",
        variant_request="Summer beach skin: sleek plum-and-lime asymmetrical swimsuit with sheer white beach cardigan and strappy sandals",
        include_style_references=False,
    )
    assert outfit_req.task_type == "outfit_variant"
    assert "Outfit swap rule:" in outfit_req.prompt_text
    assert "Costume architecture (strictly locked to Image 1):" not in outfit_req.prompt_text
    assert "Hair design (strictly locked):" in outfit_req.prompt_text
    assert "ONLY CHANGE — New Outfit / Skin Variant:" in outfit_req.prompt_text
    assert "drop or replace theme-mismatched handheld props/weapons" in outfit_req.prompt_text
    assert "instead of copy-pasting the exact pose and prop-holding arm from Image 1" in outfit_req.prompt_text
    assert "copy-pasting the exact pose and mismatched handheld prop from Image 1" in outfit_req.prompt_text

    # 4. Turnaround view: three_view_sheet defaults to clean studio sheet (transparent=False); back_view defaults to transparent=True.
    sheet_req = compile_same_character_request(
        canon,
        variant_type="turnaround_view",
        variant_request="Aligned front, side, and back turnaround sheet",
        view_mode="three_view_sheet",
        include_style_references=False,
    )
    assert sheet_req.transparent_background is False
    assert "three aligned full-body views side by side" in sheet_req.prompt_text

    back_req = compile_same_character_request(
        canon,
        variant_type="turnaround_view",
        variant_request="Clean full-body back view showing jacket back stripes and ponytail",
        view_mode="back_view",
        include_style_references=False,
    )
    assert back_req.transparent_background is True
    assert "ONLY CHANGE — Back View Standee:" in back_req.prompt_text


def test_dual_channel_reference_ordering_puts_identity_master_first(tmp_path: Path) -> None:
    # Build a tiny isolated local style reference library fixture.
    asset_root = tmp_path / "assets"
    style_dir = asset_root / "game_style_references" / "zenless_zone_zero"
    style_img = _make_png(style_dir / "zzz_01.png", (40, 60), color=(20, 40, 60, 255))
    import hashlib
    sha = hashlib.sha256(style_img.read_bytes()).hexdigest()
    manifest = {
        "schema_version": "local_style_reference_manifest_v1",
        "library_version": "v1",
        "games": {
            "zenless_zone_zero": {
                "references": [
                    {
                        "id": "zzz_ref_01",
                        "game_style_id": "zenless_zone_zero",
                        "canonical_character_id": "zenless_zone_zero:sample",
                        "character_name": "Sample",
                        "gender_presentation": "female",
                        "nonhuman_level": "human",
                        "relative_path": "zenless_zone_zero/zzz_01.png",
                        "sha256": sha,
                        "width": 40,
                        "height": 60,
                        "source_type": "official",
                        "official_verified": True,
                        "roles": ["overall_character_art"],
                        "quality_rank": 5,
                        "source_page": "https://example.invalid/p",
                        "source_file_url": "https://example.invalid/f.png",
                        "selection_reason": ["fixture"],
                    }
                ]
            }
        },
    }
    (asset_root / "game_style_references" / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    master = _make_png(tmp_path / "master.png", (64, 96))
    canon, _ = freeze_character_canon(
        canon_root=tmp_path / "canons",
        character_id="midnight_biker",
        character_name="Midnight Biker",
        master_image_path=master,
        game_style_id="zenless_zone_zero",
        creative_brief=_sample_brief(),
    )
    req = compile_same_character_request(
        canon,
        variant_type="outfit_variant",
        variant_request="Evening cyberpunk cocktail dress",
        include_style_references=True,
        max_style_references=1,
        asset_root=asset_root,
    )
    assert len(req.reference_image_paths) == 2
    assert Path(req.reference_image_paths[0]).resolve() == Path(canon.master_image_path).resolve()
    assert Path(req.reference_image_paths[1]).resolve() == style_img.resolve()
    roles = req.reference_metadata["reference_roles_by_path"]
    assert roles[0]["role"] == "identity_master"
    assert roles[1]["role"] == "style_rendering_only"
    assert req.reference_metadata["reference_conditioning_mode"] == "canon_plus_style_references"
    assert "Image 1 is the approved master character reference (highest priority)" in req.prompt_text
    assert "Images 2+ are secondary game rendering style references only" in req.prompt_text


def test_character_canon_cli_freeze_and_variant(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    cli = root / "scripts" / "character_canon_cli.py"
    master = _make_png(tmp_path / "master.png", (48, 72))
    brief_path = tmp_path / "brief.json"
    brief_path.write_text(json.dumps(_sample_brief()), encoding="utf-8")

    freeze_out = subprocess.check_output(
        [
            sys.executable,
            str(cli),
            "freeze",
            "--canon-root",
            str(tmp_path / "canons"),
            "--character-id",
            "midnight_biker",
            "--character-name",
            "Midnight Biker",
            "--master-image",
            str(master),
            "--brief-json",
            str(brief_path),
            "--game-style",
            "zenless_zone_zero",
        ],
        text=True,
        encoding="utf-8",
    )
    freeze_data = json.loads(freeze_out)
    canon_path = freeze_data["canon_path"]
    assert Path(canon_path).is_file()

    out_req = tmp_path / "variant_req.json"
    var_out = subprocess.check_output(
        [
            sys.executable,
            str(cli),
            "variant",
            "--canon",
            canon_path,
            "--variant-type",
            "outfit_variant",
            "--request",
            "Casual off-duty street hoodie and pleated mini skirt",
            "--no-style-refs",
            "--output-json",
            str(out_req),
        ],
        text=True,
        encoding="utf-8",
    )
    var_data = json.loads(var_out)
    assert out_req.is_file()
    assert var_data["task_type"] == "outfit_variant"
    assert var_data["canon_id"] == "midnight_biker:v1"
    assert len(var_data["reference_image_paths"]) == 1


def test_rear_lookback_and_open_back_requests_replace_front_facing_clauses(tmp_path: Path) -> None:
    master = _make_png(tmp_path / "succubus.png", (64, 96))
    canon, _ = freeze_character_canon(
        canon_root=tmp_path / "canons",
        character_id="pearl_succubus",
        character_name="Pearl Succubus",
        master_image_path=master,
        game_style_id="neverness_to_everness",
        creative_brief=_sample_brief(),
    )

    lookback_req = compile_same_character_request(
        canon,
        variant_type="pose_variant",
        variant_request="半展折扇轻遮唇角妩媚回眸（不交叉腿）",
        include_style_references=False,
    )
    assert lookback_req.reference_metadata["is_rear_or_lookback"] is True
    assert "readable front-facing character presentation" not in lookback_req.prompt_text
    assert "Keep the front silhouette readable" not in lookback_req.prompt_text
    assert "anatomically coherent rear three-quarter character presentation" in lookback_req.prompt_text
    assert "backs of both thighs, knees, calves, and heels" in lookback_req.prompt_text
    assert "impossible 180-degree spine twist" in lookback_req.prompt_text
    assert "front-facing knees or toes attached to a rear-facing torso" in lookback_req.prompt_text

    open_back_req = compile_same_character_request(
        canon,
        variant_type="outfit_variant",
        variant_request="暗紫丝绒金链高开叉露背晚礼服",
        include_style_references=False,
    )
    assert open_back_req.reference_metadata["is_rear_or_lookback"] is True
    assert "readable front-facing character presentation" not in open_back_req.prompt_text
    assert "Anatomically coherent rear three-quarter poise" in open_back_req.prompt_text

    frontal_req = compile_same_character_request(
        canon,
        variant_type="pose_variant",
        variant_request="双手轻叉腰自信正面微笑站姿",
        include_style_references=False,
    )
    assert frontal_req.reference_metadata["is_rear_or_lookback"] is False
    assert "readable front-facing character presentation" in frontal_req.prompt_text
    assert "one natural frontal anatomical axis" in frontal_req.prompt_text
    assert "impossible 180-degree spine twist" in frontal_req.prompt_text


def test_skill_documents_v15_mandatory_torso_axis_anatomy_gate() -> None:
    skill_text = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8")
    assert "Mandatory Post-Generation Anatomy & Torso-Axis Gate" in skill_text
    assert "Torso-Pelvis-Leg Facing Consistency" in skill_text
    assert "ANATOMY_FAIL" in skill_text
