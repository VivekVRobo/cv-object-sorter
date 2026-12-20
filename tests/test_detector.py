import numpy as np
import pytest

from cv_sorter.detector import detect_colored_objects


@pytest.mark.parametrize("min_area", [-1.0, float("nan"), float("inf"), float("-inf")])
def test_detect_rejects_negative_or_non_finite_min_area(min_area):
    frame = np.zeros((8, 8, 3), dtype=np.uint8)

    with pytest.raises(ValueError, match="finite, non-negative"):
        detect_colored_objects(frame, {}, min_area=min_area)


def test_detect_allows_zero_min_area():
    frame = np.zeros((8, 8, 3), dtype=np.uint8)

    assert detect_colored_objects(frame, {}, min_area=0) == []
