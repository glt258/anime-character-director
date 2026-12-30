# Runtime boundary

The Skill now ships a small dependency-free runtime under `runtime/visual_preference_runtime.py`. It owns the Visual Preference Gate, explicit selection sources, Human Audit Policy, state transitions, and the two preference artifacts. It does not call an image model.

The reusable product remains the Skill layer: `SKILL.md`, the bundled `docs/`, `config/`, `schemas/`, `runtime/`, references, Codex agent metadata, tests, and example assets. A host project may add hashes, lineage, generation QA, or a larger planning Runtime around this gate; no external Agent, server, LLM API, image API, or ComfyUI pipeline is required.

## Included Scripts

- `scripts/repository_guard.py` — Guards source-repository development boundaries from mutating local installed Skill directories.
- `scripts/run_three_mode_ux_acceptance_v1.py` — Runs the three-mode (`QUICK` / `AI_DECIDE` / `USER_DECIDE`) interaction UX acceptance suite.
- [clean_transparent_alpha.py](clean_transparent_alpha.py) — Clean faint haze in transparent character PNGs using [the Alpha cleanup module](../runtime/alpha_cleanup.py).
- [character_canon_cli.py](character_canon_cli.py) — Freeze an approved master standee as a versioned Character Canon and compile dual-channel Same-Character variant requests (`pose_variant`, `expression_variant`, `outfit_variant`, `turnaround_view`) via [character_canon.py](../runtime/character_canon.py).

## Clean transparent PNGs / 透明底去噪

Run from the repository root with Pillow installed. NumPy is optional. Use a separate output directory to keep the original files.

```powershell
py -3.11 scripts/clean_transparent_alpha.py --input ./outputs/raw --output ./outputs/cleaned --json
```

Directory mode processes top-level PNG files and keeps each filename. For a single file, supply a PNG path for both arguments. The command prints a JSON array to standard output. Choose a fresh destination to avoid replacing earlier results.

By default, the tool follows four-connected paths from the canvas border through pixels with alpha ≤ 24. It keeps pixels with alpha ≥ 12 within one pixel of a subject pixel with alpha ≥ 160. This protects much of the antialiased rim and preserves disconnected translucent details.

Check `cleared_pixels`, `before.border_nonzero_pixels`, `after.border_nonzero_pixels` and `solid_pixel_delta` (change in the number of pixels with alpha ≥ 240). Compare the original and cleaned image on contrasting backgrounds. Very faint details connected to the border can be removed even when the solid count stays constant.

在仓库根目录运行，需安装 Pillow，NumPy 可选。目录模式只处理输入目录第一层的 PNG。请指定独立输出目录，保留原图。去噪后检查边界残留和实心像素数变化，再对照深浅底色查看发丝、薄纱和丝袜边缘。
