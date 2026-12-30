import os
from pathlib import Path
import pytest
from PIL import Image
from resizer.core import (
    ImageResizeOptions,
    ResizeMode,
    calculate_dimensions,
    resize_image,
    save_image,
    process_batch,
)


@pytest.fixture
def sample_image(tmp_path: Path) -> Path:
    img_path = tmp_path / "sample.png"
    image = Image.new("RGBA", (1000, 500), color=(255, 0, 0, 128))
    image.save(img_path)
    return img_path


def test_calculate_dimensions_aspect_ratio():
    opts = ImageResizeOptions(
        mode=ResizeMode.DIMENSIONS,
        width=500,
        height=None,
        keep_aspect_ratio=True
    )
    w, h = calculate_dimensions(1000, 500, opts)
    assert w == 500
    assert h == 250


def test_calculate_dimensions_bounding_box():
    opts = ImageResizeOptions(
        mode=ResizeMode.DIMENSIONS,
        width=400,
        height=400,
        keep_aspect_ratio=True
    )
    # 1000x500 scaled to fit in 400x400 -> 400x200
    w, h = calculate_dimensions(1000, 500, opts)
    assert w == 400
    assert h == 200


def test_calculate_dimensions_percent():
    opts = ImageResizeOptions(mode=ResizeMode.PERCENTAGE, percent=50.0)
    w, h = calculate_dimensions(1000, 500, opts)
    assert w == 500
    assert h == 250


def test_resize_image_dimensions(sample_image: Path):
    with Image.open(sample_image) as img:
        opts = ImageResizeOptions(mode=ResizeMode.DIMENSIONS, width=300, height=150)
        res = resize_image(img, opts)
        assert res.size == (300, 150)


def test_save_image_rgba_to_jpeg(sample_image: Path, tmp_path: Path):
    with Image.open(sample_image) as img:
        dest = tmp_path / "converted.jpg"
        saved_file = save_image(img, dest, output_format="JPEG", quality=90)
        assert saved_file.exists()
        assert saved_file.suffix == ".jpg"
        with Image.open(saved_file) as out_img:
            assert out_img.format == "JPEG"
            assert out_img.mode == "RGB"


def test_process_batch(tmp_path: Path):
    # Generate multiple test images in input directory
    in_dir = tmp_path / "inputs"
    in_dir.mkdir()
    out_dir = tmp_path / "outputs"

    files = []
    for i in range(3):
        p = in_dir / f"photo_{i}.png"
        img = Image.new("RGB", (200, 200), color=(i * 40, i * 40, i * 40))
        img.save(p)
        files.append(p)

    opts = ImageResizeOptions(mode=ResizeMode.DIMENSIONS, width=100, height=100, output_format="WEBP")
    processed = process_batch(files, out_dir, opts)

    assert len(processed) == 3
    for p in processed:
        assert p.exists()
        assert p.suffix == ".webp"
        with Image.open(p) as res:
            assert res.size == (100, 100)
