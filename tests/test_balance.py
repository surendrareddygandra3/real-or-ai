from src.data.balance import MAX_RATIO, SOFT_TOOL, find_extra
from src.data.sources import Source


def images(count, label, tool, start=0):
    return [
        Source(f"{label}/{tool[:4]}-{n:03d}.png", label, tool, "link", "CC0")
        for n in range(start, start + count)
    ]


def test_extra_soft_ai_images_and_extra_sharp_photos_are_left_out():
    soft = images(10, "real", "COCO") + images(20, "ai", SOFT_TOOL) + images(5, "ai", "Flux")
    sharp = images(30, "real", "COCO", start=100) + images(10, "ai", "Flux", start=100)
    sharpness = {s.file_name: 150.0 for s in soft} | {s.file_name: 5000.0 for s in sharp}

    extra = set(find_extra(soft + sharp, sharpness))
    kept_soft = [s for s in soft if s.file_name not in extra]
    kept_sharp = [s for s in sharp if s.file_name not in extra]
    assert sum(s.label == "ai" for s in kept_soft) == 10 * MAX_RATIO
    assert sum(s.label == "real" for s in kept_sharp) == 10 * MAX_RATIO
    # Only the soft tool gives images away, as long as it has enough
    assert sum(s.source_or_tool == "Flux" for s in kept_soft) == 5


def test_balanced_images_stay_and_the_result_is_always_the_same():
    balanced = images(10, "real", "COCO") + images(10, "ai", "Flux")
    assert find_extra(balanced, {s.file_name: 700.0 for s in balanced}) == []
    many = images(50, "real", "COCO") + images(10, "ai", "Flux")
    sharpness = {s.file_name: 700.0 for s in many}
    assert find_extra(many, sharpness) == find_extra(many[::-1], sharpness)
