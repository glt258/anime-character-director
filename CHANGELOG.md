# Changelog

## v1.5.1 — 2026-12-31

**Anti-Collision Style Reference Routing & Anti-Cloning Guardrails**

### English

- **Anti-collision style reference routing (`runtime/style_references.py`).** Scores visual trait collisions (hair color, dominant palette/dress silhouette, iconic weapons/headgear, and human-only vs. `light_nonhuman` ear/horn risk) between the target character brief and local game style references. Automatically skips high-collision reference characters when contrasting same-game references exist so ImageGen learns rendering technique without cloning a reference character's identity.
- **Full target-context forwarding (`runtime/interaction_runtime.py`, `runtime/character_canon.py`).** Passes `original_user_input`, `creative_brief`, `explicit_constraints`, and v1.5 `variant_request` into the style reference router across both fresh character creation and Same-Character variant compilation.
- **Strict rendering-technique-only prompt contract (`runtime/regional_style_runtime.py`).** Replaces `"primary visual anchor"` and removes legacy `"unlocked design space"` wording allowing references to influence silhouette, costume structure, or ornaments; reframes attached style references as `"2D rendering-technique swatches ONLY"` with explicit non-cloning avoid clauses.
- **Post-generation Anti-Cloning Gate (`SKILL.md`) & tests (`tests/test_style_references.py`).** Adds a blocking `Mandatory Post-Generation Originality & Anti-Cloning Gate` (`IDENTITY_LEAKAGE_FAIL`) whenever local style references are attached, plus unit tests covering visual collision skipping and human-only nonhuman-ref penalization (528 passing tests).

### 中文

- **反向冲突风格选图（`runtime/style_references.py`）。** 在选择本地游戏画风参考图时，自动比对目标角色与参考角色的发色、主色/裙型、标志武器/头饰，以及基准人形目标对 `light_nonhuman` 参考图的防兽耳/鬼角串台风险；当同游戏存在反差参考图时自动跳过高碰撞角色，确保只学画风笔触与光影而不抄参考角色造型。
- **全链路设计上下文透传（`runtime/interaction_runtime.py`、`runtime/character_canon.py`）。** 将 `original_user_input`、`creative_brief`、`explicit_constraints` 及 v1.5 `variant_request` 完整透传至风格参考路由器，新角色立绘与同角色衍生流程均生效。
- **收紧纯渲染技法 Prompt 边界（`runtime/regional_style_runtime.py`）。** 移除旧版允许参考图影响剪影、服装结构与饰品的条款，将 `"primary visual anchor"` 收紧为 `"2D rendering-technique swatches ONLY"`，并在 `Avoid:` 明确禁止借用参考角色的五官、发髻、发卡、领口、开叉裙型、兽耳/鬼角与剪影。
- **交付前防抄袭门禁与单测（`SKILL.md`、`tests/test_style_references.py`）。** 新增 `Mandatory Post-Generation Originality & Anti-Cloning Gate`（命中串台即标记 `IDENTITY_LEAKAGE_FAIL` 阻断交付并换图重出），补充反向冲突选图与基准人形防串台单测，全量测试扩充至 528 项。

## v1.5.0 — 2026-12-30

**Same-Character Canon & Multi-Asset Production**

### English

- **Character Canon persistence (`runtime/character_canon.py`, `scripts/character_canon_cli.py`).** Freeze any human-approved standee into a versioned `character_canon.json` and SHA-256 verified `master_character.png` with lineage tracking (`v1`, `v1.1`, `v2`) and fail-closed tamper detection. Also supports `freeze_canon_from_session` to pull `creative_brief` and `game_style_id` directly from a completed `session.json`.
- **Four Same-Character variant modes.** Compile consistent `pose_variant`, `expression_variant` (`bust` / `three_quarter` / `full_body`), `outfit_variant`, and `turnaround_view` (`back_view` / aligned `three_view_sheet`) requests directly into `CompiledImageRequest` (`task_type`, `canon_id`). `outfit_variant` explicitly unlocks theme-mismatched handheld props and encourages a fresh stance instead of copy-pasting the master pose.
- **Dual-channel reference ordering.** Always places `master_character.png` first (`identity_master`, highest priority) and optionally attaches 1–2 secondary game rendering references (`style_rendering_only`), preventing identity drift while keeping the selected game style intact.
- **East Asian gacha aesthetic & anatomy guardrails.** Added concise gacha brief discipline (`<= 250` words) and anti-Western action-game/vintage proportion avoid clauses to prevent Western character-design drift. Automatically switches front-facing clauses to anatomically coherent rear 3/4 alignment for look-back/open-back/back-view requests, backed by a mandatory post-generation torso-pelvis-leg facing consistency gate in `SKILL.md`.
- **Showcase & verification.** Added 9 original Same-Character showcase assets under `docs/assets/readme/v1.5-showcase/` (no official game reference images or private configs committed) and expanded unit coverage to 526 tests.

### 中文

