"""Check simultaneously visible text, in canonical final-resolution pixels."""

from itertools import combinations

from .errors import ReelError


def segment_hits_box(start, end, box):
    """Closed 2D segment/rectangle intersection, including zero-length segments."""
    low, high = 0.0, 1.0
    for axis in range(2):
        delta = end[axis] - start[axis]
        if abs(delta) < 1e-12:
            if not box[axis] <= start[axis] <= box[axis + 2]:
                return False
        else:
            near, far = sorted(
                ((box[axis] - start[axis]) / delta, (box[axis + 2] - start[axis]) / delta)
            )
            low, high = max(low, near), min(high, far)
            if low > high:
                return False
    return True


def visible_text_boxes(roots, text_types, roles=None):
    """Read settled native text boxes, counting an equation/number only once.

    The renderer supplies its actual Manim classes. Core startup does not
    import Manim, and invisible glyph families do not become false collisions.
    """
    boxes, seen = [], set()
    roles = roles or {}

    def visit(obj):
        if id(obj) in seen:
            return
        seen.add(id(obj))
        if isinstance(obj, text_types):
            family = obj.get_family()
            if not any(
                part.has_points()
                and max(float(part.get_fill_opacity()), float(part.get_stroke_opacity())) > 0.001
                for part in family
            ):
                return
            role = roles.get(id(obj), type(obj).__name__)
            boxes.append(
                {
                    "slot": role + "." + str(len(boxes)),
                    "role": role,
                    "bbox_final_px": [
                        float((obj.get_left()[0] + 4.5) * 120),
                        float((8 - obj.get_top()[1]) * 120),
                        float((obj.get_right()[0] + 4.5) * 120),
                        float((8 - obj.get_bottom()[1]) * 120),
                    ],
                }
            )
            return  # Outer MathTex/DecimalNumber owns its nested glyphs.
        for child in obj.submobjects:
            visit(child)

    for root in roots:
        visit(root)
    return boxes


def check_text_boxes(boxes, gap=14):
    pairs = 0
    for item in boxes:
        x0, y0, x1, y1 = item["bbox_final_px"]
        if not (72 <= x0 < x1 <= 900 and 240 <= y0 < y1 <= 1235):
            raise ReelError(
                "text_layout_bounds", "Readable " + item["slot"] + " leaves its content region", 4
            )
    for left, right in combinations(boxes, 2):
        pairs += 1
        a, b = left["bbox_final_px"], right["bbox_final_px"]
        separated = (
            a[2] + gap <= b[0] or b[2] + gap <= a[0] or a[3] + gap <= b[1] or b[3] + gap <= a[1]
        )
        if not separated:
            raise ReelError(
                "text_layout_overlap",
                "Simultaneously visible text collides: "
                + left["slot"]
                + " "
                + str(a)
                + " / "
                + right["slot"]
                + " "
                + str(b),
                4,
            )
    return {"passed": True, "pairs_checked": pairs, "minimum_gap_px": gap}
