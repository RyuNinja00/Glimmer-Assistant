"""Pure-Python + Pillow 4-view STL preview renderer for Glimmer Workshop.

Renders Front (X-Z), Right (Y-Z), Top (X-Y), and Isometric shaded views of
binary or ASCII STL meshes with zero extra dependencies beyond stdlib + PIL.
"""

from __future__ import annotations

import io
import math
import os
import re
import struct
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageChops, ImageDraw, ImageFont

HEADER_HEIGHT = 36
PANEL_BACKGROUND = (244, 246, 249)
MAX_STL_BYTES = 50_000_000
MAX_TRIANGLES = 250_000
MAX_RENDER_TRIANGLES = 25_000

_INV_SQRT2 = 1.0 / math.sqrt(2.0)
_INV_SQRT3 = 1.0 / math.sqrt(3.0)
_INV_SQRT6 = 1.0 / math.sqrt(6.0)

# Right-handed orthonormal view frames: (name, label, u_axis, v_axis, depth_axis, is_iso)
# depth_axis points from object toward camera (larger depth = closer to viewer).
_VIEWS = (
    ("front", "FRONT (X-Z)", (1.0, 0.0, 0.0), (0.0, 0.0, 1.0), (0.0, -1.0, 0.0), False),
    ("right", "RIGHT (Y-Z)", (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), (1.0, 0.0, 0.0), False),
    ("top", "TOP (X-Y)", (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0), False),
    (
        "iso",
        "ISOMETRIC",
        (_INV_SQRT2, _INV_SQRT2, 0.0),
        (-_INV_SQRT6, _INV_SQRT6, 2.0 * _INV_SQRT6),
        (_INV_SQRT3, -_INV_SQRT3, _INV_SQRT3),
        True,
    ),
)

def panel_identity(question, layout):
    """Check only an unqualified identity claim about a generated panel."""
    match = re.fullmatch(
        r"is (?:the )?(upper|lower|top|bottom)[ -](left|right)(?: panel)? "
        r"(?:the |an? )?(front|right|top|isometric|iso)(?: view)?[?.]?",
        " ".join(question.casefold().split()),
    )
    if not match:
        return None
    vertical, side, claimed = match.groups()
    position = ("upper" if vertical in ("top", "upper") else "lower") + " " + side
    label = layout[position]
    actual = label.split()[0].casefold()
    expected = "isometric" if claimed == "iso" else claimed
    return dict(position=position, label=label, claimed_view=expected,
                verdict="match" if actual == expected else "mismatch",
                verified_by="cad_renderer_layout")


def hole_claim(question, layout):
    """Only simple exact counts on one identified orthographic view."""
    match = re.fullmatch(
        r'does (?:the )?(?:(upper|lower|top|bottom)[ -](left|right) )?'
        r'(top|front|right) view (?:show|have|contain) (?:exactly )?'
        r'(\d{1,4}|[a-z]+) (?:mounting |circular |round )?holes?[?.]?',
        ' '.join(question.lower().split()))
    if not match:
        return None
    vertical, side, view, amount = match.groups()
    words = 'zero one two three four five six seven eight nine ten eleven twelve'.split()
    if not amount.isdecimal() and amount not in words:
        return None
    matches = [p for p, label in layout.items() if label.split()[0].lower() == view]
    if len(matches) != 1:
        return None
    if side and matches[0] != ('upper' if vertical in ('top', 'upper') else 'lower') + ' ' + side:
        return None
    return dict(position=matches[0], claimed=int(amount) if amount.isdecimal() else words.index(amount))


def aspect_claim(question, layout):
    """A single orthographic silhouette comparison, without dimensions or compound claims."""
    match = re.fullmatch(
        r'is (?:the )?(?:part in (?:the )?)?(top|front|right) view (wider than tall|taller than wide)[?.]?',
        ' '.join(question.casefold().split()))
    if not match:
        return None
    view, phrase = match.groups()
    positions = [p for p, label in layout.items() if label.split()[0].lower() == view]
    if len(positions) == 1:
        return dict(position=positions[0], view=view, claimed=phrase.split()[0])


def silhouette(panel):
    """Measure the visible outline without the renderer's border, label or caption."""
    with Image.open(io.BytesIO(panel)) as image:
        w, h = image.size
        if min(w, h) < 96:
            return None
        body = image.crop((3, 27, w-3, h-21)).convert('RGB')
    box = ImageChops.difference(body, Image.new('RGB', body.size, PANEL_BACKGROUND)).getbbox()
    if not box or not min(box[:2]) or box[2] >= body.width or box[3] >= body.height:
        return None
    width, height = box[2]-box[0], box[3]-box[1]
    if min(width, height) < 6 or abs(width-height) <= max(3, .05*max(width, height)):
        return None
    return dict(width_px=width, height_px=height, shape='wider' if width > height else 'taller')


