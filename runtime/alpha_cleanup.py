"""Deterministic border-connected exterior alpha cleanup for transparent character PNGs.

Clears only low-alpha haze connected to the canvas border (plus its RGB bleed)
while preserving opaque subject pixels, a 1px antialiasing rim around solid
regions, edge-touching high-alpha hair/boots, and disconnected interior sheer
regions (e.g. stockings or translucent fabric).
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Any

from PIL import Image

try:
    import numpy as np  # type: ignore[import-not-found]
except Exception:  # pragma: no cover - optional fallback
    np = None


def _validate_thresholds(
    flood_threshold: int,
    solid_threshold: int,
    edge_keep_threshold: int,
) -> None:
    for name, value in (
        ("flood_threshold", flood_threshold),
        ("solid_threshold", solid_threshold),
        ("edge_keep_threshold", edge_keep_threshold),
    ):
        if not (0 <= int(value) <= 255):
            raise ValueError(f"{name} must be in [0, 255], got {value!r}")
    if edge_keep_threshold > flood_threshold + 1:
        # Allowed, just meaningful: values above flood_threshold are already excluded from exterior_mask.
        pass


def _inspect_alpha_bytes(alpha_rows: list[bytes] | None, *, width: int, height: int, arr: Any = None) -> dict[str, Any]:
    total = width * height
    if total == 0:
        return {
            "width": width,
            "height": height,
            "total_pixels": 0,
            "alpha_zero_ratio": 0.0,
            "faint_ratio": 0.0,
            "semi_ratio": 0.0,
            "solid_pixels": 0,
            "corners_zero": True,
            "border_nonzero_pixels": 0,
            "border_max_alpha": 0,
        }

    if arr is not None:
        alpha = arr[:, :, 3]
        zero_count = int((alpha == 0).sum())
        faint_count = int(((alpha >= 1) & (alpha <= 15)).sum())
        semi_count = int(((alpha >= 16) & (alpha <= 239)).sum())
        solid_count = int((alpha >= 240).sum())
        corners = (
            int(alpha[0, 0]),
            int(alpha[0, width - 1]),
            int(alpha[height - 1, 0]),
            int(alpha[height - 1, width - 1]),
        )
        top = alpha[0, :]
        bottom = alpha[height - 1, :]
        left = alpha[1 : height - 1, 0] if height > 2 else alpha[:0, 0]
        right = alpha[1 : height - 1, width - 1] if height > 2 else alpha[:0, width - 1]
        border_nonzero = (
            int((top > 0).sum())
            + (int((bottom > 0).sum()) if height > 1 else 0)
            + int((left > 0).sum())
            + (int((right > 0).sum()) if width > 1 else 0)
        )
        border_max = max(
            int(top.max()),
            int(bottom.max()) if height > 1 else 0,
            int(left.max()) if left.size else 0,
            int(right.max()) if (right.size and width > 1) else 0,
        )
    else:
        assert alpha_rows is not None
        zero_count = 0
        faint_count = 0
        semi_count = 0
        solid_count = 0
        border_nonzero = 0
        border_max = 0
        for y, row in enumerate(alpha_rows):
            is_tb = y == 0 or y == height - 1
            for x, val in enumerate(row):
                if val == 0:
                    zero_count += 1
                elif val <= 15:
                    faint_count += 1
                elif val <= 239:
                    semi_count += 1
                else:
                    solid_count += 1
                if is_tb or x == 0 or x == width - 1:
                    if val > 0:
                        border_nonzero += 1
                    if val > border_max:
                        border_max = val
        corners = (
            alpha_rows[0][0],
            alpha_rows[0][width - 1],
            alpha_rows[height - 1][0],
            alpha_rows[height - 1][width - 1],
        )

    return {
        "width": width,
        "height": height,
        "total_pixels": total,
        "alpha_zero_ratio": round(zero_count / total, 6),
        "faint_ratio": round(faint_count / total, 6),
        "semi_ratio": round(semi_count / total, 6),
        "solid_pixels": solid_count,
        "corners_zero": all(val == 0 for val in corners),
        "border_nonzero_pixels": border_nonzero,
        "border_max_alpha": border_max,
    }


def inspect_rgba_alpha(image_or_path: Image.Image | str | Path) -> dict[str, Any]:
    """Return alpha-channel diagnostics for an Image or PNG path."""
    if isinstance(image_or_path, Image.Image):
        rgba = image_or_path.convert("RGBA")
        width, height = rgba.size
        if np is not None:
            return _inspect_alpha_bytes(None, width=width, height=height, arr=np.asarray(rgba, dtype=np.uint8))
        raw = rgba.getchannel("A").tobytes()
        rows = [raw[y * width : (y + 1) * width] for y in range(height)]
        return _inspect_alpha_bytes(rows, width=width, height=height)

    path = Path(image_or_path)
    with Image.open(path) as img:
        rgba = img.convert("RGBA")
        width, height = rgba.size
        if np is not None:
            return _inspect_alpha_bytes(None, width=width, height=height, arr=np.asarray(rgba, dtype=np.uint8))
        raw = rgba.getchannel("A").tobytes()
        rows = [raw[y * width : (y + 1) * width] for y in range(height)]
        return _inspect_alpha_bytes(rows, width=width, height=height)


def _exterior_mask_numpy(alpha: Any, flood_threshold: int) -> Any:
    """4-connected flood fill from border pixels with alpha <= flood_threshold."""
    height, width = alpha.shape
    low_mask = alpha <= flood_threshold
    exterior = np.zeros((height, width), dtype=bool)
    queue: deque[tuple[int, int]] = deque()

    for x in range(width):
        if low_mask[0, x] and not exterior[0, x]:
            exterior[0, x] = True
            queue.append((0, x))
        if height > 1 and low_mask[height - 1, x] and not exterior[height - 1, x]:
            exterior[height - 1, x] = True
            queue.append((height - 1, x))
    for y in range(1, height - 1):
        if low_mask[y, 0] and not exterior[y, 0]:
            exterior[y, 0] = True
            queue.append((y, 0))
        if width > 1 and low_mask[y, width - 1] and not exterior[y, width - 1]:
            exterior[y, width - 1] = True
            queue.append((y, width - 1))

    # Iterative row-span BFS keeps pure-Python overhead low even on 1024x1536 images.
    low_list = low_mask.tolist()
    while queue:
        y, x = queue.popleft()
        row_low = low_list[y]
        row_ext = exterior[y]
        # Walk left and right along the contiguous low-alpha span in row y.
        lx = x
        while lx > 0 and row_low[lx - 1] and not row_ext[lx - 1]:
            lx -= 1
        rx = x
        while rx + 1 < width and row_low[rx + 1] and not row_ext[rx + 1]:
            rx += 1
        row_ext[lx : rx + 1] = True
        if y > 0:
            up_low = low_list[y - 1]
            up_ext = exterior[y - 1]
            in_span = False
            for nx in range(lx, rx + 1):
                if up_low[nx] and not up_ext[nx]:
                    if not in_span:
                        up_ext[nx] = True
                        queue.append((y - 1, nx))
                        in_span = True
                else:
                    in_span = False
        if y + 1 < height:
            dn_low = low_list[y + 1]
            dn_ext = exterior[y + 1]
            in_span = False
            for nx in range(lx, rx + 1):
                if dn_low[nx] and not dn_ext[nx]:
                    if not in_span:
                        dn_ext[nx] = True
                        queue.append((y + 1, nx))
                        in_span = True
                else:
                    in_span = False
    return exterior


def _dilate_3x3_numpy(mask: Any) -> Any:
    """8-connected 1px binary dilation using only numpy slices."""
    height, width = mask.shape
    padded = np.zeros((height + 2, width + 2), dtype=bool)
    padded[1 : height + 1, 1 : width + 1] = mask
    out = np.zeros((height, width), dtype=bool)
    for dy in (0, 1, 2):
        for dx in (0, 1, 2):
            out |= padded[dy : dy + height, dx : dx + width]
    return out


def _clean_exterior_alpha_python(
    rgba: Image.Image,
    *,
    flood_threshold: int,
    solid_threshold: int,
    edge_keep_threshold: int,
) -> tuple[Image.Image, dict[str, Any]]:
    width, height = rgba.size
    buf = bytearray(rgba.tobytes())
    total = width * height
    alpha = [buf[i * 4 + 3] for i in range(total)]
    rows = [bytes(alpha[y * width : (y + 1) * width]) for y in range(height)]
    before = _inspect_alpha_bytes(rows, width=width, height=height)

    exterior = bytearray(total)
    queue: deque[tuple[int, int]] = deque()
    for x in range(width):
        idx = x
        if alpha[idx] <= flood_threshold and not exterior[idx]:
            exterior[idx] = 1
            queue.append((0, x))
        if height > 1:
            idx = (height - 1) * width + x
            if alpha[idx] <= flood_threshold and not exterior[idx]:
                exterior[idx] = 1
                queue.append((height - 1, x))
    for y in range(1, height - 1):
        idx = y * width
        if alpha[idx] <= flood_threshold and not exterior[idx]:
            exterior[idx] = 1
            queue.append((y, 0))
        if width > 1:
            idx = y * width + (width - 1)
            if alpha[idx] <= flood_threshold and not exterior[idx]:
                exterior[idx] = 1
                queue.append((y, width - 1))

    while queue:
        y, x = queue.popleft()
        if y > 0:
            idx = (y - 1) * width + x
            if alpha[idx] <= flood_threshold and not exterior[idx]:
                exterior[idx] = 1
                queue.append((y - 1, x))
        if y + 1 < height:
            idx = (y + 1) * width + x
            if alpha[idx] <= flood_threshold and not exterior[idx]:
                exterior[idx] = 1
                queue.append((y + 1, x))
        if x > 0:
            idx = y * width + (x - 1)
            if alpha[idx] <= flood_threshold and not exterior[idx]:
                exterior[idx] = 1
                queue.append((y, x - 1))
        if x + 1 < width:
            idx = y * width + (x + 1)
            if alpha[idx] <= flood_threshold and not exterior[idx]:
                exterior[idx] = 1
                queue.append((y, x + 1))

    cleared_pixels = 0
    for y in range(height):
        y0 = max(0, y - 1)
        y1 = min(height - 1, y + 1)
        for x in range(width):
            idx = y * width + x
            if not exterior[idx]:
                continue
            a = alpha[idx]
            if a >= edge_keep_threshold:
                x0 = max(0, x - 1)
                x1 = min(width - 1, x + 1)
                near_solid = False
                for ny in range(y0, y1 + 1):
                    row_off = ny * width
                    for nx in range(x0, x1 + 1):
                        if alpha[row_off + nx] >= solid_threshold:
                            near_solid = True
                            break
                    if near_solid:
                        break
                if near_solid:
                    continue
            if buf[idx * 4 + 3] != 0 or buf[idx * 4] != 0 or buf[idx * 4 + 1] != 0 or buf[idx * 4 + 2] != 0:
                if buf[idx * 4 + 3] != 0:
                    cleared_pixels += 1
                base = idx * 4
                buf[base] = 0
                buf[base + 1] = 0
                buf[base + 2] = 0
                buf[base + 3] = 0

    cleaned = Image.frombytes("RGBA", (width, height), bytes(buf))
    after_raw = cleaned.getchannel("A").tobytes()
    after_rows = [after_raw[y * width : (y + 1) * width] for y in range(height)]
    after = _inspect_alpha_bytes(after_rows, width=width, height=height)
    report = {
        "before": before,
        "after": after,
        "cleared_pixels": cleared_pixels,
        "solid_pixel_delta": after["solid_pixels"] - before["solid_pixels"],
        "parameters": {
            "flood_threshold": int(flood_threshold),
            "solid_threshold": int(solid_threshold),
            "edge_keep_threshold": int(edge_keep_threshold),
        },
    }
    return cleaned, report


def clean_exterior_alpha(
    image: Image.Image,
    *,
    flood_threshold: int = 24,
    solid_threshold: int = 160,
    edge_keep_threshold: int = 12,
) -> tuple[Image.Image, dict[str, Any]]:
    """Remove border-connected low-alpha exterior haze without harming subject edges."""
    _validate_thresholds(flood_threshold, solid_threshold, edge_keep_threshold)
    rgba = image.convert("RGBA")
    if np is None:
        return _clean_exterior_alpha_python(
            rgba,
            flood_threshold=flood_threshold,
            solid_threshold=solid_threshold,
            edge_keep_threshold=edge_keep_threshold,
        )

    arr = np.array(rgba, dtype=np.uint8, copy=True)
    height, width = arr.shape[:2]
    before = _inspect_alpha_bytes(None, width=width, height=height, arr=arr)
    alpha = arr[:, :, 3]

    exterior_mask = _exterior_mask_numpy(alpha, flood_threshold)
    solid_mask = alpha >= solid_threshold
    subject_rim = _dilate_3x3_numpy(solid_mask)
    clear_mask = exterior_mask & ~(subject_rim & (alpha >= edge_keep_threshold))

    cleared_pixels = int((clear_mask & (alpha > 0)).sum())
    arr[clear_mask] = 0

    after = _inspect_alpha_bytes(None, width=width, height=height, arr=arr)
    cleaned = Image.fromarray(arr, mode="RGBA")
    report = {
        "before": before,
        "after": after,
        "cleared_pixels": cleared_pixels,
        "solid_pixel_delta": after["solid_pixels"] - before["solid_pixels"],
        "parameters": {
            "flood_threshold": int(flood_threshold),
            "solid_threshold": int(solid_threshold),
            "edge_keep_threshold": int(edge_keep_threshold),
        },
    }
    return cleaned, report


def clean_png_file(
    input_path: str | Path,
    output_path: str | Path | None = None,
    *,
    in_place: bool = False,
    flood_threshold: int = 24,
    solid_threshold: int = 160,
    edge_keep_threshold: int = 12,
) -> dict[str, Any]:
    """Safely clean a PNG file's border-connected exterior alpha haze."""
    src = Path(input_path).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Input PNG does not exist: {src}")

    if in_place:
        dst = src
    else:
        if output_path is None:
            raise ValueError("Provide output_path or explicitly pass in_place=True")
        dst = Path(output_path).resolve()
        if dst == src:
            raise ValueError("output_path equals input_path; pass in_place=True to overwrite the original file")

    with Image.open(src) as img:
        if img.format != "PNG":
            raise ValueError(f"Expected PNG input, got {img.format!r}: {src}")
        cleaned, report = clean_exterior_alpha(
            img,
            flood_threshold=flood_threshold,
            solid_threshold=solid_threshold,
            edge_keep_threshold=edge_keep_threshold,
        )

    dst.parent.mkdir(parents=True, exist_ok=True)
    cleaned.save(dst, format="PNG")
    report["input_path"] = str(src)
    report["output_path"] = str(dst)
    return report
