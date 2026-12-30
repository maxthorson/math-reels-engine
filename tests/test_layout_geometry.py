"""Native-independent geometry regressions for readable graph labels."""


def test_endpoint_line_collision_detects_crossings_and_degenerate_segments():
    from math_reels.layout_checks import segment_hits_box

    box = [1, 1, 2, 2]
    assert segment_hits_box([0, 0], [3, 3], box)
    assert segment_hits_box([3, 3], [0, 0], box)
    assert segment_hits_box([0, 1], [3, 1], box)
    assert not segment_hits_box([0, 0], [0, 3], box)
    assert not segment_hits_box([0, 0], [0.5, 0.5], box)
    assert segment_hits_box([1.5, 1.5], [1.5, 1.5], box)
    assert not segment_hits_box([0, 0], [0, 0], box)