def aspect_evidence(png, meta, claim):
    """Independently compare the rendered silhouette with the corresponding mesh axes."""
    i, j = {'front': (0, 2), 'right': (1, 2), 'top': (0, 1)}[claim['view']]
    x, y = (meta['extents_mm'][k] for k in (i, j))
    result = dict(**claim, axes='XYZ'[i]+'XYZ'[j], spans_mm=[x, y], verdict='uncertain',
                  scope='Overall projected outline only. No fit or feature dimensions inferred.')
    if meta['triangles_rendered'] != meta['triangles_total'] or min(x, y) <= 0:
        return result
    outline = silhouette(panel_crop(png, claim['position']))
    if not outline:
        return result
    result.update(outline)
    # Allow raster rounding in the smaller span, but never accept opposite axes.
    width, height = outline['width_px'], outline['height_px']
    if ((x > y) != (width > height) or abs(x-y) <= .05*max(x, y)
            or abs(x*height-y*width) > 4*max(x, y)):
        return result
    result['verdict'] = 'match' if claim['claimed'] == outline['shape'] else 'mismatch'
    return result


def round_openings(panel):
    """Count round background islands in a lossless generated panel, never a user photo.

    Return None on small, non-round or clipped features. This measures the
    projection only. It cannot establish purpose, depth or machining tolerances.
    """
    with Image.open(io.BytesIO(panel)) as image:
        w, h = image.size
        if min(w, h) < 96:
            return None
        # Exclude the border, panel title and dimension caption inside renderer padding.
        body = image.crop((3, 27, w-3, h-21)).convert('RGB')
    w, h = body.size
    pixels = body.load()
    background = PANEL_BACKGROUND
    # Mark the outside using the exact pre-compression background color.
    # Renderer padding should separate the part from the crop edges.
    if any(pixels[x, 0] != background or pixels[x, h-1] != background for x in range(w)):
        return None
    if any(pixels[0, y] != background or pixels[w-1, y] != background for y in range(h)):
        return None
    ImageDraw.floodfill(body, (0, 0), (0, 0, 0))
    count = 0
    ink = False
    for y in range(h):
        for x in range(w):
            if pixels[x, y] != background:
                ink |= pixels[x, y] != (0, 0, 0)
                continue
            todo = [(x, y)]
            pixels[x, y] = (0, 0, 0)
            area = 0
            left = right = x
            top = bottom = y
            while todo:
                a, b = todo.pop()
                if a in (0, w-1) or b in (0, h-1):
                    return None
                area += 1
                left, right = min(left, a), max(right, a)
                top, bottom = min(top, b), max(bottom, b)
                for q in ((a-1, b), (a+1, b), (a, b-1), (a, b+1)):
                    if pixels[q] == background:
                        pixels[q] = (0, 0, 0)
                        todo.append(q)
            dx, dy = right-left+1, bottom-top+1
            if min(dx, dy) < 6 or abs(dx-dy) > max(1, .12*min(dx, dy)):
                return None
            if not .64 <= area/(dx*dy) <= .90:
                return None
            count += 1
    return count if ink else None


