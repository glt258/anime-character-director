# anime-character-director

**Current release: `v1.4.0` · `ANIME_CHARACTER_DIRECTOR = RELEASED`**

Design an original 2D game character in Codex. Describe one memorable detail, choose how much you want to direct, and let the Skill turn the idea into a full-body illustration with `$imagegen`.

用一句话说出角色最值得记住的地方。你可以让 AI 完成设计，也可以亲自挑选轮廓、服装与动作，再由 Codex 生成完整立绘。

[Quick start / 快速上手](#quick-start) · [Installation / 安装](#installation) · [Changelog / 更新记录](CHANGELOG.md)

## v1.4.0 · Creativity-First

> 她捏着一只黄铜怀表，像在等某个人的最后一分钟。铜橘色高马尾麻花辫，钴蓝短西装，单腿黑丝，微错步站立。

The Skill writes a `CreativeBrief` and can propose distinct character and art directions. Python carries the original request through compilation, locks explicit choices and checks technical constraints. A prop or gesture can reach the image prompt even when the extractor has no matching field.

模型先设计角色，再把创意简报和候选方向交给 Python。即使某个细节没有命中提取规则，用户原文仍会进入生图提示词。明确指定的服装、道具和姿态优先于自动建议。

- **Two prompts / 双轨提示词** — `PromptBundle.prompt` records the design for review. `image_request["prompt_text"]` gives ImageGen the visual instructions. 审计记录保留约束与来源，生图端读到的是精炼的画面描述。
- **SSR rendering / 默认二游质感** — Fine tinted lines, layered jewel-like irises, translucent skin and soft rim light. 默认画法用细彩线、柔和明暗过渡和材质反光，减少生硬平涂与油亮高光。
- **Pose / 自然站姿** — Weight shifts onto one leg and hands have a job, such as holding a watch chain or catching a coat hem. 以重心、错步和握持动作减少对称站姿与悬空张手，保留双腿不交叉的要求。

## Same Character × Four Game Rendering Styles Showcase（同角色四游戏画风实测）

One timekeeper brief, four rendering profiles. Each run used the same candidate and runtime seed, with three local style references for the selected game. Compare the hair highlights, jacket folds and light along the legs. These are original generated characters. Only the finished cutouts are included here.

四张图共用同一份怀表角色简报、候选和运行时种子，每次切换游戏画风及对应的三张本地参考图。点击图片查看透明底原尺寸立绘。

| 原神 · Genshin Impact | 绝区零 · Zenless Zone Zero | 鸣潮 · Wuthering Waves | 异环 · Neverness to Everness |
|:---:|:---:|:---:|:---:|
| [![Warm gold trim and pale shadows](docs/assets/readme/v1.4-showcase/case01_genshin.png)](docs/assets/readme/v1.4-showcase/case01_genshin.png) | [![Graphic folds and magenta rim light](docs/assets/readme/v1.4-showcase/case02_zzz.png)](docs/assets/readme/v1.4-showcase/case02_zzz.png) | [![Muted copper hair and cool slate shadows](docs/assets/readme/v1.4-showcase/case03_wuwa.png)](docs/assets/readme/v1.4-showcase/case03_wuwa.png) | [![Violet-blue satin and soft luminous skin](docs/assets/readme/v1.4-showcase/case04_nte.png)](docs/assets/readme/v1.4-showcase/case04_nte.png) |
| 暖金细线、明亮浅影 | 硬朗色块、霓虹边光 | 冷灰暗部、细腻过渡 | 紫蓝柔光、轻透衣摆 |
| `genshin_impact` | `zenless_zone_zero` | `wuthering_waves` | `neverness_to_everness` |

In one shuffled review, the reviewer matched all four images. Zenless Zone Zero was the clearest match. Genshin Impact and Neverness to Everness were easier to confuse. The watch and braid carried across all four, while coat length, ornaments and framing varied.

一次打乱顺序的盲评中，四张都猜对了，只有绝区零达到高置信。原神与异环较容易混淆。四张均保留了怀表和铜橘色辫发，未见参考角色的兽耳或角，但衣摆、饰件和留白仍有变化。

<details>
<summary>Another original design · 异环画风的另一位原创角色</summary>

A separate text-only style run pairs porcelain horns and translucent teal gauze with a closed pearl fan. 这张独立样例只使用文字风格配置，便于观察瓷角、翼膜与薄纱的材质差异。

<img src="docs/assets/readme/v1.4-showcase/case04_succubus_nte.png" width="360" alt="Original lavender-haired fantasy character with porcelain horns, violet wings and a folded fan">

</details>

### Optional local references / 可选本地参考图

Each supported profile supplies its own opening art direction and eight rendering instructions covering contours, internal edges, primary shadows, gradients, detail density, skin, reflections and local contrast. Explicit choices take priority. The packaged YAML works on its own.

1. Copy [the example config](anime-character-director.local.example.yaml) to `~/.codex/anime-character-director.local.yaml`. Set `local_assets.root` to a folder outside Git. 在仓库外准备图库，配置文件与真实图片均留在本机。
2. Put `game_style_references/manifest.json` and the artwork under that root. Use the [example manifest](references/local_style_references/manifest.example.json) and [schema](references/local_style_references/manifest.schema.json) for IDs, relative paths, dimensions and hashes. 按示例填写真实图片信息，路径相对于图库目录。
3. Run `py -3.11 -m runtime.style_references inspect-all` from the repository root. 检查图库后，在请求里加上“按鸣潮画风”等风格要求。

In `auto` mode a valid selection enables `yaml_plus_local_references`. The Skill passes the selected images to ImageGen with the prompt (three by default, four maximum). Missing or invalid selections fall back to YAML with a diagnostic. Set `local_references.reference_conditioning_mode` to `yaml_only` for a text-only comparison.

默认每次选取三张可用参考图，随提示词一起送入生图工具。图片用于指导画法，角色身份仍由当前简报决定。可通过 `image_request["used_local_references"]` 和 `image_request["reference_image_paths"]` 核对实际选择。[Reference guide / 接入说明](references/local_style_references/README.md)

### Transparent PNG cleanup / 透明底去噪

With Pillow installed, run this from the repository root. The example keeps the input PNGs and writes cleaned copies to a separate directory.

```powershell
py -3.11 scripts/clean_transparent_alpha.py --input ./outputs/raw --output ./outputs/cleaned --json
```

The tool removes faint haze connected to the canvas border. All four showcase runs reported `solid_pixel_delta == 0`. Inspect fine hair and sheer edges against a contrasting background as well.

工具只清理与画布边界连通的低透明度残留。四张示例的实心像素数均未变化。极淡的发丝、薄纱与丝袜边缘仍需对照原图复核。[CLI details / 参数说明](scripts/README.md)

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

**Shared request**

```text
画一个魅魔角色，要求有魅魔角，体现魅力，性感暴露但是不涉黄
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

Example: “设计一个冷静的都市幻想少女，QUICK 模式直接生成。”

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
Use anime-character-director in QUICK mode to design and generate a cyber-fantasy girl character.
```

```text
用 anime-character-director 的 QUICK 模式设计一个冷静的都市幻想少女，直接生成最终立绘。
```

### AI_DECIDE

```text
Use anime-character-director in AI_DECIDE mode. Design a fast-moving engineer-themed girl, but avoid literal mechanic props.
```

```text
用 anime-character-director 的 AI_DECIDE 模式设计一个高速行动的工程师主题少女，但不要把职业字面化成扳手和工具。
```

### USER_DECIDE

```text
Use anime-character-director in USER_DECIDE mode. I want to co-design a non-human female character.
```

```text
用 anime-character-director 的 USER_DECIDE 模式设计一个非人女性角色，我想逐步参与选择。
```

USER_DECIDE 的可见流程是：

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

For example, `不要粉色长发` means:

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