- **角色定案冻结与完整性保护（`runtime/character_canon.py`、`scripts/character_canon_cli.py`）。** 支持把人工批准的主立绘冻结为带版本谱系（`v1` / `v1.1` / `v2`）与 SHA-256 校验的 `character_canon.json` + `master_character.png`，默认防覆写、篡改即报错；同时支持直接从已完成的 `session.json` 一键冻结。
- **四类同角色衍生模式。** 支持编译 `pose_variant`（换姿势）、`expression_variant`（胸像/半身/全身表情差分）、`outfit_variant`（换装皮肤：自动解耦与新皮肤主题不搭的原装手持道具，并鼓励自然新站姿避免“PS 贴皮”）、`turnaround_view`（背面立绘 / 正侧背对齐三视图设定表），直接输出标准 `CompiledImageRequest`。
- **双路参考图编排。** `reference_image_paths[0]` 始终锁定角色主立绘（`identity_master`），后接 0–2 张可选游戏画风参考图（`style_rendering_only`），锁住同一个人的同时保持对应二游画风不飘移。
- **防欧美漂移与防 180° 断腰扭头保护。** 在 `SKILL.md` 与编译层加入东亚商业二游审美规范（`creative_brief <= 250` 英文词）与防欧美体型/脸型偏置条款；对回眸/露背/背面需求自动替换正面提示词为解剖一致的背侧 3/4 视角，并在 `SKILL.md` 加入交付前强制躯干-骨盆-双腿朝向一致性阻断检查。
- **展示与测试。** 新增 9 张纯原创同角色成品图至 `docs/assets/readme/v1.5-showcase/`（零官方版权参考图、零本机私有配置），全量测试扩充至 526 项。

## v1.4.0

**Creativity-First Architecture, SSR Gacha Rendering & Local Style Reference Conditioning**

### English

- **Character design.** The Skill can pass an authored `CreativeBrief`, character candidates and art directions into the workflow. The original request reaches the image prompt even when a detail escapes structured extraction. Python preserves explicit choices, session state and pose constraints.
- **Two prompt outputs.** `PromptBundle.prompt` keeps the audit record. ImageGen receives the concise `image_request["prompt_text"]`. The default SSR treatment calls for tinted fine lines, translucent skin, layered jewel-like eyes and soft rim light to reduce flat TV-style shading and oily highlights.
- **Four rendering profiles.** Genshin Impact (`genshin_impact`), Zenless Zone Zero (`zenless_zone_zero`), Wuthering Waves (`wuthering_waves`) and Neverness to Everness (`neverness_to_everness`) each have a dedicated prompt lead and eight projected rendering instructions. An optional external library enables `yaml_plus_local_references`. The showcase uses the same original timekeeper brief across all four profiles.
- **Pose and transparency.** Natural weight shifts and purposeful grips replace rigid stance and open-hand defaults. The new `scripts/clean_transparent_alpha.py` CLI uses `runtime/alpha_cleanup.py` to remove faint border-connected haze. All four showcase images kept their solid-pixel counts. Check delicate hair and sheer edges against the originals.
- **Documentation.** Updated the Skill handoff and script instructions, repaired obsolete prototype and Wiki links, and added five original illustrations. The release includes no official reference images or private library configuration.

### 中文

- **模型主导角色设计。** 模型通过 `CreativeBrief` 提交具体设计和候选方向。原始需求进入生图提示词，正则未提取到的创意也能保留。Python 负责显式约束、会话持久化和姿态底线。
- **双轨提示词与 SSR 渲染。** 审计记录和生图指令分开。默认画法以细彩线、通透肤色、多层宝石瞳与柔和轮廓光减轻生硬平涂和油亮高光。
- **四套游戏画风。** 原神、绝区零、鸣潮与异环各有专属风格开头和八项渲染指令。可通过仓库外的 `anime-character-director.local.yaml` 接入本地图库。四张怀表角色样例保留了同一设计的核心特征，衣摆和饰件仍有变化。
- **自然姿态与透明底。** 通过单腿承重、错步和具体握持动作减少僵硬站姿与悬空张手。新增确定性 Alpha 去噪工具。四张对照图均为 `solid_pixel_delta == 0`，发丝、薄纱与丝袜边缘可对照原图检查。
- **文档与示例。** 同步 README、Skill 及脚本说明，修复旧原型路径和 Wiki 失效链接。新增五张原创立绘，官方参考图与本地私有配置留在仓库外。

## v1.3.0 — 2026-09-18

Status: `ANIME_CHARACTER_DIRECTOR = RELEASED`

Theme: `Constraint Fidelity & Intelligent Repair`

### Added

- Face Aesthetic Contract with an East Asian commercial-gacha default for fresh runs, plus explicit Western-inspired and neutral face options.
- Explicit User Constraint Contract and coverage gate for ordinary natural-language requirements across role, presentation, costume, proportions, props, non-human features, hair, legwear, footwear, palette, pose, background, composition, and quantity.
- Ownership-aware adherence disposition and repair-trigger policy separating strict visual fidelity from repair necessity.

### Changed

- QUICK and AI_DECIDE resolve only fields not explicitly owned by the user.
- AI/default-only adherence deviations remain visible to review but do not automatically trigger repair.
- Face-style inheritance is disabled by default for fresh runs.
- Visual repair consumes policy-approved actionable targets rather than every raw critic suggestion.

