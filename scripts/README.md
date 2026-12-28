# Runtime boundary

The Skill now ships a small dependency-free runtime under `runtime/visual_preference_runtime.py`. It owns the Visual Preference Gate, explicit selection sources, Human Audit Policy, state transitions, and the two preference artifacts. It does not call an image model.

The reusable product remains the Skill layer: `SKILL.md`, the bundled `docs/`, `config/`, `schemas/`, `runtime/`, references, Codex agent metadata, tests, and example assets. A host project may add hashes, lineage, generation QA, or a larger planning Runtime around this gate; no external Agent, server, LLM API, image API, or ComfyUI pipeline is required.

## Included Scripts

- `scripts/repository_guard.py` — Guards source-repository development boundaries from mutating local installed Skill directories.
- `scripts/run_three_mode_ux_acceptance_v1.py` — Runs the three-mode (`QUICK` / `AI_DECIDE` / `USER_DECIDE`) interaction UX acceptance suite.
- `scripts/clean_transparent_alpha.py` — CLI wrapper around `runtime/alpha_cleanup.py` for deterministic border-connected exterior alpha haze cleanup on transparent character PNGs (preserves solid pixels, 1px antialiasing rims, edge-touching high-alpha hair/boots, and interior sheer fabric).
