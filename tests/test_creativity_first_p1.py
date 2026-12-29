"""Focused verification for P1 Creativity-First refactoring."""

from __future__ import annotations

from runtime.interaction_candidates import pose_specification_for_family
from runtime.interaction_runtime import CreationMode, InteractionRuntime
from runtime.leg_separation_runtime import POSE_FAMILIES
from runtime.workflow_runner import PersistentWorkflowRunner


FOUR_CHINESE_CASES = (
    "设计一个冷漠的都市异能少女，银色短发，拿着怀表",
    "设计一个热情的赛博格男法师，红发，穿风衣，戴单边眼镜",
    "画一个元气满满的森林弓箭手少女，绿发双马尾",
    "设计一个撑着油纸伞的水墨风女剑客",
)


def test_default_pose_specs_remove_open_palm_outward_cliche() -> None:
    right_hands = set()
    for family, spec in POSE_FAMILIES.items():
        if spec.leg_crossing_risk == "FORBIDDEN":
            continue
        pose = pose_specification_for_family(family)
        assert "open palm outward" not in pose["right_hand_gesture"].lower()
        assert "open palm outward" not in pose["left_hand_gesture"].lower()
        right_hands.add(pose["right_hand_gesture"])
    assert len(right_hands) >= 5


def test_four_non_succubus_requests_diverge_structurally(tmp_path) -> None:
    runtime = InteractionRuntime(tmp_path)
    hair_structures = set()
    costumes = set()
    palettes = set()
    poses = set()
    for text in FOUR_CHINESE_CASES:
        resp = runtime.create_session(text, CreationMode.AI_DECIDE)
        session = runtime.load_session(resp.session_id)
        dna = session.final_design["design_dna"]
        hair_structures.add(dna["hair_structure"])
        costumes.add(dna["costume_topology"])
        palettes.add(dna["palette_family"])
        poses.add(dna["pose_family"])
        image_prompt = session.compiled_prompt["image_request"]["prompt_text"]
        assert text in image_prompt
        assert "2D anime lineart" in image_prompt
        assert "Source: human_explicit" not in image_prompt
        assert "Priority: HARD" not in image_prompt
        assert "Leg Crossing Risk:" not in image_prompt
        if "男法师" in text:
            assert "skirt" not in image_prompt.lower()
            assert "twin tail" not in image_prompt.lower()
            assert "skirt" not in str(dna).lower()
        if "双马尾" in text:
            assert "medium directional layers" not in image_prompt.lower()
            assert "asymmetric long layers" not in image_prompt.lower()
    assert len(hair_structures) >= 3
    assert len(costumes) >= 3
    assert len(palettes) >= 3
    assert len(poses) >= 3


def test_llm_authored_creative_brief_and_candidates_drive_image_prompt(tmp_path) -> None:
    brief = {
        "concept_hook": "Rain-soaked ink-wash swordswoman carrying a cracked vermilion oiled-paper umbrella whose ribs conceal a slender blade.",
        "face_and_expression": "Cool narrow turquoise-ink anime eyes, composed half-lidded gaze, faint melancholic smirk.",
        "hair_design": "Jet-black low-tied hair with crisp uneven hime side locks and a single ivory hairpin.",
        "silhouette_and_proportion": "Tall slender vertical silhouette anchored by the wide umbrella canopy on the right and flowing asymmetric sleeve on the left.",
        "costume_architecture": "Ivory short wrap collar under an ink-black asymmetric haori-cut cropped jacket, vermilion waist cord, and split wide pleated dark trousers.",
        "iconic_anchor": "Vermilion oiled-paper umbrella with weathered ink calligraphy motifs and a concealed sword hilt handle.",
        "palette_and_materials": "60% matte ink-black, 30% warm rice-paper ivory, 10% vivid vermilion accent; crisp matte silk and lacquered wood contrast.",
        "pose_and_body_language": "Right hand resting the umbrella handle over her shoulder, left hand lightly fingering the vermilion waist cord, calm sideways gaze.",
    }
    candidates = [
        {
            "id": "ink_umbrella_01",
            "title_zh": "残伞藏锋",
            "title_en": "Concealed Blade Umbrella",
            "summary": "Ink-wash swordswoman whose vermilion umbrella anchors the silhouette.",
            "primary_anchor": brief["iconic_anchor"],
            "design_dna": {
                "silhouette_family": "vertical ink scroll silhouette",
                "hair_structure": "low-tied jet black hair with hime side locks",
                "costume_topology": "asymmetric cropped haori wrap and split wide trousers",
                "footwear_category": "soft split-toe martial boots",
                "pose_family": "OFFSET_NON_OVERLAPPING_STANCE",
                "palette_family": "ink black, rice-paper ivory, and vermilion accent",
            },
            "creative_brief": brief,
        }
    ]
    runner = PersistentWorkflowRunner(tmp_path)
    resp = runner.start_workflow(
        "设计一个撑着油纸伞的水墨风女剑客",
        CreationMode.AI_DECIDE,
        character_candidates=candidates,
        creative_brief=brief,
    )
    assert resp.generation_ready is True
    session = runner.runtime.load_session(resp.session_id)
    assert session.final_design["design_source"] == "llm_authored"
    req = session.compiled_prompt["image_request"]
    assert req["design_source"] == "llm_authored"
    assert req["transparent_background"] is True
    assert "vermilion oiled-paper umbrella" in req["prompt_text"].lower()
    assert "genuinely transparent background" in req["prompt_text"].lower()
    assert "tapered_hourglass_frame" not in req["prompt_text"]
    assert "## HARD DESIGN SPECIFICATION" not in req["prompt_text"]