### Fixed

- Cross-run Western-inspired facial-style leakage.
- Explicit Chinese character-design requirements being dropped before prompt compilation.
- Defaults such as unwanted horns, boots, or conflicting costume topology replacing explicit requirements.
- UX U6 provenance false-positive classification.

## [1.1.0] — 2026-09-16

Status: `ANIME_CHARACTER_DIRECTOR = RELEASED`

Previous version: `v1.0.0` (real Git tag; no separate GitHub Release object was present). This release is a public README, asset, benchmark-summary, and release-documentation rewrite; it does not add a new creation mode or experimental runtime feature.

### Added

- User-facing README hero, four-image v2 Gallery, three-mode explanations, bilingual Quick Start, architecture overview, quality boundaries, and Known Limitations.
- Clean public image assets under `docs/assets/readme/` plus two explicitly labeled historical evolution images.
- Expanded Generation Quality Benchmark v2 Summary with mode averages, replay disclosure, constraint results, and post-v1 research boundary.

### Fixed

- Removed development-log ordering and stale release wording from the public README.
- Clarified that USER_DECIDE benchmark rows replay previously recorded real-human selections rather than claiming four new live UI sessions.
- Moved diversity, visual-prior, pose-vocabulary, and LoRA step1000 work into `POST_V1_RESEARCH` instead of presenting it as a release blocker.

## v1.0.0 — 2026-09-16

Status: `ANIME_CHARACTER_DIRECTOR_V1_0_0 = RELEASED`

### Added

- QUICK, AI_DECIDE, and USER_DECIDE as the three public creation modes.
- Codex native interactive selection UI, persistent workflow continuation, restart continuation, Custom / Other, recommendation/delegation, BACK, and bounded regeneration.
- Dynamic contextual candidates, explicit positive/negative constraints, compound negation parsing, contemporary commercial gacha anime style contract, pose diversity rules, anatomy quality audit, and built-in `$imagegen` integration.

### Fixed

- Static placeholder interaction candidates and the scripted USER_DECIDE benchmark path.
- Negation scope parsing, including `不要粉色长发` as one same-entity prohibited compound rather than positive hair fields.
- Natural-language handling for `其他按推荐`, recommendation provenance, and mode switching.
- Black-stockings, high-heels, and crossed-leg default drift.

### Release evidence

- Generation Quality Benchmark v2: `COMPLETE_WITH_REPLAYED_USER_DECIDE_DISCLOSURE`.
- 12 comparable primary generations across QUICK / AI_DECIDE / USER_DECIDE; the four USER_DECIDE comparison rows replay previously recorded real-human selections under the frozen runtime and are not new live UI sessions.
- `LORA_NOT_PRIMARY_BOTTLENECK`; step1000 and broader diversity research are post-v1 work.

## Persistent Interactive Workflow Runner v1 — 2026-09-15

Historical status at the time of this entry: `IMPLEMENTED / PENDING HUMAN ACCEPTANCE`.

- Terminated the in-progress Generation Quality Benchmark for an orchestration fix; retained all 8 existing QUICK / AI_DECIDE first-pass artifacts and images.
- Added one logical `WorkflowRun` across User Decide checkpoints, process restarts, Custom Input, direct custom language, and active-run continuation.
- Added stable `__CUSTOM__` options, localized Chinese/English gate copy, and `InteractionCheckpoint` persistence without changing internal enums.
- Added focused persistent-runner, Custom, locale, restart, stale, cancellation, and regression tests. No imagegen call and no commit were performed.

## Three-Mode Interaction System v1 — 2026-09-15

Status: `ACCEPTED / FROZEN`

- Added shared-session `QUICK`, `AI_DECIDE`, and `USER_DECIDE` orchestration with Character, Art, and Visual Preference gates.
- Added natural-language gate actions, recommendation/delegation separation, explicit constraint locking, pending constraints, resume/rollback/restart, mode switching, regeneration, and provenance.
- Preserved the first UX evidence (`10 PASS / 33 FAIL`) and recorded the post-fix rerun at `43/43 PASS`.
- Human Review accepted `THREE_MODE_INTERACTION_SYSTEM_V1_ACCEPTED` and `INTERACTION_NL_V1_ACCEPTED` as the stable production baseline for the current interaction scope.
- No image generation, benchmark start, or push was performed.

## Pose System v1 — 2026-09-15

Status: `ACCEPTED / FROZEN`

- Stabilized the hard `NO_CROSSED_LEGS_HARD_INVARIANT` and `LegSeparationContract`.
- Preserved distinct pose intent through `PoseIntentContract`, `PoseIntentGate`, PromptCompiler integration, migration, bounded pose-only repair, and safe-pose diversity diagnostics.
- Recorded Human Review of the real-image stress benchmark and pose-intent A/B benchmark: 6/6 Leg Safety PASS, 6/6 no crossed legs, pose intent retained, and no obvious safe-pose homogenization.
- Accepted as the current production baseline for fast generation. Detailed pose refinement remains a later, explicitly scoped mode.
- No generated benchmark PNGs, caches, credentials, or local logs are part of this release.
