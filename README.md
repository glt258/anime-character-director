# Anime Character Director

Design original 2D game characters in Codex. Start with a single detail, choose how much you want to direct, and generate a full-body illustration with `$imagegen`.

[Quick start](#quick-start) · [Installation](#installation) · [What's new in v1.5.0](#whats-new-in-v150) · [What's new in v1.4.0](#whats-new-in-v140) · [Changelog](CHANGELOG.md)

## One approved character, full asset suite (v1.5.0)

Freeze any approved standee as a SHA-256 verified **Character Canon**, then generate consistent **pose variants, expression busts, outfit skins, back views, and aligned three-view turnaround sheets** without losing the character's face, hair, ornaments, or rendering style.

### Original biker character — Zenless Zone Zero style (1 master → 4 consistent assets)

| Approved Master | New Pose | Expression Bust | Summer Skin | Back View |
|:---:|:---:|:---:|:---:|:---:|
| [![Master biker standee](docs/assets/readme/v1.5-showcase/biker_master.png)](docs/assets/readme/v1.5-showcase/biker_master.png) | [![Helmet on shoulder pose variant](docs/assets/readme/v1.5-showcase/biker_pose.png)](docs/assets/readme/v1.5-showcase/biker_pose.png) | [![Shy collar-tug expression bust](docs/assets/readme/v1.5-showcase/biker_expression.png)](docs/assets/readme/v1.5-showcase/biker_expression.png) | [![Summer beach skin](docs/assets/readme/v1.5-showcase/biker_summer_skin.png)](docs/assets/readme/v1.5-showcase/biker_summer_skin.png) | [![Full-body back view](docs/assets/readme/v1.5-showcase/biker_back_view.png)](docs/assets/readme/v1.5-showcase/biker_back_view.png) |
| Canon `v1` master | `pose_variant` | `expression_variant` | `outfit_variant` | `turnaround_view` (`back_view`) |

### Original star astrologer — Genshin Impact style (master, expression, winter skin & turnaround sheet)

| Approved Master | Expression Bust | Winter Velvet Skin |
|:---:|:---:|:---:|
| [![Master star astrologer standee](docs/assets/readme/v1.5-showcase/astrologer_master.png)](docs/assets/readme/v1.5-showcase/astrologer_master.png) | [![Gentle mysterious smile bust](docs/assets/readme/v1.5-showcase/astrologer_expression.png)](docs/assets/readme/v1.5-showcase/astrologer_expression.png) | [![Winter velvet gala skin](docs/assets/readme/v1.5-showcase/astrologer_winter_skin.png)](docs/assets/readme/v1.5-showcase/astrologer_winter_skin.png) |

[![Aligned front, side, and back turnaround sheet](docs/assets/readme/v1.5-showcase/astrologer_turnaround.png)](docs/assets/readme/v1.5-showcase/astrologer_turnaround.png)

## What's new in v1.5.0

- **Character Canon freeze & tamper protection.** `runtime/character_canon.py` and `scripts/character_canon_cli.py` freeze an approved standee into a versioned `character_canon.json` + SHA-256 verified `master_character.png` without overwriting prior versions (`v1`, `v1.1`, `v2`).
- **Four Same-Character variant modes.** Generate `pose_variant`, `expression_variant` (`bust` / `three_quarter` / `full_body`), `outfit_variant` (drops theme-mismatched props and chooses a fresh skin-fitting stance rather than copy-pasting the master pose), and `turnaround_view` (`back_view` or aligned `three_view_sheet`).
- **Dual-channel reference ordering.** `CompiledImageRequest` always places `master_character.png` first as `identity_master` and optionally appends a secondary game-style reference as `style_rendering_only`, keeping character identity locked while preserving the chosen game's rendering finish.
- **Anti-Western drift & torso-axis anatomy guardrails.** Concise East Asian commercial gacha brief discipline (`<= 250` words) prevents hero-shooter/vintage drift; rear/look-back/open-back requests automatically replace front-facing clauses with anatomically coherent rear 3/4 alignment, paired with a mandatory post-generation torso-pelvis-leg facing check.

```powershell
# Freeze an approved master standee as Character Canon v1
py -3.11 scripts/character_canon_cli.py freeze --canon-root ./canons --character-id star_duchess --character-name "Star Duchess" --master-image ./master.png --game-style genshin_impact

# Compile a Same-Character outfit skin or three-view turnaround request
py -3.11 scripts/character_canon_cli.py variant --canon ./canons/star_duchess/v1 --variant-type outfit_variant --request "Winter velvet starlight gala dress"
py -3.11 scripts/character_canon_cli.py variant --canon ./canons/star_duchess/v1 --variant-type turnaround_view --view-mode three_view_sheet --request "Front, side, and back turnaround sheet"
```

## One character, four rendering styles

> A timekeeper slips one hand into her pocket. From the other, a brass watch hangs by a fine chain. She looks up as if someone’s last minute has just run out.

| Genshin Impact | Zenless Zone Zero | Wuthering Waves | Neverness to Everness |
|:---:|:---:|:---:|:---:|
| [![Warm gold trim and pale shadows](docs/assets/readme/v1.4-showcase/case01_genshin.png)](docs/assets/readme/v1.4-showcase/case01_genshin.png) | [![Graphic folds and magenta rim light](docs/assets/readme/v1.4-showcase/case02_zzz.png)](docs/assets/readme/v1.4-showcase/case02_zzz.png) | [![Muted copper hair and cool slate shadows](docs/assets/readme/v1.4-showcase/case03_wuwa.png)](docs/assets/readme/v1.4-showcase/case03_wuwa.png) | [![Violet-blue satin and soft luminous skin](docs/assets/readme/v1.4-showcase/case04_nte.png)](docs/assets/readme/v1.4-showcase/case04_nte.png) |
| Warm gold trim and pale shadows | Bold shapes and neon rim light | Cool shadows and muted copper | Violet light and sheer fabric |

Each illustration uses the same character brief, candidate and runtime seed. We changed the rendering profile and supplied three local references from the selected game. Select an image to see the full-size transparent PNG.

In a blind review, one reviewer matched all four images to their games. Zenless Zone Zero was the clearest match. Genshin Impact and Neverness to Everness were easier to confuse. The braid and watch stayed consistent, while the coat length, accessories and framing varied.

<details>
<summary>Another original design in the Neverness to Everness style</summary>

This example uses the text profile alone. Compare the reflections on the porcelain horns and pearl fan with the light passing through the teal gauze.

<img src="docs/assets/readme/v1.4-showcase/case04_succubus_nte.png" width="360" alt="Original lavender-haired fantasy character with porcelain horns, violet wings and a folded fan">

</details>

## What's new in v1.4.0

- **Creativity-First design.** The model writes a `CreativeBrief` and proposes character and art directions. Python preserves your original request and explicit choices, including details that have no dedicated field.
- **Two prompts.** `PromptBundle.prompt` records the design for review. ImageGen receives the concise visual instructions in `image_request["prompt_text"]`.
- **SSR rendering.** The default style uses fine tinted lines, layered jewel-like irises, translucent skin and soft rim light.
- **Natural poses.** A shift in weight or a purposeful gesture, such as pinching a watch chain or catching a coat hem, gives the character a more relaxed stance while keeping the legs uncrossed.

### Optional local references

Each profile sets the initial art direction and supplies eight rendering instructions covering contours, internal edges, primary shadows, gradients, detail density, skin, reflections and local contrast. Your explicit choices take priority. All four profiles work with the bundled YAML alone.

| Game | Profile ID |
|---|---|
| Genshin Impact | `genshin_impact` |
| Zenless Zone Zero | `zenless_zone_zero` |
| Wuthering Waves | `wuthering_waves` |
| Neverness to Everness | `neverness_to_everness` |

1. Copy [the example config](anime-character-director.local.example.yaml) to `~/.codex/anime-character-director.local.yaml`. Set `local_assets.root` to a folder outside Git.
2. Create a `game_style_references` directory under that root. Put your artwork and `manifest.json` there. Follow the [example manifest](references/local_style_references/manifest.example.json) and [schema](references/local_style_references/manifest.schema.json) for IDs, relative paths, dimensions and hashes.
3. From the repository root, run `py -3.11 -m runtime.style_references inspect-all`. Then name a style in your request, such as “Render the timekeeper in the style of Wuthering Waves.”

In `auto` mode, a valid selection enables `yaml_plus_local_references`. The Skill sends the selected images to ImageGen with the prompt (three by default, four maximum). If no usable references are available, the runtime falls back to YAML and records the reason. Set `local_references.reference_conditioning_mode` to `yaml_only` for a text-only comparison.

Check `image_request["used_local_references"]` and `image_request["reference_image_paths"]` to see which images were selected. [Local reference guide](references/local_style_references/README.md)

### Transparent PNG cleanup

With Pillow installed, run this command from the repository root to write cleaned copies to a separate directory.

```powershell
py -3.11 scripts/clean_transparent_alpha.py --input ./outputs/raw --output ./outputs/cleaned --json
```

The tool removes faint haze connected to the canvas border. All four showcase runs reported `solid_pixel_delta == 0`. Compare fine hair and sheer fabric against the originals on a contrasting background. [CLI details](scripts/README.md)

## Gallery

The following four earlier results from Generation Quality Benchmark v2 cover urban fantasy, dynamic mechanical, non-human, and warm memory/archive directions.

| USER_DECIDE replay / urban fantasy | AI_DECIDE / mechanical action |
|---|---|
| ![Urban fantasy character](docs/assets/readme/hero_a_urban_fantasy.png) | ![Dynamic mechanical character](docs/assets/readme/hero_b_mechanical_dynamic.png) |
| USER_DECIDE replay / non-human | USER_DECIDE replay / warm memory |
| ![Non-human character](docs/assets/readme/hero_c_nonhuman.png) | ![Warm memory character](docs/assets/readme/hero_d_warm_memory.png) |

These are benchmark artifacts selected for visual range, not a claim that one mode wins every category.

## From Template Collapse to Structured Diversity: Before/After Showcase

When the same request went through `AI_DECIDE`, `QUICK`, and `USER_DECIDE`, the old pipeline still converged on similar long hair, curved horns, sexy footwear, hand-near-face poses, and gothic spaces despite the different decision flows. This exposed design-space collapse rather than a rendering-only problem.

**Shared request (translated from Chinese)**

```text
Draw a charismatic adult succubus with distinctive horns and a revealing but non-explicit outfit.
```

### Before — Different modes, same visual attractor

These three images are real outputs from the same human acceptance test; they document cross-mode template convergence before the fix.

| AI_DECIDE | QUICK | USER_DECIDE |
|---|---|---|
| <img src="docs/assets/readme/diversity-before/ai-decide.png" alt="Before AI_DECIDE succubus" width="220"> | <img src="docs/assets/readme/diversity-before/quick.png" alt="Before QUICK succubus" width="220"> | <img src="docs/assets/readme/diversity-before/user-decide.png" alt="Before USER_DECIDE succubus" width="220"> |

### After — Structured visual divergence

The new `DesignDNA + PoseDNA + BackgroundDNA` pipeline separates high-level character identity from executable structural fields, allowing one semantic request to produce multiple structurally valid visual solutions.

| P1 | P2 | P3 strict E2E | Repaired P4 |
|---|---|---|---|
| <img src="docs/assets/readme/diversity-after/p1.png" alt="P1 diverse succubus" width="220"> | <img src="docs/assets/readme/diversity-after/p2.png" alt="P2 diverse succubus" width="220"> | <img src="docs/assets/readme/diversity-after/p3-strict-e2e.png" alt="P3 strict E2E diverse succubus" width="220"> | <img src="docs/assets/readme/diversity-after/p4-repaired.png" alt="Repaired P4 diverse succubus" width="220"> |
| Short side-sweep hair · tall flat boots · plum/copper · open stance | High ponytail · barefoot ankle jewelry · oxblood/ivory · forward step | Braided medium side mass · combat boots · deep teal/crimson · relaxed low hands · minimal stage | Layered bob · tailored trousers · platform footwear · violet/graphite · repaired architecture |

Together, these results show differences in hairstyle, horn topology, costume and lower-body structure, footwear category, upper-body action, pose, wing vocabulary, and background space. The system aims to reduce structural repetition, detect cross-run design collisions, preserve explicit visual constraints, and support targeted repair of failed fields; it does not guarantee that every generation will be completely different or fully compliant.

This is not merely a negative-prompt patch. The current pipeline separates character design, cross-run novelty checking, visual specification constraints, post-generation QA, and targeted repair:

```text
User Request
→ Explicit Constraint Extraction
→ Human-Owned Constraint Locking
→ DesignDNA / PoseDNA / BackgroundDNA
→ CrossRunNoveltyGuard
→ Visual Specification Contract
→ Image Generation
→ VisualAdherenceCritic
→ AdherenceDispositionPolicy
→ Targeted Repair
```

All images are existing real acceptance artifacts; `P3 strict E2E` used the complete `PromptBundle.prompt`, and `Repaired P4` is the final artifact after repair.

## What is anime-character-director?

It is one Codex Skill for original commercial 2D anime/gacha character creation. It is not an independent Agent, server, external LLM wrapper, or image API.

The Skill helps with character identity, silhouette, costume architecture, pose, species read, explicit constraints, visual direction, and final illustration generation. The default visual language is `contemporary commercial gacha anime`, not generic anime, photorealism, western realism, or a generic 3D-render aesthetic.

## Three Creation Modes

### QUICK

`Fastest path from idea to image.`

Give the Skill a character brief. It automatically fills the design, compiles the prompt, calls `$imagegen`, and runs the quality audit with minimal interaction.

Best for quick concepts, brainstorming, and fast first images.

### AI_DECIDE

`Full design reasoning, with the AI making the design decisions.`

The Skill runs the full Character Direction, Art Direction, and Visual Preference pipeline, generates contextual options, and makes the unresolved design decisions automatically before calling `$imagegen`.

Best when you want more complete design reasoning without selecting every checkpoint. In Generation Quality Benchmark v2, AI_DECIDE achieved the strongest overall average quality; it does not always win every dimension.

### USER_DECIDE

`Co-design the character through Codex native interactive UI.`

USER_DECIDE uses Codex `request_user_input` for native selectable options. It supports `Other` / Custom, recommendation acceptance, delegation, BACK, and restart continuation while preserving one persistent workflow. After each click, the Skill advances automatically.

The normal flow does not require typing `A/B/C`, `SELECT`, `continue`, `resume`, or a session id.

Best when you have strong preferences about hair, palette, outfit, pose, footwear, body language, or non-human traits.

## Quick Start

Use the Skill directly in Codex; this repository does not define a separate CLI.

### QUICK

```text
Use anime-character-director in QUICK mode to draw a calm urban fantasy heroine with a brass pocket watch.
```

### AI_DECIDE

```text
Use anime-character-director in AI_DECIDE mode. Design an engineer who moves at high speed. Suggest her profession through the cut of her clothes and leave out the tools.
```

### USER_DECIDE

```text
Use anime-character-director in USER_DECIDE mode. Give me several directions for a non-human heroine and let me choose her silhouette, palette and pose.
```

In `USER_DECIDE`, you make choices at each stage before generation.

```text
User Prompt
    ↓
Character Direction
    ↓
Codex Native Selection UI
    ↓
Art / Visual Direction
    ↓
Visual Preferences
    ↓
Validated Prompt
    ↓
Codex built-in $imagegen
    ↓
Post-generation Quality Audit
```

## Generation Quality Benchmark v2

Generation Quality Benchmark v2 is internal release evidence with status `COMPLETE_WITH_REPLAYED_USER_DECIDE_DISCLOSURE`.

- `12 / 12` comparable primary generations completed.
- Four characters × three modes: QUICK, AI_DECIDE, USER_DECIDE.
- The runtime freeze remained unchanged; no benchmark regeneration was used.
- `0 / 12` crossed-leg default.
- `0 / 12` black stockings.
- `0 / 12` high heels.
- `0 / 12` soft-girl template collapse.
- Character C non-human constraint failure: `0 / 3`.
- `4 / 12` images had hands that could not be fully audited because of occlusion; occlusion was not counted as PASS.

Mode conclusion: AI_DECIDE achieved the highest overall average; higher-intervention USER_DECIDE rows showed stronger Identity / Pose in B/C; low-intervention USER_DECIDE on D was close to AI_DECIDE; no single mode won every category.

The final comparison used fresh autonomous QUICK / AI_DECIDE runs. USER_DECIDE rows use previously recorded real-human selections replayed under the frozen benchmark runtime. They are not four new live USER_DECIDE sessions. Native UI authenticity is separately covered by `NATIVE_INTERACTION_UI_HUMAN_ACCEPTANCE_V1` evidence and runtime tests.

LoRA conclusion: `LORA_NOT_PRIMARY_BOTTLENECK`. The benchmark does not support the claim that simply continuing to step1000 will solve the main issues; it also does not claim that step500 or current LoRA training is perfect or finished forever.

See the [full Benchmark v2 Summary](docs/BENCHMARK_V2_SUMMARY.md). The detailed benchmark report remains an internal workspace artifact and is intentionally not required for GitHub users.

## What v1 Solves

### Commercial anime style lock

The default contract is `contemporary commercial gacha anime`, with anime abstraction, readable silhouette, character-specific costume architecture, controlled materials, and a commercial playable-character presentation.

### Native interaction and persistent workflow

USER_DECIDE uses Codex native UI. The workflow supports restart continuation, BACK, Custom / Other, recommendation acceptance, delegation, stale-answer protection, and one persistent `WorkflowRun` without exposing internal ids to normal users.

### Explicit constraints

The system preserves positive constraints, prohibited attributes, atomic prohibitions, compound prohibitions, archetype prohibitions, pose, footwear, and species constraints.

For example, the request “Avoid long pink hair” rules out one combination.

```text
avoid pink long hair
NOT (pink AND long hair)
```

It does not become `no pink + no long hair`, and it does not create positive `hair_color` or `hair_style_family` fields.

### Pose and footwear de-template

The default does not force crossed legs, black stockings, or high heels. Footwear and legwear remain character-design variables rather than automatic genre shortcuts.

### Non-human character design

Non-human characters may change silhouette, anatomy, body mass, limbs, feet, tail, and species read. The target is not merely “human girl + ears + tail”.

### Post-generation anatomy audit

After generation, the quality audit checks visible fingers, hands, thumbs, palms, wrists, arm connections, limbs, torso continuity, legs, ankles, feet, and object grip. Occlusion may produce `NOT_FULLY_AUDITABLE`; it cannot silently become PASS.

## Known Limitations

- Human character design still shows some visual-prior and template bias.
- Silver / white hair appears more often than desired.
- Open standing poses remain common.
- Short boots and exposed-leg silhouettes remain relatively frequent.
- Some splash-art compositions rely heavily on background montage or generated signage.
- Hand anatomy can be difficult to fully audit when occluded.
- High-level interaction does not automatically eliminate base-model visual priors.

These are known post-v1 research limits, not hidden failures or v1 blockers.

## Architecture

```text
Codex
  ↓
anime-character-director Skill
  ↓
Mode Router
  ├─ QUICK
  ├─ AI_DECIDE
  └─ USER_DECIDE
       ↓
   Native Interaction UI
  ↓
Character Design Runtime
  ↓
Constraint System
  ↓
Prompt Compiler
  ↓
Codex built-in $imagegen
  ↓
Post-generation Quality Audit
```

The local Runtime owns validation, persistence, constraints, candidate resolution, PromptCompiler handoff, and fail-closed technical boundaries. The Skill orchestration owns the user-facing mode flow and the later `$imagegen` handoff.

## Quality and Safety Boundaries

- Anime 2D style remains the sole visual style hard gate.
- Explicit user requirements outrank recommendations and defaults.
- Technical anatomy failures can block delivery or enter bounded repair; aesthetic disagreement remains Human-owned.
- No external Agent, LLM API, image API, or ComfyUI pipeline is required.
- Game profiles guide rendering. Keep the character original and avoid copying a reference character's face, outfit, emblem, or silhouette.

## Installation

This repository is itself the Skill root. Clone or download it into the user-level Codex Skills directory; do not add another `skills/anime-character-director/` nesting layer.

```powershell
git clone https://github.com/glt258/anime-character-director.git "$env:USERPROFILE\.codex\skills\anime-character-director"
```

## Documentation

- [Skill contract](SKILL.md)
- [Local character-art reference interface](references/local_style_references/README.md)
- [Style reference contract](references/local_style_references/STYLE_REFERENCE_CONTRACT.md)
- [Reference conditioning integration v1](REFERENCE_CONDITIONING_INTEGRATION_V1.md)
- [Three-mode interaction guide](references/creative-modes.md)
- [Persistent interactive workflow](docs/PERSISTENT_INTERACTIVE_WORKFLOW.md)
- [Interaction architecture](docs/INTERACTION_SYSTEM.md)
- [Anatomy integrity contract](references/anatomy-integrity.md)
- [Anime Style Constitution](docs/ANIME_STYLE_CONTRACT.md)
- [Runtime & scripts boundary](scripts/README.md)
- [Benchmark v2 Summary](docs/BENCHMARK_V2_SUMMARY.md)
- [Changelog](CHANGELOG.md)

## Evolution: From Early Prototype to Current Release

These historical images are intentionally separate from the current Gallery. They document why the Skill added commercial style lock, stronger identity, pose/footwear diversification, native interaction, and compound explicit constraints.

| Early prototype | Pre-v1 current sample |
|---|---|
| ![Early prototype](docs/assets/readme/evolution/early_prototype_occupation_first.png) | ![Pre-v1 pose-bias sample](docs/assets/readme/evolution/current_pre_v1_pose_bias.png) |
| Occupation-first literalization and equipment-heavy identity. | Stronger presentation, but visible black-stocking / high-heel and pose-template bias. |

The current release Gallery above is the public comparison point: commercial gacha language, native interactive workflow, stronger non-human design, de-templated pose/footwear rules, and compound explicit constraints.

## Roadmap

The current release is stable. Post-v1 research includes silver/white-hair bias, human-character diversity, outfit-template bias, pose vocabulary expansion, face diversity, splash-montage shortcuts, controlled LoRA step1000 evaluation, and a broader 20–30 character diversity benchmark.

## License

MIT. See [LICENSE](LICENSE).