def test_explicit_scene_disables_transparent_background_in_image_request(tmp_path) -> None:
    runtime = InteractionRuntime(tmp_path)
    resp = runtime.create_session("设计一个撑着油纸伞的水墨风女剑客，背景是烟雨江南石桥", CreationMode.AI_DECIDE)
    session = runtime.load_session(resp.session_id)
    req = session.compiled_prompt["image_request"]
    assert req["transparent_background"] is False
    assert "烟雨江南石桥" in req["prompt_text"]
    assert "genuinely transparent background" not in req["prompt_text"].lower()


def test_p15_image_prompt_relaxes_stiff_a_stance_and_deduplicates_brief_and_filters_castle_avoid(tmp_path) -> None:
    duplicate_hook = "Adult succubus, ivory swept ceramic horns and lavender sculpted bob."
    brief = {
        "concept_hook": duplicate_hook,
        "face_and_expression": "Mature amused amber gaze.",
        "hair_design": "  adult succubus, ivory swept ceramic horns and lavender sculpted bob  ",
        "costume_architecture": "Pearlescent lilac cropped bodice and high-slit aquamarine wrap.",
        "iconic_anchor": "Crescent mother-of-pearl fan.",
        "palette_and_materials": "Pearl lilac, turquoise, and pale gold.",
        "pose_and_body_language": "Relaxed hip-shifted stance, one hand resting on waist.",
    }
    candidates = [
        {
            "id": "succubus_p15_01",
            "title_zh": "珍珠魅影",
            "title_en": "Pearl Succubus",
            "summary": "Adult succubus with sculpted lavender bob.",
            "primary_anchor": brief["iconic_anchor"],
            "design_dna": {
                "silhouette_family": "curved vertical silhouette",
                "hair_structure": "lavender sculpted bob",
                "costume_topology": "cropped bodice with high-slit wrap",
                "footwear_category": "barefoot_ankle_structure",
                "pose_family": "ASYMMETRIC_WEIGHT_STANCE",
                "palette_family": "pearl lilac, turquoise, pale gold",
                "background_family": "clean gradient architecture",
            },
            "creative_brief": brief,
        }
    ]
    runner = PersistentWorkflowRunner(tmp_path)
    resp = runner.start_workflow(
        "画一个魅魔角色，要求有魅魔角，体现魅力，性感暴露但是不涉黄",
        CreationMode.AI_DECIDE,
        character_candidates=candidates,
        creative_brief=brief,
    )
    assert resp.generation_ready is True
    session = runner.runtime.load_session(resp.session_id)
    req = session.compiled_prompt["image_request"]
    image_prompt = req["prompt_text"]
    audit_prompt = req["audit_prompt_text"]

    assert image_prompt.lower().count("ivory swept ceramic horns and lavender sculpted bob") == 1
    assert "natural weight shift" in image_prompt
    assert "avoid stiff symmetrical A-stance" in image_prompt
    assert "uncrossed legs" in image_prompt
    assert "cleanly separated in independent lanes" not in image_prompt
    assert "no castle, cathedral" not in image_prompt.lower()
    assert "## HARD DESIGN SPECIFICATION" in audit_prompt

    forward_pose = pose_specification_for_family("FORWARD_STEP_NON_CROSSING")
    assert "loose active fingers" not in forward_pose["left_hand_gesture"].lower()


