#!/usr/bin/env python3
"""CLI tool for deterministic border-connected exterior alpha cleanup on PNGs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from runtime.alpha_cleanup import clean_png_file


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Clean border-connected low-alpha exterior haze from transparent character PNGs."
    )
    parser.add_argument("--input", required=True, help="Input PNG file or directory containing PNG files.")
    parser.add_argument("--output", help="Output PNG file or directory (required unless --in-place).")
    parser.add_argument("--in-place", action="store_true", help="Overwrite input PNG file(s) in place.")
    parser.add_argument("--flood-threshold", type=int, default=24, help="Max alpha value treated as exterior haze (default: 24).")
    parser.add_argument("--solid-threshold", type=int, default=160, help="Min alpha value treated as solid subject (default: 160).")
    parser.add_argument("--edge-keep-threshold", type=int, default=12, help="Min alpha kept on 1px rim next to solid pixels (default: 12).")
    parser.add_argument("--json", action="store_true", help="Print JSON summary report.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if not args.in_place and not args.output:
        raise SystemExit("Error: provide --output or explicitly pass --in-place.")

    src = Path(args.input).resolve()
    if not src.exists():
        raise SystemExit(f"Error: input path not found: {src}")

    reports: list[dict] = []
    if src.is_file():
        dst = None if args.in_place else Path(args.output)
        reports.append(
            clean_png_file(
                src,
                dst,
                in_place=args.in_place,
                flood_threshold=args.flood_threshold,
                solid_threshold=args.solid_threshold,
                edge_keep_threshold=args.edge_keep_threshold,
            )
        )
    else:
        pngs = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() == ".png")
        out_dir = None if args.in_place else Path(args.output).resolve()
        for png in pngs:
            dst = None if args.in_place else (out_dir / png.name)  # type: ignore[operator]
            reports.append(
                clean_png_file(
                    png,
                    dst,
                    in_place=args.in_place,
                    flood_threshold=args.flood_threshold,
                    solid_threshold=args.solid_threshold,
                    edge_keep_threshold=args.edge_keep_threshold,
                )
            )

    if args.json:
        print(json.dumps(reports, ensure_ascii=False, indent=2))
    else:
        for item in reports:
            before = item["before"]
            after = item["after"]
            print(
                f"{Path(item['input_path']).name}: "
                f"faint {before['faint_ratio']*100:.2f}% -> {after['faint_ratio']*100:.2f}%, "
                f"border_nz {before['border_nonzero_pixels']} -> {after['border_nonzero_pixels']}, "
                f"cleared={item['cleared_pixels']}, solid_delta={item['solid_pixel_delta']}"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
