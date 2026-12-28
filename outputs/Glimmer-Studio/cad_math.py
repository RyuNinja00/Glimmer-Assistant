"""Deterministic rectangular fit and drill-pattern calculations in millimeters."""
import math


def _number(value):
    try:
        return type(value) in (float, int) and math.isfinite(value)
    except OverflowError:
        return False


def _vector(values, n, label):
    if not isinstance(values, (list, tuple)) or len(values) != n or not all(map(_number, values)):
        raise ValueError(f"{label} needs {n} finite numbers")
    return values


def _axis(along, across, room, yaw):
    """Peak projection over [-yaw, yaw] and first limiting angle in [0, 90]."""
    peak = math.atan2(across, along)
    radius = math.hypot(along, across)
    span = radius if yaw >= peak else along * math.cos(yaw) + across * math.sin(yaw)
    if room < along and not math.isclose(room, along, rel_tol=0, abs_tol=5e-9):
        limit = None
    elif room >= radius or math.isclose(room, radius, rel_tol=0, abs_tol=5e-9):
        limit = 90.0
    elif room <= along:
        limit = 0.0
    else:
        # First crossing on the rising side. The falling side is outside the
        # guaranteed interval, even when the end orientation happens to fit.
        limit = math.degrees(peak - math.acos(room / radius))
    return span, limit


def fit(part, space, gap, yaw_deg, part_tol, space_tol, drift):
    n = len(part)
    if n not in (2, 3) or len(space) != n or not _number(gap) or not 0 <= gap <= 1e6:
        raise ValueError("Need matching XY or XYZ dimensions and a nonnegative gap")
    if not all(_number(v) and 0 < v <= 1e7 for v in (*part, *space)):
        raise ValueError("Part and space dimensions must be positive and at most 10000000 mm")
    if not _number(yaw_deg) or yaw_deg < 0:
        raise ValueError("yaw_deg is a nonnegative half-range about Z in degrees")

    def offsets(values, label):
        items = [0] * n if values is None else _vector(values, n, label)
        if any(x < 0 or x > 1e7 for x in items):
            raise ValueError(f"{label} needs nonnegative offsets up to 10000000 mm")
        return items

    pt = offsets(part_tol, "part_tolerance_mm")
    st = offsets(space_tol, "space_tolerance_mm")
    shift = offsets(drift, "center_drift_mm")
    if any(p <= t for p, t in zip(part, pt)) or any(s <= t for s, t in zip(space, st)):
        raise ValueError("Each size must remain positive at its lower tolerance limit")

    spans = [p + t for p, t in zip(part, pt)]
    allowance = [s - t - 2 * (gap + d) for s, t, d in zip(space, st, shift)]
    yaw = math.radians(min(yaw_deg, 90))
    x, y = spans[:2]
    spans[0], ax = _axis(x, y, allowance[0], yaw)
    spans[1], ay = _axis(y, x, allowance[1], yaw)
    remaining = [round(a - w, 8) for a, w in zip(allowance, spans)]
    axes = "XYZ"[:n]
    advanced = n == 2 or yaw_deg != 0 or any(v is not None for v in (part_tol, space_tol, drift))
    result = {
        f"remaining_{axes.lower()}_mm": remaining,
        "fits": min(remaining) >= 0,
        "per_side_available_mm": [round((s - t - w) / 2 - d, 8)
                                  for s, t, w, d in zip(space, st, spans, shift)],
        "limiting_axes": [a for a, r in zip(axes, remaining) if r == min(remaining)],
        "minimum_space_mm": [round(w + t + 2 * (gap + d), 8) for w, t, d in zip(spans, st, shift)],
        "scope": "Aligned bounding boxes only",
    }
    if advanced:
        z_ok = n == 2 or remaining[2] >= 0
        limit = min(ax, ay) if ax is not None and ay is not None and z_ok else None
        result.update(
            scope="Rectangular envelopes over ±yaw about center Z. Independent worst cases. "
                  "Yaw limits from zero, null if aligned fit fails, 90 covers all orientations.",
            yaw_deg=yaw_deg,
            max_span_mm=[round(v, 8) for v in spans],
            margin_per_side_mm=[round(r / 2, 8) for r in remaining],
            increase_space_mm=[max(0, -r) for r in remaining],
            axis_yaw_limits_deg={"X": ax, "Y": ay},
            max_yaw_deg=limit,
        )
    return result


def transform_holes(holes, transform):
    """Map source hole triples to CAD triples, keeping each diameter with its center."""
    keys = {"flip_x", "flip_y", "rotate_deg", "cos_sin", "translate_mm", "process_matrix", "diameter_add_mm"}
    if not isinstance(transform, dict) or set(transform) - keys:
        raise ValueError("hole_transform accepts " + ", ".join(sorted(keys)))
    if not isinstance(holes, list) or len(holes) > 100:
        raise ValueError("Expected a list of up to 100 holes")
    flip_x, flip_y = (transform.get(k, False) for k in ("flip_x", "flip_y"))
    if type(flip_x) is not bool or type(flip_y) is not bool:
        raise ValueError("flip_x and flip_y must be true or false")
    if "cos_sin" in transform:
        if "rotate_deg" in transform:
            raise ValueError("Choose rotate_deg or cos_sin")
        c, s = _vector(transform["cos_sin"], 2, "cos_sin")
        if not math.isclose(math.hypot(c, s), 1, abs_tol=1e-6):
            raise ValueError("cos_sin must be a unit vector")
    else:
        degrees = transform.get("rotate_deg", 0)
        if not _number(degrees):
            raise ValueError("rotate_deg needs a finite angle")
        theta = math.radians(degrees)
        c, s = math.cos(theta), math.sin(theta)
    dx, dy = _vector(transform.get("translate_mm", [0, 0]), 2, "translate_mm")
    add = transform.get("diameter_add_mm", 0)
    if not _number(add):
        raise ValueError("diameter_add_mm needs a finite number")
    matrix = transform.get("process_matrix", [[1, 0], [0, 1]])
    if not isinstance(matrix, list) or len(matrix) != 2:
        raise ValueError("process_matrix needs two rows mapping CAD to finished XY")
    a, b = _vector(matrix[0], 2, "process_matrix row 1")
    e, f = _vector(matrix[1], 2, "process_matrix row 2")
    scale = max(abs(a), abs(b), abs(e), abs(f))
    det = a * f - b * e
    if not math.isfinite(det) or abs(det) <= 1e-12 * scale * scale:
        raise ValueError("process_matrix must be invertible and well conditioned")
    mapped = []
    for i, row in enumerate(holes):
        u, v, d = _vector(row, 3, f"hole {i} [x, y, diameter]")
        u, v = -u if flip_x else u, -v if flip_y else v
        x, y = c * u - s * v + dx, s * u + c * v + dy
        result = [(f * x - b * y) / det, (a * y - e * x) / det, d + add]
        if not all(map(_number, result)) or d <= 0 or result[2] <= 0:
            raise ValueError(f"Check hole {i} transform and diameter")
        mapped.append(result)
    return mapped