def test_p15_alpha_cleanup_removes_exterior_haze_while_preserving_sheer_and_edge_subject() -> None:
    from PIL import Image
    from runtime.alpha_cleanup import clean_exterior_alpha

    width, height = 64, 64
    img = Image.new("RGBA", (width, height), (255, 255, 255, 5))
    px = img.load()

    # Exterior low-alpha haze gradient (1..20) connected to border.
    for y in range(height):
        for x in range(width):
            px[x, y] = (240, 240, 245, 1 + ((x + y) % 20))

    # Opaque subject frame centered in image.
    for y in range(16, 48):
        for x in range(16, 48):
            px[x, y] = (180, 120, 140, 255)

    # Interior disconnected sheer fabric pockets (alpha=120 and alpha=15).
    for y in range(24, 34):
        for x in range(24, 34):
            px[x, y] = (60, 40, 70, 120)
    for y in range(36, 42):
        for x in range(28, 38):
            px[x, y] = (50, 30, 60, 15)

    # 1px antialiasing rim directly adjacent to opaque subject (alpha=18).
    px[15, 30] = (180, 120, 140, 18)

    # High-alpha edge-touching hair/boot pixels at top border (alpha=65).
    for x in range(30, 35):
        for y in range(0, 8):
            px[x, y] = (40, 30, 35, 65)

    cleaned, report = clean_exterior_alpha(
        img,
        flood_threshold=24,
        solid_threshold=160,
        edge_keep_threshold=12,
    )
    cpx = cleaned.load()

    # Corners and exterior haze cleared to pure transparent (0, 0, 0, 0).
    for corner in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)):
        assert cpx[corner[0], corner[1]] == (0, 0, 0, 0)
    assert cpx[5, 5] == (0, 0, 0, 0)
    assert report["solid_pixel_delta"] == 0
    assert report["cleared_pixels"] > 0

    # Disconnected interior sheer fabric preserved pixel-for-pixel.
    assert cpx[28, 28] == (60, 40, 70, 120)
    assert cpx[32, 38] == (50, 30, 60, 15)

    # 1px antialiasing rim next to solid subject preserved pixel-for-pixel.
    assert cpx[15, 30] == (180, 120, 140, 18)

    # Edge-touching high-alpha hair/boot pixels preserved pixel-for-pixel.
    assert cpx[32, 0] == (40, 30, 35, 65)
    assert cpx[32, 4] == (40, 30, 35, 65)


def test_p2_ssr_gacha_rendering_baseline_avoids_flat_tv_anime_look(tmp_path) -> None:
    runtime = InteractionRuntime(tmp_path)
    resp = runtime.create_session("设计一个成年女性角色，成熟妩媚，高级露肤剪裁", CreationMode.AI_DECIDE)
    session = runtime.load_session(resp.session_id)
    image_prompt = session.compiled_prompt["image_request"]["prompt_text"]

    assert "delicate tinted fine 2D anime lineart" in image_prompt
    assert "luminous modern gacha cel-painterly hybrid shading" in image_prompt
    assert "warm peach-blush subsurface shadow edges" in image_prompt
    assert "jewel-like anime eyes" in image_prompt
    assert "flat TV-anime model sheet look" in image_prompt

    assert "flat-to-lightly-graded" not in image_prompt
    assert "sharp shadow shapes" not in image_prompt
    assert "non-glossy anime skin planes" not in image_prompt


