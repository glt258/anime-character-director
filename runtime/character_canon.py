"""Character Canon freeze/load and Same-Character Variant compilation (v1.5).

Lightweight, deterministic identity persistence and dual-channel reference
conditioning (master character image first for identity lock + optional
secondary game-style reference for rendering consistency). No new state
machines, hard gates, or external services.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
from typing import Any, Mapping, Sequence

try:
    from .image_request import CompiledImageRequest
    from .regional_style_runtime import _GAME_STYLE_IMAGE_DIRECTIVES
    from .style_references import (
        SUPPORTED_GAME_STYLE_IDS,
        _image_dimensions,
        _sha256,
        resolve_style_reference_bundle,
    )
except ImportError:  # pragma: no cover - direct script execution support
    from image_request import CompiledImageRequest  # type: ignore
    from regional_style_runtime import _GAME_STYLE_IMAGE_DIRECTIVES  # type: ignore
    from style_references import (  # type: ignore
        SUPPORTED_GAME_STYLE_IDS,
        _image_dimensions,
        _sha256,
        resolve_style_reference_bundle,
    )


CANON_SCHEMA_VERSION = "character_canon_v1"
SAME_CHARACTER_VARIANT_TYPES = frozenset(
    {
        "pose_variant",
        "expression_variant",
        "outfit_variant",
        "turnaround_view",
    }
)
VALID_FRAMING_MODES = frozenset({"full_body", "three_quarter", "bust"})
VALID_TURNAROUND_MODES = frozenset({"three_view_sheet", "back_view"})

_DEFAULT_SSR_LEAD = (
    "Original modern East Asian commercial 2D anime gacha game SSR character illustration. "
    "Rendered with delicate tinted fine 2D anime lineart with subtle tapered weights (never thick black manga outlines), "
    "luminous modern gacha cel-painterly hybrid shading with smooth-to-crisp shadow transitions, "
    "silky translucent anime skin with warm peach-blush subsurface shadow edges and subtle cool ambient bounce light, "
    "flowing translucent hair highlights, refined fabric sheen and delicate metallic luster, "
    "and soft directional key light with a clean subtle rim light."
)
_DEFAULT_SSR_AVOID = (
    "3D CGI render",
    "photorealism",
    "greasy oil-painted muscle sheen or realistic skin pores",
    "flat TV-anime model sheet look",
    "thick black shonen manga outlines or hard cartoon cel-blocks",
    "Western comic or Western action-game facial and body proportions, overly broad muscular shoulders, or vintage Western realistic styling",
    "realistic portrait facial planes",
    "fake magazine text, UI banners, slogans, or comic panels",
)


class CharacterCanonError(ValueError):
    """Raised when a Character Canon or Same-Character variant input is invalid."""


def _slugify(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", str(value or "").strip()).strip("_").lower()
    return cleaned or "character"


def _normalize_brief(brief: Mapping[str, Any] | None) -> dict[str, str]:
    if not isinstance(brief, Mapping):
        return {}
    allowed = (
        "concept_hook",
        "face_and_expression",
        "hair_design",
        "silhouette_and_proportion",
        "costume_architecture",
        "iconic_anchor",
        "palette_and_materials",
        "pose_and_body_language",
        "rendering_notes",
    )
    out: dict[str, str] = {}
    for key in allowed:
        val = str(brief.get(key) or "").strip()
        if val:
            out[key] = val
    return out


def _default_must_preserve(brief: Mapping[str, str]) -> tuple[str, ...]:
    items: list[str] = []
    for key, label in (
        ("face_and_expression", "Face & eyes"),
        ("hair_design", "Hair color, bangs, and silhouette"),
        ("silhouette_and_proportion", "Adult anime body proportions"),
        ("costume_architecture", "Costume architecture"),
        ("iconic_anchor", "Signature visual anchor"),
        ("palette_and_materials", "Color blocking and materials"),
    ):
        val = brief.get(key, "").strip()
        if val:
            items.append(f"{label}: {val.rstrip('.')}")
    return tuple(items)


@dataclass(frozen=True)
class CharacterCanon:
    """Frozen human-approved identity source of truth for Same-Character outputs."""

    character_id: str
    character_name: str
    canon_version: str
    master_image_path: str
    master_image_sha256: str
    master_image_width: int
    master_image_height: int
    approval_status: str = "APPROVED"
    schema_version: str = CANON_SCHEMA_VERSION
    game_style_id: str | None = None
    original_user_input: str = ""
    creative_brief: dict[str, str] = field(default_factory=dict)
    must_preserve: tuple[str, ...] = ()
    must_not_invent: tuple[str, ...] = (
        "different character face or altered eye color",
        "unintended hair color or hairstyle drift",
        "unrequested horns, animal ears, tails, or wings",
        "traits copied from secondary style reference images",
    )
    lineage: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["must_preserve"] = list(self.must_preserve)
        data["must_not_invent"] = list(self.must_not_invent)
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], *, base_dir: Path | None = None) -> "CharacterCanon":
        if not isinstance(data, Mapping):
            raise CharacterCanonError("Character Canon JSON must be an object")
        if data.get("schema_version") not in (None, CANON_SCHEMA_VERSION):
            raise CharacterCanonError(f"Unsupported canon schema_version: {data.get('schema_version')!r}")
        raw_master = str(data.get("master_image_path") or "").strip()
        if not raw_master:
            raise CharacterCanonError("Character Canon requires master_image_path")
        master_path = Path(raw_master)
        if not master_path.is_absolute() and base_dir is not None:
            master_path = (base_dir / master_path).resolve()
        else:
            master_path = master_path.resolve()
        if not master_path.is_file():
            raise CharacterCanonError(f"Master character image not found: {master_path}")
        expected_sha = str(data.get("master_image_sha256") or "").strip().lower()
        actual_sha = _sha256(master_path)
        if expected_sha and actual_sha != expected_sha:
            raise CharacterCanonError(
                f"Master character image SHA-256 mismatch for {master_path.name}: expected {expected_sha[:12]}, got {actual_sha[:12]}"
            )
        dims = _image_dimensions(master_path)
        if dims is None:
            raise CharacterCanonError(f"Master character image is not a valid PNG/JPEG/WEBP: {master_path}")
        width = int(data.get("master_image_width") or dims[0])
        height = int(data.get("master_image_height") or dims[1])
        if (width, height) != dims:
            raise CharacterCanonError(
                f"Master character image dimension mismatch: expected {width}x{height}, got {dims[0]}x{dims[1]}"
            )
        raw_style = data.get("game_style_id")
        style_id = str(raw_style).strip().lower() if raw_style not in (None, "") else None
        return cls(
            character_id=str(data.get("character_id") or "").strip() or _slugify(str(data.get("character_name") or "character")),
            character_name=str(data.get("character_name") or "").strip() or "Unnamed Character",
            canon_version=str(data.get("canon_version") or "v1").strip(),
            master_image_path=str(master_path),
            master_image_sha256=actual_sha,
            master_image_width=dims[0],
            master_image_height=dims[1],
            approval_status=str(data.get("approval_status") or "APPROVED"),
            schema_version=CANON_SCHEMA_VERSION,
            game_style_id=style_id,
            original_user_input=str(data.get("original_user_input") or ""),
            creative_brief=_normalize_brief(data.get("creative_brief")),
            must_preserve=tuple(str(item).strip() for item in (data.get("must_preserve") or ()) if str(item).strip()),
            must_not_invent=tuple(str(item).strip() for item in (data.get("must_not_invent") or ()) if str(item).strip()),
            lineage=dict(data.get("lineage") or {}),
        )


def freeze_character_canon(
    *,
    canon_root: str | Path,
    character_id: str,
    character_name: str,
    master_image_path: str | Path,
    canon_version: str = "v1",
    game_style_id: str | None = None,
    original_user_input: str = "",
    creative_brief: Mapping[str, Any] | None = None,
    must_preserve: Sequence[str] | None = None,
    must_not_invent: Sequence[str] | None = None,
    previous_canon: str | None = None,
    source_session_id: str | None = None,
    overwrite: bool = False,
) -> tuple[CharacterCanon, Path]:
    """Freeze a human-approved master standee as an immutable Character Canon version."""
    src_img = Path(master_image_path).resolve()
    if not src_img.is_file():
        raise CharacterCanonError(f"Master image does not exist: {src_img}")
    dims = _image_dimensions(src_img)
    if dims is None:
        raise CharacterCanonError(f"Unsupported or unreadable image format: {src_img}")
    digest = _sha256(src_img)

    safe_char_id = _slugify(character_id or character_name)
    safe_version = re.sub(r"[^a-zA-Z0-9._-]+", "_", str(canon_version or "v1").strip()) or "v1"
    target_dir = Path(canon_root).resolve() / safe_char_id / safe_version
    canon_json_path = target_dir / "character_canon.json"
    if canon_json_path.exists() and not overwrite:
        raise CharacterCanonError(
            f"Character Canon {safe_char_id}/{safe_version} already exists; use a new canon_version (e.g. v1.1 or v2) to preserve lineage"
        )

    ext = src_img.suffix.lower() if src_img.suffix else ".png"
    master_copy = target_dir / f"master_character{ext}"
    target_dir.mkdir(parents=True, exist_ok=True)
    if src_img != master_copy:
        shutil.copy2(src_img, master_copy)

    brief = _normalize_brief(creative_brief)
    preserve_tuple = (
        tuple(str(x).strip() for x in must_preserve if str(x).strip())
        if must_preserve is not None
        else _default_must_preserve(brief)
    )
    not_invent_tuple = (
        tuple(str(x).strip() for x in must_not_invent if str(x).strip())
        if must_not_invent is not None
        else CharacterCanon.__dataclass_fields__["must_not_invent"].default  # type: ignore[assignment]
    )
    style_id = str(game_style_id).strip().lower() if game_style_id not in (None, "") else None
    lineage = {
        "previous_canon": previous_canon,
        "source_session_id": source_session_id,
        "source_master_image": str(src_img),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    canon = CharacterCanon(
        character_id=safe_char_id,
        character_name=str(character_name or safe_char_id).strip(),
        canon_version=safe_version,
        master_image_path=str(master_copy),
        master_image_sha256=digest,
        master_image_width=dims[0],
        master_image_height=dims[1],
        game_style_id=style_id,
        original_user_input=str(original_user_input or "").strip(),
        creative_brief=brief,
        must_preserve=preserve_tuple,
        must_not_invent=tuple(not_invent_tuple),
        lineage=lineage,
    )

    serialized = canon.to_dict()
    serialized["master_image_path"] = master_copy.name  # portable relative path inside version directory
    canon_json_path.write_text(json.dumps(serialized, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return canon, canon_json_path


def freeze_canon_from_session(
    *,
    session_json_path: str | Path,
    master_image_path: str | Path,
    canon_root: str | Path,
    character_id: str,
    character_name: str,
    canon_version: str = "v1",
    previous_canon: str | None = None,
    overwrite: bool = False,
) -> tuple[CharacterCanon, Path]:
    """Convenience helper to freeze a Canon directly from a completed session.json."""
    session_path = Path(session_json_path).resolve()
    if not session_path.is_file():
        raise CharacterCanonError(f"session.json not found: {session_path}")
    data = json.loads(session_path.read_text(encoding="utf-8"))
    final_design = data.get("final_design") if isinstance(data.get("final_design"), Mapping) else {}
    compiled = data.get("compiled_prompt") if isinstance(data.get("compiled_prompt"), Mapping) else {}
    brief = final_design.get("creative_brief") or data.get("creative_brief") or {}
    game_style_id = compiled.get("game_style_id") or final_design.get("game_style_id")
    original_input = str(
        final_design.get("original_user_input")
        or data.get("original_user_input")
        or ""
    ).strip()
    return freeze_character_canon(
        canon_root=canon_root,
        character_id=character_id,
        character_name=character_name,
        master_image_path=master_image_path,
        canon_version=canon_version,
        game_style_id=game_style_id,
        original_user_input=original_input,
        creative_brief=brief,
        previous_canon=previous_canon,
        source_session_id=str(data.get("session_id") or "") or None,
        overwrite=overwrite,
    )


def load_character_canon(canon_path_or_dir: str | Path) -> CharacterCanon:
    """Load and SHA-256 verify a persisted Character Canon."""
    path = Path(canon_path_or_dir).resolve()
    if path.is_dir():
        path = path / "character_canon.json"
    if not path.is_file():
        raise CharacterCanonError(f"Character Canon JSON not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    return CharacterCanon.from_dict(data, base_dir=path.parent)


def _strip_face_expression_tail(face_text: str) -> str:
    """Preserve face/eye identity while signaling expression may vary."""
    return face_text.strip().rstrip(".")


_REAR_OR_LOOKBACK_TOKENS = (
    "回眸",
    "回头",
    "背身",
    "背面",
    "露背",
    "美背",
    "over shoulder",
    "over her shoulder",
    "over the shoulder",
    "looking back",
    "look back",
    "glancing back",
    "rear three-quarter",
    "rear-side three-quarter",
    "rear view",
    "back view",
    "open back",
    "open-back",
    "bare back",
    "backless",
    "turning away",
)


def _is_rear_or_lookback_request(variant_type: str, variant_request: str, view_mode: str | None) -> bool:
    if variant_type == "turnaround_view" and view_mode == "back_view":
        return True
    if variant_type in {"expression_variant", "turnaround_view"}:
        return False
    lowered = str(variant_request or "").casefold()
    return any(token in lowered for token in _REAR_OR_LOOKBACK_TOKENS)


def _adapt_lead_for_view(lead: str, *, variant_type: str, view_mode: str, is_rear_pose: bool) -> str:
    if variant_type == "turnaround_view":
        replacement = (
            "anatomically coherent full rear-view character presentation"
            if view_mode == "back_view"
            else "aligned front, side, and rear character turnaround presentation"
        )
        return lead.replace("readable front-facing character presentation", replacement)
    if is_rear_pose:
        return lead.replace(
            "readable front-facing character presentation",
            "anatomically coherent rear three-quarter character presentation",
        )
    return lead


def compile_same_character_request(
    canon: CharacterCanon,
    *,
    variant_type: str,
    variant_request: str,
    framing: str | None = None,
    view_mode: str | None = None,
    transparent_background: bool | None = None,
    include_style_references: bool = True,
    max_style_references: int = 1,
    asset_root: str | Path | None = None,
    extra_preserve: Sequence[str] = (),
    extra_avoid: Sequence[str] = (),
) -> CompiledImageRequest:
    """Compile a dual-channel Same-Character variant CompiledImageRequest.

    Image 1 is always the character's frozen master standee (identity lock).
    Optional secondary reference(s) (default max 1, capped at 2) carry the
    game rendering style without overriding character identity.
    """
    vtype = str(variant_type or "").strip().lower()
    if vtype not in SAME_CHARACTER_VARIANT_TYPES:
        raise CharacterCanonError(
            f"Unsupported variant_type {variant_type!r}; expected one of {sorted(SAME_CHARACTER_VARIANT_TYPES)}"
        )
    req_text = str(variant_request or "").strip()
    if not req_text:
        raise CharacterCanonError("variant_request must be non-empty")

    resolved_framing = (framing or ("full_body" if vtype != "expression_variant" else "bust")).strip().lower()
    if resolved_framing not in VALID_FRAMING_MODES:
        raise CharacterCanonError(f"Unsupported framing {resolved_framing!r}; expected one of {sorted(VALID_FRAMING_MODES)}")

    resolved_view = (view_mode or "three_view_sheet").strip().lower()
    if vtype == "turnaround_view" and resolved_view not in VALID_TURNAROUND_MODES:
        raise CharacterCanonError(f"Unsupported view_mode {resolved_view!r}; expected one of {sorted(VALID_TURNAROUND_MODES)}")

    if transparent_background is None:
        resolved_transparent = not (vtype == "turnaround_view" and resolved_view == "three_view_sheet")
    else:
        resolved_transparent = bool(transparent_background)

    # Verify master image still exists on disk before handoff.
    master_path = Path(canon.master_image_path).resolve()
    if not master_path.is_file():
        raise CharacterCanonError(f"Canon master image missing: {master_path}")

    # Dual-channel reference ordering: Image 1 = identity master, Image 2..N = optional game rendering style only.
    style_refs: list[dict[str, Any]] = []
    style_ref_paths: list[str] = []
    style_id = canon.game_style_id if canon.game_style_id in SUPPORTED_GAME_STYLE_IDS else None
    capped_style_count = max(0, min(int(max_style_references), 2))
    if include_style_references and style_id and capped_style_count > 0:
        bundle = resolve_style_reference_bundle(
            style_id,
            max_images=capped_style_count,
            context={
                "canon_id": f"{canon.character_id}:{canon.canon_version}",
                "variant_type": vtype,
                "creative_brief": canon.creative_brief,
                "variant_request": req_text,
            },
            asset_root=asset_root,
        )
        if bundle.available and bundle.references:
            for ref in bundle.references[:capped_style_count]:
                style_ref_paths.append(ref.absolute_path)
                style_refs.append(
                    {
                        "path": ref.absolute_path,
                        "role": "style_rendering_only",
                        "reference_id": ref.reference_id,
                        "game_style_id": style_id,
                    }
                )

    all_ref_paths = (str(master_path), *style_ref_paths)
    role_map = [
        {
            "index": 1,
            "path": str(master_path),
            "role": "identity_master",
            "character_id": canon.character_id,
            "canon_version": canon.canon_version,
        }
    ]
    for idx, item in enumerate(style_refs, start=2):
        role_map.append({"index": idx, **item})

    # 1. Style lead + dual-channel reference contract
    is_rear_pose = _is_rear_or_lookback_request(vtype, req_text, resolved_view)
    style_directive = _GAME_STYLE_IMAGE_DIRECTIVES.get(style_id or "")
    raw_lead = str(style_directive["lead"]) if style_directive else _DEFAULT_SSR_LEAD
    lead = _adapt_lead_for_view(raw_lead, variant_type=vtype, view_mode=resolved_view, is_rear_pose=is_rear_pose)
    if style_ref_paths:
        ref_clause = (
            "Reference image roles: Image 1 is the approved master character reference (highest priority) — "
            "strictly preserve the exact same character identity, facial structure, eye color, hair color/style, and body proportions from Image 1. "
            "Images 2+ are secondary game rendering style references only (linework weight, shading contrast, material polish); "
            "never borrow any face, hair, outfit, ears, horns, or silhouette from Images 2+."
        )
    else:
        ref_clause = (
            "Reference image role: Image 1 is the approved master character reference (highest priority) — "
            "strictly preserve the exact same character identity, facial structure, eye color, hair color/style, body proportions, and rendering style from Image 1."
        )

    paragraphs: list[str] = [f"{lead} {ref_clause}"]

    # 2. MUST PRESERVE (variant-aware lock)
    brief = canon.creative_brief
    preserve_lines: list[str] = [
        f"Same character identity ({canon.character_name}, Canon {canon.canon_version}): must remain unmistakably the exact same adult female character as Image 1."
    ]
    if brief.get("face_and_expression"):
        if vtype == "expression_variant":
            preserve_lines.append(
                f"Face & eye identity (expression changes below): {_strip_face_expression_tail(brief['face_and_expression'])}."
            )
        else:
            preserve_lines.append(f"Face & eyes: {brief['face_and_expression'].rstrip('.')}.")
    if brief.get("hair_design"):
        preserve_lines.append(f"Hair design (strictly locked): {brief['hair_design'].rstrip('.')}.")
    if brief.get("silhouette_and_proportion"):
        preserve_lines.append(f"Body proportions (strictly locked): {brief['silhouette_and_proportion'].rstrip('.')}.")

    if vtype in {"pose_variant", "expression_variant", "turnaround_view"}:
        if brief.get("costume_architecture"):
            preserve_lines.append(f"Costume architecture (strictly locked to Image 1): {brief['costume_architecture'].rstrip('.')}.")
        if brief.get("iconic_anchor"):
            preserve_lines.append(f"Signature prop/anchor (preserve exact design): {brief['iconic_anchor'].rstrip('.')}.")
        if brief.get("palette_and_materials"):
            preserve_lines.append(f"Color palette & materials (strictly locked): {brief['palette_and_materials'].rstrip('.')}.")
    elif vtype == "outfit_variant":
        preserve_lines.append(
            "Outfit swap rule: keep the exact same face, eyes, hair color/style, signature head/ear ornaments, non-human traits (if any), skin tone, and adult anime body proportions from Image 1; replace ONLY the outfit, legwear, and footwear with the new skin requested below. Unless explicitly requested, drop or replace theme-mismatched handheld props/weapons from Image 1 (e.g. do not force an antique fan, weapon, or formal relic into a swimsuit skin)."
        )

    for item in extra_preserve:
        text = str(item).strip()
        if text:
            preserve_lines.append(f"Additional lock: {text.rstrip('.')}.")

    paragraphs.append("MUST PRESERVE:\n" + "\n".join(preserve_lines))

    # 3. ONLY CHANGE (variant-specific directive)
    if is_rear_pose and vtype in {"pose_variant", "outfit_variant"}:
        poise_clause = (
            "Anatomically coherent rear three-quarter poise: shoulders, upper back, spine, hips, buttocks, and the backs of both thighs, knees, calves, and heels must all face consistently away at the same angle; "
            "only the head turns comfortably (~45-60 degrees) over the near shoulder toward the viewer. "
            "Never twist the chest, navel, or front-facing knees/toes 180 degrees toward the camera while showing the back; keep both legs naturally separated and uncrossed."
        )
    else:
        poise_clause = (
            "Keep shoulders, chest, pelvis, knees, and toes aligned consistently on one natural frontal anatomical axis (no impossible torso counter-twist), "
            "with natural weight shift, relaxed hip-and-leg poise, and uncrossed legs (avoid stiff symmetrical A-stance or crossed thighs/knees/ankles)."
        )

    if vtype == "pose_variant":
        change_block = (
            f"ONLY CHANGE — New Pose Variant: {req_text.rstrip('.')}. "
            "Keep the exact same face, hair, costume, footwear, palette, and signature prop from Image 1 while updating only the stance, weight shift, arm/hand action, and subtle head/cloth motion. "
            f"{poise_clause}"
        )
    elif vtype == "expression_variant":
        framing_label = {
            "bust": "clean upper-body / bust-up portrait standee framing (head, shoulders, upper torso, and hands if expressive)",
            "three_quarter": "thigh-up three-quarter character standee framing",
            "full_body": "full-body character standee framing from head to feet",
        }[resolved_framing]
        change_block = (
            f"ONLY CHANGE — Expression Variant: {req_text.rstrip('.')}. "
            f"Use {framing_label}. Keep the exact same character face geometry, eye color, hairstyle, hair ornaments, and costume from Image 1; change ONLY facial expression, brow/eye emotion, mouth, gaze, and subtle hand/head reaction."
        )
    elif vtype == "outfit_variant":
        change_block = (
            f"ONLY CHANGE — New Outfit / Skin Variant: {req_text.rstrip('.')}. "
            "Design the new outfit cleanly in modern East Asian commercial gacha grammar (cohesive 60/30/10 color blocking, layered asymmetric cuts, refined 2D materials) while keeping the character unmistakably the exact same woman as Image 1. "
            "Use a fresh, relaxed, theme-fitting stance and natural hand interaction instead of copy-pasting the exact pose and prop-holding arm from Image 1; drop or replace any handheld prop from Image 1 that clashes with the new skin theme unless explicitly requested. "
            f"{poise_clause}"
        )
    else:  # turnaround_view
        if resolved_view == "back_view":
            change_block = (
                f"ONLY CHANGE — Back View Standee: {req_text.rstrip('.')}. "
                "Render a clean full-body rear view of the exact same character from Image 1, showing the back of her hairstyle, hair ornaments, back neckline/closures, rear skirt/coat drape, footwear heels, and silhouette with complete structural consistency. "
                "Keep shoulders, spine, hips, glutes, and the backs of both thighs, knees, calves, and heels aligned consistently away from the viewer on one continuous rear anatomical axis; never twist the chest or front legs toward the camera."
            )
        else:
            change_block = (
                f"ONLY CHANGE — Character Turnaround Sheet: {req_text.rstrip('.')}. "
                "Render three aligned full-body views side by side on the same height baseline (front view, side profile view, and rear view) of the exact same character from Image 1, maintaining exact head-to-body ratio, hairstyle, costume seams, fasteners, and prop placement across all three views."
            )
    paragraphs.append(change_block)

    # 4. Composition & background
    if resolved_transparent:
        paragraphs.append(
            "Composition & background: Standalone character illustration with comfortable margin on all sides, placed cleanly on a genuinely transparent background. "
            "Keep every pixel outside the character and carried props fully transparent (alpha 0); no halo, glow, gradient, haze, backdrop, floor, reflections, or cast shadow. "
            "Preserve fine hair, antialiased edges, and the natural partial opacity of sheer fabric. No typography, UI banners, logos, or comic panels."
        )
    else:
        paragraphs.append(
            "Composition & background: Clean neutral light studio sheet background with comfortable margin on all sides, zero environmental clutter, zero cast shadow smear, and no typography, UI banners, logos, or watermarks."
        )

    # 5. Avoid
    base_avoid = list(style_directive["avoid"]) if style_directive else list(_DEFAULT_SSR_AVOID)
    same_char_avoid: list[str] = [
        "impossible 180-degree spine twist",
        "chest and full back facing the camera simultaneously",
        "front-facing knees or toes attached to a rear-facing torso",
        "broken neck or unnatural 180-degree head twist",
    ]
    if not canon.must_not_invent:
        same_char_avoid.extend(
            (
                "different character face or altered eye color",
                "unintended hair color or hairstyle drift",
                "traits copied from secondary style reference images",
            )
        )
    if vtype == "outfit_variant":
        same_char_avoid.append("copy-pasting the exact pose and mismatched handheld prop from Image 1")
    if vtype in {"pose_variant", "outfit_variant"} and "crossed legs or overlapping ankles" not in base_avoid:
        same_char_avoid.append("crossed legs or overlapping ankles")
    for item in (*same_char_avoid, *canon.must_not_invent, *extra_avoid):
        text = str(item).strip()
        if text and text not in base_avoid:
            base_avoid.append(text)
    paragraphs.append("Avoid: " + "; ".join(base_avoid) + ".")

    prompt_text = "\n\n".join(paragraphs)
    return CompiledImageRequest(
        prompt_text=prompt_text,
        negative_text="\n".join(base_avoid),
        reference_image_paths=all_ref_paths,
        reference_metadata={
            "canon_id": f"{canon.character_id}:{canon.canon_version}",
            "character_name": canon.character_name,
            "variant_type": vtype,
            "framing": resolved_framing,
            "view_mode": resolved_view if vtype == "turnaround_view" else None,
            "is_rear_or_lookback": is_rear_pose,
            "game_style_id": style_id,
            "reference_conditioning_mode": "canon_plus_style_references" if style_ref_paths else "canon_master_only",
            "reference_roles_by_path": role_map,
            "master_image_sha256": canon.master_image_sha256,
        },
        mode="VARIANTS",
        style_game_id=style_id,
        used_yaml_profile=bool(style_id),
        used_local_references=True,
        transparent_background=resolved_transparent,
        design_source="character_canon",
        audit_prompt_text=prompt_text,
        task_type=vtype,
        canon_id=f"{canon.character_id}:{canon.canon_version}",
    )


__all__ = [
    "CANON_SCHEMA_VERSION",
    "SAME_CHARACTER_VARIANT_TYPES",
    "CharacterCanon",
    "CharacterCanonError",
    "freeze_character_canon",
    "freeze_canon_from_session",
    "load_character_canon",
    "compile_same_character_request",
]