def panel_crop(data, position):
    """Isolate one generated panel, including its actual printed label."""
    with Image.open(io.BytesIO(data)) as image:
        width, height = image.size
        middle = HEADER_HEIGHT + (height - HEADER_HEIGHT) // 2
        vertical, side = position.split()
        left, right = (0, width // 2) if side == "left" else (width // 2, width)
        top, bottom = (HEADER_HEIGHT, middle) if vertical == "upper" else (middle, height)
        buf = io.BytesIO()
        image.crop((left, top, right, bottom)).save(buf, format="PNG")
        return buf.getvalue()


# Normalized key + fill light vectors in view space (camera sits on +Z).
def _norm3(x: float, y: float, z: float) -> tuple[float, float, float]:
    m = math.sqrt(x * x + y * y + z * z)
    return (x / m, y / m, z / m) if m > 1e-12 else (0.0, 0.0, 1.0)


_KEY_LIGHT = _norm3(-0.45, 0.55, 0.70)
_FILL_LIGHT = _norm3(0.60, -0.35, 0.50)
_RIM_LIGHT = _norm3(0.0, -0.70, 0.35)


def _read_bytes(source: bytes | bytearray | str | Path) -> bytes:
    if isinstance(source, (bytes, bytearray)):
        raw = bytes(source)
    else:
        path = Path(source)
        size = path.stat().st_size
        if size > MAX_STL_BYTES:
            raise ValueError(f"STL file exceeds {MAX_STL_BYTES // 1_000_000} MB preview limit.")
        raw = path.read_bytes()
    if len(raw) > MAX_STL_BYTES:
        raise ValueError(f"STL data exceeds {MAX_STL_BYTES // 1_000_000} MB preview limit.")
    if not raw:
        raise ValueError("STL data is empty.")
    return raw


def _parse_binary_stl(raw: bytes, count: int) -> dict[str, Any]:
    if count <= 0:
        raise ValueError("STL mesh contains no triangles.")
    if count > MAX_TRIANGLES:
        raise ValueError(f"STL mesh has {count} triangles (limit {MAX_TRIANGLES}).")
    stride = max(1, math.ceil(count / MAX_RENDER_TRIANGLES))
    tris: list[tuple[float, float, float, float, float, float, float, float, float]] = []
    min_x = min_y = min_z = math.inf
    max_x = max_y = max_z = -math.inf
    isfinite = math.isfinite
    for idx, rec in enumerate(struct.iter_unpack("<12fH", memoryview(raw)[84:])):
        x0, y0, z0, x1, y1, z1, x2, y2, z2 = rec[3:12]
        if not (
            isfinite(x0) and isfinite(y0) and isfinite(z0)
            and isfinite(x1) and isfinite(y1) and isfinite(z1)
            and isfinite(x2) and isfinite(y2) and isfinite(z2)
        ):
            continue
        if x0 < min_x: min_x = x0
        if x1 < min_x: min_x = x1
        if x2 < min_x: min_x = x2
        if x0 > max_x: max_x = x0
        if x1 > max_x: max_x = x1
        if x2 > max_x: max_x = x2

        if y0 < min_y: min_y = y0
        if y1 < min_y: min_y = y1
        if y2 < min_y: min_y = y2
        if y0 > max_y: max_y = y0
        if y1 > max_y: max_y = y1
        if y2 > max_y: max_y = y2

        if z0 < min_z: min_z = z0
        if z1 < min_z: min_z = z1
        if z2 < min_z: min_z = z2
        if z0 > max_z: max_z = z0
        if z1 > max_z: max_z = z1
        if z2 > max_z: max_z = z2

        if stride == 1 or (idx % stride) == 0:
            tris.append((x0, y0, z0, x1, y1, z1, x2, y2, z2))

    if not tris or not isfinite(min_x):
        raise ValueError("STL mesh contains no valid finite triangles.")
    return {
        "triangles": tris,
        "bbox_min": [round(min_x, 4), round(min_y, 4), round(min_z, 4)],
        "bbox_max": [round(max_x, 4), round(max_y, 4), round(max_z, 4)],
        "extents_mm": [
            round(max_x - min_x, 4),
            round(max_y - min_y, 4),
            round(max_z - min_z, 4),
        ],
        "triangles_total": count,
        "triangles_rendered": len(tris),
        "format": "binary",
    }


def _parse_ascii_stl(raw: bytes) -> dict[str, Any]:
    try:
        text = raw.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError("Unsupported or corrupt STL file.") from exc
    if "vertex" not in text.lower():
        raise ValueError("Unsupported or corrupt STL file.")

    all_tris: list[tuple[float, float, float, float, float, float, float, float, float]] = []
    verts: list[tuple[float, float, float]] = []
    min_x = min_y = min_z = math.inf
    max_x = max_y = max_z = -math.inf
    isfinite = math.isfinite

    for line in text.splitlines():
        parts = line.strip().split()
        if len(parts) >= 4 and parts[0].lower() == "vertex":
            try:
                x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
            except ValueError:
                continue
            if not (isfinite(x) and isfinite(y) and isfinite(z)):
                continue
            verts.append((x, y, z))
            if len(verts) == 3:
                (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = verts
                verts.clear()
                if len(all_tris) >= MAX_TRIANGLES:
                    raise ValueError(f"STL mesh exceeds {MAX_TRIANGLES} triangles limit.")
                all_tris.append((x0, y0, z0, x1, y1, z1, x2, y2, z2))
                min_x = min(min_x, x0, x1, x2)
                max_x = max(max_x, x0, x1, x2)
                min_y = min(min_y, y0, y1, y2)
                max_y = max(max_y, y0, y1, y2)
                min_z = min(min_z, z0, z1, z2)
                max_z = max(max_z, z0, z1, z2)

    total = len(all_tris)
    if total == 0 or not isfinite(min_x):
        raise ValueError("ASCII STL contains no valid triangles.")
    stride = max(1, math.ceil(total / MAX_RENDER_TRIANGLES))
    rendered = all_tris if stride == 1 else all_tris[::stride]
    return {
        "triangles": rendered,
        "bbox_min": [round(min_x, 4), round(min_y, 4), round(min_z, 4)],
        "bbox_max": [round(max_x, 4), round(max_y, 4), round(max_z, 4)],
        "extents_mm": [
            round(max_x - min_x, 4),
            round(max_y - min_y, 4),
            round(max_z - min_z, 4),
        ],
        "triangles_total": total,
        "triangles_rendered": len(rendered),
        "format": "ascii",
    }


def load_stl_triangles(source: bytes | bytearray | str | Path) -> dict[str, Any]:
    """Load binary or ASCII STL triangles and exact bounding extents."""
    raw = _read_bytes(source)
    if len(raw) >= 84:
        count = struct.unpack_from("<I", raw, 80)[0]
        if count > 0 and 84 + 50 * count == len(raw):
            return _parse_binary_stl(raw, count)
    return _parse_ascii_stl(raw)


def _load_font(size: int) -> ImageFont.ImageFont:
    for candidate in (
        "DejaVuSans.ttf",
        "arial.ttf",
        "LiberationSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _mesh_winding_sign(
    tris: list[tuple[float, float, float, float, float, float, float, float, float]]
) -> int:
    """Return +1 for standard outward CCW winding, -1 for inverted, 0 if open/degenerate."""
    signed_vol6 = 0.0
    for x0, y0, z0, x1, y1, z1, x2, y2, z2 in tris:
        signed_vol6 += (
            x0 * (y1 * z2 - z1 * y2)
            + y0 * (z1 * x2 - x1 * z2)
            + z0 * (x1 * y2 - y1 * x2)
        )
    if signed_vol6 > 1e-6:
        return 1
    if signed_vol6 < -1e-6:
        return -1
    return 0


def _shade_color(nx: float, ny: float, nz: float, depth_t: float = 0.5) -> tuple[int, int, int]:
    # Ensure normal faces camera when double-sided fallback is active.
    if nz < 0.0:
        nx, ny, nz = -nx, -ny, -nz
    k = nx * _KEY_LIGHT[0] + ny * _KEY_LIGHT[1] + nz * _KEY_LIGHT[2]
    f = nx * _FILL_LIGHT[0] + ny * _FILL_LIGHT[1] + nz * _FILL_LIGHT[2]
    r_dot = nx * _RIM_LIGHT[0] + ny * _RIM_LIGHT[1] + nz * _RIM_LIGHT[2]
    base_light = (
        0.24
        + 0.58 * (k if k > 0.0 else 0.0)
        + 0.22 * (f if f > 0.0 else 0.0)
        + 0.08 * (r_dot if r_dot > 0.0 else 0.0)
    )
    # Subtle depth cue (nearer surfaces slightly brighter) makes recessed floors
    # and stepped ledges visually distinct even in pure orthographic top/front views.
    intensity = base_light * (0.82 + 0.22 * depth_t)
    # Steel-blue CAD drafting palette
    r = int(min(244, max(22, round(86 * intensity))))
    g = int(min(248, max(30, round(138 * intensity))))
    b = int(min(252, max(42, round(192 * intensity))))
    return (r, g, b)


def _render_panel(
    draw: ImageDraw.ImageDraw,
    tris: list[tuple[float, float, float, float, float, float, float, float, float]],
    center: tuple[float, float, float],
    ortho_span: float,
    winding_sign: int,
    panel_box: tuple[int, int, int, int],
    u_axis: tuple[float, float, float],
    v_axis: tuple[float, float, float],
    d_axis: tuple[float, float, float],
    is_iso: bool,
    label: str,
    sublabel: str,
    font: ImageFont.ImageFont,
    small_font: ImageFont.ImageFont,
) -> None:
    x0_box, y0_box, x1_box, y1_box = panel_box
    pw = x1_box - x0_box
    ph = y1_box - y0_box
    draw.rectangle(panel_box, fill=PANEL_BACKGROUND, outline=(203, 213, 225), width=1)

    cx, cy, cz = center
    ux, uy, uz = u_axis
    vx, vy, vz = v_axis
    dx, dy, dz = d_axis
    sqrt = math.sqrt

    # Store (centroid_depth, u0, v0, u1, v1, u2, v2, nx, ny, nz) before depth-cue shading.
    projected: list[tuple[float, float, float, float, float, float, float, float, float, float]] = []
    u_min = v_min = d_min = math.inf
    u_max = v_max = d_max = -math.inf

    for x0, y0, z0, x1, y1, z1, x2, y2, z2 in tris:
        ax = x0 - cx; ay = y0 - cy; az = z0 - cz
        bx = x1 - cx; by = y1 - cy; bz = z1 - cz
        ex = x2 - cx; ey = y2 - cy; ez = z2 - cz

        u0 = ax * ux + ay * uy + az * uz
        v0 = ax * vx + ay * vy + az * vz
        d0 = ax * dx + ay * dy + az * dz

        u1 = bx * ux + by * uy + bz * uz
        v1 = bx * vx + by * vy + bz * vz
        d1 = bx * dx + by * dy + bz * dz

        u2 = ex * ux + ey * uy + ez * uz
        v2 = ex * vx + ey * vy + ez * vz
        d2 = ex * dx + ey * dy + ez * dz

        # View-space normal via cross product of projected edges.
        e1u = u1 - u0; e1v = v1 - v0; e1d = d1 - d0
        e2u = u2 - u0; e2v = v2 - v0; e2d = d2 - d0
        nz = e1u * e2v - e1v * e2u
        if abs(nz) < 1e-10:
            continue
        if winding_sign > 0 and nz < 0.0:
            continue
        if winding_sign < 0 and nz > 0.0:
            continue

        nx = e1v * e2d - e1d * e2v
        ny = e1d * e2u - e1u * e2d
        nmag = sqrt(nx * nx + ny * ny + nz * nz)
        if nmag < 1e-12:
            continue
        inv_n = 1.0 / nmag
        depth_avg = (d0 + d1 + d2) / 3.0

        if depth_avg < d_min: d_min = depth_avg
        if depth_avg > d_max: d_max = depth_avg

        if is_iso:
            if u0 < u_min: u_min = u0
            if u1 < u_min: u_min = u1
            if u2 < u_min: u_min = u2
            if u0 > u_max: u_max = u0
            if u1 > u_max: u_max = u1
            if u2 > u_max: u_max = u2
            if v0 < v_min: v_min = v0
            if v1 < v_min: v_min = v1
            if v2 < v_min: v_min = v2
            if v0 > v_max: v_max = v0
            if v1 > v_max: v_max = v1
            if v2 > v_max: v_max = v2

        projected.append((depth_avg, u0, v0, u1, v1, u2, v2, nx * inv_n, ny * inv_n, nz * inv_n))

    projected.sort(key=lambda item: item[0])

    pad_top = 30
    pad_bottom = 24
    pad_side = 18
    avail_w = max(20, pw - 2 * pad_side)
    avail_h = max(20, ph - pad_top - pad_bottom)

    if is_iso and math.isfinite(u_min):
        span_u = max(u_max - u_min, 1e-6)
        span_v = max(v_max - v_min, 1e-6)
        scale = min(avail_w / span_u, avail_h / span_v)
        mid_u = 0.5 * (u_min + u_max)
        mid_v = 0.5 * (v_min + v_max)
    else:
        scale = min(avail_w, avail_h) / max(ortho_span, 1e-6)
        mid_u = 0.0
        mid_v = 0.0

    d_span = (d_max - d_min) if (math.isfinite(d_min) and d_max > d_min + 1e-6) else 0.0
    ox = x0_box + pad_side + 0.5 * avail_w
    oy = y0_box + pad_top + 0.5 * avail_h
    polygon = draw.polygon

    for depth_avg, u0, v0, u1, v1, u2, v2, nx, ny, nz in projected:
        depth_t = ((depth_avg - d_min) / d_span) if d_span > 0.0 else 0.5
        color = _shade_color(nx, ny, nz, depth_t)
        sx0 = ox + (u0 - mid_u) * scale
        sy0 = oy - (v0 - mid_v) * scale
        sx1 = ox + (u1 - mid_u) * scale
        sy1 = oy - (v1 - mid_v) * scale
        sx2 = ox + (u2 - mid_u) * scale
        sy2 = oy - (v2 - mid_v) * scale
        polygon(((sx0, sy0), (sx1, sy1), (sx2, sy2)), fill=color)

    # Panel title badge + dimension footer
    draw.rectangle((x0_box + 8, y0_box + 6, x0_box + 132, y0_box + 25), fill=(226, 232, 240))
    draw.text((x0_box + 13, y0_box + 9), label, fill=(15, 23, 42), font=font)
    if sublabel:
        draw.text((x0_box + 10, y1_box - 18), sublabel, fill=(71, 85, 105), font=small_font)


def render_stl_views(
    source: bytes | bytearray | str | Path,
    title: str = "",
    size: int = 800,
) -> tuple[bytes, dict[str, Any]]:
    """Render a 4-view PNG (Front, Right, Top, Isometric) from an STL mesh.

    Returns ``(png_bytes, metadata_dict)``.
    """
    mesh = load_stl_triangles(source)
    size = max(400, min(1600, int(size)))
    header_h = HEADER_HEIGHT
    img = Image.new("RGB", (size, size), PANEL_BACKGROUND)
    draw = ImageDraw.Draw(img)
    title_font = _load_font(14)
    label_font = _load_font(12)
    small_font = _load_font(11)

    bmin = mesh["bbox_min"]
    bmax = mesh["bbox_max"]
    ext = mesh["extents_mm"]
    center = (
        0.5 * (bmin[0] + bmax[0]),
        0.5 * (bmin[1] + bmax[1]),
        0.5 * (bmin[2] + bmax[2]),
    )
    ortho_span = max(ext[0], ext[1], ext[2], 1e-3)

    # Header banner
    draw.rectangle((0, 0, size, header_h), fill=(22, 27, 34))
    clean_title = " ".join(str(title or "CAD 4-View Preview").split())[:48]
    dim_text = f"{ext[0]:.2f} x {ext[1]:.2f} x {ext[2]:.2f} mm  |  {mesh['triangles_total']} tris"
    draw.text((12, 10), clean_title, fill=(241, 245, 249), font=title_font)
    draw.text((max(240, size - 295), 11), dim_text, fill=(148, 163, 184), font=label_font)

    half_w = size // 2
    grid_h = size - header_h
    half_h = grid_h // 2
    boxes = (
        (0, header_h, half_w, header_h + half_h),
        (half_w, header_h, size, header_h + half_h),
        (0, header_h + half_h, half_w, size),
        (half_w, header_h + half_h, size, size),
    )
    sublabels = (
        f"X {ext[0]:.1f} mm  x  Z {ext[2]:.1f} mm",
        f"Y {ext[1]:.1f} mm  x  Z {ext[2]:.1f} mm",
        f"X {ext[0]:.1f} mm  x  Y {ext[1]:.1f} mm",
        "3D Isometric (scaled to fit)",
    )

    tris = mesh["triangles"]
    winding_sign = (
        _mesh_winding_sign(tris)
        if mesh["triangles_rendered"] == mesh["triangles_total"]
        else 0
    )
    for (view_id, label, u_axis, v_axis, d_axis, is_iso), box, sub in zip(_VIEWS, boxes, sublabels):
        _render_panel(
            draw,
            tris,
            center,
            ortho_span,
            winding_sign,
            box,
            u_axis,
            v_axis,
            d_axis,
            is_iso,
            label,
            sub,
            label_font,
            small_font,
        )

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    png_bytes = buf.getvalue()
    meta = {
        "views": [v[0] for v in _VIEWS],
        "view_layout": dict(zip(
            ("upper left", "upper right", "lower left", "lower right"),
            (v[1] for v in _VIEWS), strict=True,
        )),
        "size": [size, size],
        "bytes": len(png_bytes),
        "extents_mm": ext,
        "triangles_total": mesh["triangles_total"],
        "triangles_rendered": mesh["triangles_rendered"],
        "format": mesh["format"],
    }
    return png_bytes, meta


def render_stl_file(
    stl_path: str | Path,
    out_png_path: str | Path | None = None,
    title: str = "",
    size: int = 800,
) -> tuple[bytes, dict[str, Any]]:
    """Render an STL file to 4-view PNG bytes and optionally save atomically."""
    src = Path(stl_path)
    png_bytes, meta = render_stl_views(src, title=title or src.name, size=size)
    if out_png_path is not None:
        dst = Path(out_png_path)
        dst.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".preview-", suffix=".png", dir=str(dst.parent))
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(png_bytes)
            os.replace(tmp_name, dst)
        except Exception:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
            raise
    return png_bytes, meta