def test_p2_four_game_styles_differentiate_real_rendering_treatments() -> None:
    from runtime.game_style_runtime import CharacterDesignContext, project_game_style, resolve_game_style
    from runtime.regional_style_runtime import PromptCompiler

    compiler = PromptCompiler()
    expected_markers = {
        "genshin_impact": ("cool lavender", "porcelain-clear"),
        "zenless_zone_zero": ("street-graphic", "neon-tinted"),
        "wuthering_waves": ("cool-slate", "chiaroscuro"),
        "neverness_to_everness": ("dusk-tinted", "chrome-glass"),
    }
    treatments: set[str] = set()
    for style_id, markers in expected_markers.items():
        profile = resolve_game_style(style_id)
        assert profile is not None
        fragment = project_game_style(profile, CharacterDesignContext())
        assert len(fragment.instructions) == 8
        slots = {rule["slot"] for rule in fragment.rules}
        assert {"SKIN_RENDERING", "MATERIAL_SPECULAR", "LOCAL_CONTRAST"}.issubset(slots)

        bundle = compiler.compile(
            character_visual_style="modern gacha character",
            character_identity="adult woman; lavender bob; poised stance",
            game_style_fragment=fragment,
        )
        image_prompt = bundle.image_prompt
        assert "Rendering treatment: " in image_prompt
        treatment_line = next(line for line in image_prompt.splitlines() if "Rendering treatment: " in line)
        treatments.add(treatment_line)
        for marker in markers:
            assert marker in treatment_line.lower(), f"Missing {marker!r} for {style_id}: {treatment_line}"

        # Explicit skin_rendering preference must drop the SKIN_RENDERING slot.
        overridden = project_game_style(
            profile,
            CharacterDesignContext(explicit_rendering_preferences={"skin_rendering": "matte"}),
        )
        assert not any(rule["slot"] == "SKIN_RENDERING" for rule in overridden.rules)
        assert any(item["slot"] == "SKIN_RENDERING" and item["status"] == "dropped" for item in overridden.dropped_rules)

    assert len(treatments) == 4


def test_p25_game_style_replaces_default_lead_and_avoids_self_contradiction() -> None:
    from runtime.game_style_runtime import CharacterDesignContext, project_game_style, resolve_game_style
    from runtime.regional_style_runtime import PromptCompiler

    compiler = PromptCompiler()
    default_prompt = compiler.compile(
        character_visual_style="modern gacha character",
        character_identity="adult woman; copper braid; poised stance",
    ).image_prompt
    assert "warm peach-blush subsurface shadow edges" in default_prompt

    def _compile_style(style_id: str) -> str:
        frag = project_game_style(resolve_game_style(style_id), CharacterDesignContext())
        return compiler.compile(
            character_visual_style="modern gacha character",
            character_identity="adult woman; copper braid; poised stance",
            game_style_fragment=frag,
        ).image_prompt

    zzz = _compile_style("zenless_zone_zero")
    assert zzz.startswith("Original full-body stylish urban-streetwear 2D anime action-gacha")
    assert "sculpted graphic hair chunks" in zzz
    assert "overly wispy Korean semi-realistic painterly rendering" in zzz
    assert "flowing translucent hair highlights" not in zzz
    assert "hard cartoon cel-blocks" not in zzz

    wuwa = _compile_style("wuthering_waves")
    assert "post-apocalyptic cinematic" in wuwa
    assert "oversaturated neon pop-art colors" in wuwa
    assert "flowing translucent hair highlights" not in wuwa

    nte = _compile_style("neverness_to_everness")
    assert "Japanese-anime-style 2D gacha" in nte
    assert "heavy Korean semi-realistic oil-painterly rendering" in nte
    assert "flowing translucent hair highlights" not in nte

    genshin = _compile_style("genshin_impact")
    assert "fantasy-RPG gacha" in genshin
    assert "dark muddy shadows" in genshin
    assert "flowing translucent hair highlights" not in genshin


def test_p26_anti_western_gacha_guardrails_in_skill_and_image_prompt() -> None:
    from pathlib import Path
    from runtime.game_style_runtime import CharacterDesignContext, project_game_style, resolve_game_style
    from runtime.regional_style_runtime import PromptCompiler

    skill_text = (Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8")
    assert "shaved undercut" in skill_text
    assert "voluptuous" in skill_text
    assert "comic-inspired" in skill_text
    assert "<= 250 English words" in skill_text

    compiler = PromptCompiler()
    marker = "Western comic or Western action-game facial and body proportions"
    default_prompt = compiler.compile(
        character_visual_style="modern gacha character",
        character_identity="adult woman; sleek hairstyle; poised stance",
    ).image_prompt
    assert marker in default_prompt
    for style_id in ("genshin_impact", "zenless_zone_zero", "wuthering_waves", "neverness_to_everness"):
        frag = project_game_style(resolve_game_style(style_id), CharacterDesignContext())
        prompt = compiler.compile(
            character_visual_style="modern gacha character",
            character_identity="adult woman; sleek hairstyle; poised stance",
            game_style_fragment=frag,
        ).image_prompt
        assert marker in prompt, f"Missing anti-western avoid marker for {style_id}"
