#!/usr/bin/env python3
"""CLI for v1.5 Character Canon freeze and Same-Character variant compilation."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from runtime.character_canon import (
    SAME_CHARACTER_VARIANT_TYPES,
    compile_same_character_request,
    freeze_canon_from_session,
    freeze_character_canon,
    load_character_canon,
)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Manage Character Canon and compile Same-Character variant image requests.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_freeze = sub.add_parser("freeze", help="Freeze an approved master standee PNG as a Character Canon version.")
    p_freeze.add_argument("--canon-root", required=True, help="Root directory for persisted Character Canons.")
    p_freeze.add_argument("--character-id", required=True, help="Stable character slug (e.g. midnight_biker).")
    p_freeze.add_argument("--character-name", required=True, help="Human-readable character name.")
    p_freeze.add_argument("--master-image", required=True, help="Path to the approved master standee PNG.")
    p_freeze.add_argument("--canon-version", default="v1", help="Canon version label (default: v1).")
    p_freeze.add_argument("--session-json", help="Optional session.json to extract game_style_id and creative_brief.")
    p_freeze.add_argument("--brief-json", help="Optional JSON file containing creative_brief fields.")
    p_freeze.add_argument("--game-style", help="Optional game_style_id override (e.g. zenless_zone_zero).")
    p_freeze.add_argument("--original-input", default="", help="Optional original user request.")
    p_freeze.add_argument("--previous-canon", help="Optional previous canon version identifier for lineage.")
    p_freeze.add_argument("--overwrite", action="store_true", help="Explicitly overwrite an existing canon version.")

    p_var = sub.add_parser("variant", help="Compile a Same-Character CompiledImageRequest from a frozen Canon.")
    p_var.add_argument("--canon", required=True, help="Path to character_canon.json or its version directory.")
    p_var.add_argument("--variant-type", required=True, choices=sorted(SAME_CHARACTER_VARIANT_TYPES))
    p_var.add_argument("--request", required=True, help="Concrete requested variation (pose, expression, outfit, or view).")
    p_var.add_argument("--framing", choices=("full_body", "three_quarter", "bust"), help="Optional framing override.")
    p_var.add_argument("--view-mode", choices=("three_view_sheet", "back_view"), help="View mode for turnaround_view.")
    p_var.add_argument("--transparent", choices=("auto", "true", "false"), default="auto")
    p_var.add_argument("--no-style-refs", action="store_true", help="Attach only the master character image.")
    p_var.add_argument("--max-style-refs", type=int, default=1, help="Max secondary game style references (0-2, default: 1).")
    p_var.add_argument("--asset-root", help="Optional local style reference asset root override.")
    p_var.add_argument("--output-json", help="Optional file path to save the CompiledImageRequest JSON.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.command == "freeze":
        if args.session_json:
            canon, path = freeze_canon_from_session(
                session_json_path=args.session_json,
                master_image_path=args.master_image,
                canon_root=args.canon_root,
                character_id=args.character_id,
                character_name=args.character_name,
                canon_version=args.canon_version,
                previous_canon=args.previous_canon,
                overwrite=args.overwrite,
            )
        else:
            brief = json.loads(Path(args.brief_json).read_text(encoding="utf-8")) if args.brief_json else {}
            canon, path = freeze_character_canon(
                canon_root=args.canon_root,
                character_id=args.character_id,
                character_name=args.character_name,
                master_image_path=args.master_image,
                canon_version=args.canon_version,
                game_style_id=args.game_style,
                original_user_input=args.original_input,
                creative_brief=brief,
                previous_canon=args.previous_canon,
                overwrite=args.overwrite,
            )
        payload = {"canon_path": str(path), "canon": canon.to_dict()}
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    canon = load_character_canon(args.canon)
    transparent = None if args.transparent == "auto" else (args.transparent == "true")
    req = compile_same_character_request(
        canon,
        variant_type=args.variant_type,
        variant_request=args.request,
        framing=args.framing,
        view_mode=args.view_mode,
        transparent_background=transparent,
        include_style_references=not args.no_style_refs,
        max_style_references=args.max_style_refs,
        asset_root=args.asset_root,
    )
    rendered = json.dumps(req.to_dict(), ensure_ascii=False, indent=2)
    if args.output_json:
        out = Path(args.output_json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
