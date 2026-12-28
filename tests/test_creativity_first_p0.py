"""Regression coverage for the creativity-first runtime handoff."""

from pathlib import Path
from types import SimpleNamespace

import pytest

from runtime.interaction_runtime import InteractionEvent, InteractionRuntime, _candidate_resolution, _visual_sheet
from runtime.regional_style_runtime import DEFAULT_REGIONAL_STYLE_POLICY, PromptCompiler, load_style_policy
from runtime.style_references import build_style_conditioning_context


@pytest.mark.parametrize("user_text", [
    "设计一个冷漠的都市异能少女，银色短发，拿着怀表",
    "设计一个热情的赛博格男法师，红发，穿风衣，戴单边眼镜",
    "画一个元气满满的森林弓箭手少女，绿发双马尾",
    "设计一个撑着油纸伞的水墨风女剑客",
])
def test_original_request_is_a_separate_prompt_section(tmp_path, user_text):
    runtime = InteractionRuntime(tmp_path)
    session = runtime.load_session(runtime.create_session(user_text).session_id)
    assert session.final_design["original_user_input"] == user_text
    assert f"## ORIGINAL USER REQUEST\n{user_text}\n" in session.compiled_prompt["prompt"]
    assert "Design DNA:" not in session.final_design["character_identity"]


def test_nonhuman_independent_dna_sync_and_explicit_priority():
    dna = {"hair_structure": "braided", "costume_topology": "coat", "palette_family": "amber",
           "background_family": "forest", "exposure_strategy": "mostly covered", "legwear_strategy": "tights",
           "leg_accessory_family": "ankle ornament", "footwear_category": "boots", "pose_family": "NARROW_SEPARATED_STANCE",
           "horn_topology": "horns"}
    sheet = _visual_sheet({"hair_color": "green", "explicit_user_fields": ["hair_color"]}, original_input="human archer",
                          prior_resolutions=[{"direction": {"design_dna": dna}}])
    variables = sheet["variables"]
    for name, value in {"hair_style_family": "braided", "outfit_direction": "coat", "dominant_palette": "amber",
                        "background_direction": "forest", "legwear_family": "tights", "leg_accessory_family": "ankle ornament",
                        "footwear_family": "boots", "pose_family": "NARROW_SEPARATED_STANCE"}.items():
        assert variables[name]["recommended"] == value
    assert variables["hair_color"]["user_selection"] == "green"
    assert variables["nonhuman_trait_level"]["recommended"] == "human-anime traits"


def test_mixed_direction_preserves_structures_and_field_choice():
    candidates = [{"id": "one", "summary": "one", "design_dna": {"hair_structure": "short", "costume_topology": "coat"}},
                  {"id": "two", "summary": "two", "design_dna": {"hair_structure": "long", "costume_topology": "robe"}}]
    event = InteractionEvent("e", "s", "g", "MIX", {"selections": ["A", "B"], "field_mix": {"outfit_direction": ["B"]}})
    direction = _candidate_resolution(SimpleNamespace(current_gate="g"), "g", event, candidates).selected_values["direction"]
    assert direction["mix"] == candidates
    assert direction["design_dna"] == {"hair_structure": "short", "costume_topology": "robe"}


def test_style_policy_and_modes_keep_global_rules_and_local_setting():
    policy = load_style_policy(Path(__file__).resolve().parents[1] / "config" / "anime_style_policy.yaml")
    assert policy["mandatory_positive"] == DEFAULT_REGIONAL_STYLE_POLICY["mandatory_positive"]
    assert policy["mandatory_negative"] == DEFAULT_REGIONAL_STYLE_POLICY["mandatory_negative"]
    prompt = PromptCompiler().compile(character_visual_style="anime", visual_context_firewall={"visual_context_firewall_applied": True}).prompt
    assert all(term in prompt.lower() for term in ("photorealism", "semi-realism", "3d-render aesthetics"))
    for setting in ("yaml_only", "disabled"):
        for kwargs in ({"creation_mode": "AI_DECIDE"}, {"mode": "QUICK"}):
            context = build_style_conditioning_context("genshin_impact", config={"mode": setting}, **kwargs)
            assert context.reference_mode == setting
