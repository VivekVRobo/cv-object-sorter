from pathlib import Path

import cv2
import numpy as np

from cv_sorter.evaluation import (
    LabeledPrediction,
    dataset_manifest_sha256,
    evaluate_dataset,
    evaluate_predictions,
    sha256_file,
)


def test_evaluate_predictions_builds_confusion_and_per_class_accuracy():
    rows = [
        LabeledPrediction("a", "red", "red", 1, 1000.0),
        LabeledPrediction("b", "red", "green", 1, 1000.0),
        LabeledPrediction("c", "green", "green", 1, 1000.0),
        LabeledPrediction("d", "unknown", "unknown", 0, None),
    ]

    report = evaluate_predictions(rows)

    assert report["samples"] == 4
    assert report["correct"] == 3
    assert report["accuracy"] == 0.75
    assert report["confusion_matrix"]["red"]["red"] == 1
    assert report["confusion_matrix"]["red"]["green"] == 1
    assert report["per_class"]["red"]["accuracy"] == 0.5
    assert report["per_class"]["green"]["accuracy"] == 1.0
    assert report["per_class"]["unknown"]["accuracy"] == 1.0
    assert len(report["dataset_manifest_sha256"]) == 64


def test_dataset_manifest_changes_when_image_identity_changes(tmp_path: Path):
    first = tmp_path / "first.bin"
    second = tmp_path / "second.bin"
    first.write_bytes(b"image-a")
    second.write_bytes(b"image-b")

    first_hash = sha256_file(first)
    second_hash = sha256_file(second)

    rows = [
        LabeledPrediction("first.png", "red", "red", 1, 10.0, first_hash),
        LabeledPrediction("second.png", "green", "green", 1, 20.0, second_hash),
    ]
    original = dataset_manifest_sha256(rows)

    first.write_bytes(b"image-a-changed")
    changed_hash = sha256_file(first)
    changed_rows = [
        LabeledPrediction("first.png", "red", "red", 1, 10.0, changed_hash),
        LabeledPrediction("second.png", "green", "green", 1, 20.0, second_hash),
    ]

    assert original != dataset_manifest_sha256(changed_rows)


def test_dataset_manifest_distinguishes_delimiters_inside_fields():
    image_hash = "0" * 64
    path_contains_tab = LabeledPrediction("a\tb", "c", "c", 1, 10.0, image_hash)
    label_contains_tab = LabeledPrediction("a", "b\tc", "b\tc", 1, 10.0, image_hash)

    assert dataset_manifest_sha256([path_contains_tab]) != dataset_manifest_sha256([label_contains_tab])


def test_dataset_manifest_is_stable_when_dataset_root_moves(tmp_path: Path):
    image = np.zeros((8, 8, 3), dtype=np.uint8)
    first_root = tmp_path / "first-root"
    second_root = tmp_path / "second-root"

    for root in (first_root, second_root):
        label_dir = root / "red"
        label_dir.mkdir(parents=True)
        assert cv2.imwrite(str(label_dir / "sample.png"), image)

    first_report, first_rows = evaluate_dataset(first_root, {})
    second_report, second_rows = evaluate_dataset(second_root, {})

    assert first_rows[0].source == "red/sample.png"
    assert second_rows[0].source == "red/sample.png"
    assert first_report["dataset_manifest_sha256"] == second_report["dataset_manifest_sha256"]
