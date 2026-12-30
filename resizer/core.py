from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Callable, List, Optional, Tuple
from PIL import Image, ImageOps


class ResizeMode(str, Enum):
    DIMENSIONS = "dimensions"
    PERCENTAGE = "percentage"
    FIT = "fit"


@dataclass
class ImageResizeOptions:
    mode: ResizeMode = ResizeMode.DIMENSIONS
    width: Optional[int] = None
    height: Optional[int] = None
    percent: Optional[float] = 100.0
    keep_aspect_ratio: bool = True
    output_format: Optional[str] = None  # None means preserve original
    quality: int = 85


SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}


def calculate_dimensions(
    orig_w: int,
    orig_h: int,
    options: ImageResizeOptions
) -> Tuple[int, int]:
    if options.mode == ResizeMode.PERCENTAGE:
        factor = (options.percent or 100.0) / 100.0
        new_w = max(1, int(orig_w * factor))
        new_h = max(1, int(orig_h * factor))
        return new_w, new_h

    target_w = options.width
    target_h = options.height

    if not target_w and not target_h:
        return orig_w, orig_h

    if options.keep_aspect_ratio:
        aspect = orig_w / orig_h
        if target_w and not target_h:
            return max(1, target_w), max(1, int(target_w / aspect))
        if target_h and not target_w:
            return max(1, int(target_h * aspect)), max(1, target_h)
        if target_w and target_h:
            # Fit within bounding box
            scale = min(target_w / orig_w, target_h / orig_h)
            return max(1, int(orig_w * scale)), max(1, int(orig_h * scale))

    # Unconstrained dimensions
    return max(1, target_w or orig_w), max(1, target_h or orig_h)


def resize_image(image: Image.Image, options: ImageResizeOptions) -> Image.Image:
    image = ImageOps.exif_transpose(image)
    new_size = calculate_dimensions(image.width, image.height, options)
    return image.resize(new_size, Image.Resampling.LANCZOS)


def save_image(
    image: Image.Image,
    destination: Path,
    output_format: Optional[str] = None,
    quality: int = 85
) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    fmt = (output_format or destination.suffix.replace(".", "")).upper()
    if fmt == "JPG":
        fmt = "JPEG"

    # RGBA cannot be directly saved to JPEG
    if fmt == "JPEG" and image.mode in ("RGBA", "LA", "P"):
        background = Image.new("RGB", image.size, (255, 255, 255))
        if image.mode == "P":
            image = image.convert("RGBA")
        background.paste(image, mask=image.split()[-1] if "A" in image.getbands() else None)
        image = background
    elif fmt != "JPEG" and image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGBA")

    target_suffix = f".{fmt.lower()}" if fmt != "JPEG" else ".jpg"
    final_path = destination.with_suffix(target_suffix)
    
    save_kwargs = {}
    if fmt in ("JPEG", "WEBP"):
        save_kwargs["quality"] = max(1, min(100, quality))
        save_kwargs["optimize"] = True

    image.save(final_path, format=fmt, **save_kwargs)
    return final_path


def process_batch(
    file_paths: List[Path],
    output_dir: Path,
    options: ImageResizeOptions,
    progress_callback: Optional[Callable[[int, int, Path], None]] = None
) -> List[Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    results: List[Path] = []
    total = len(file_paths)

    for idx, path in enumerate(file_paths, start=1):
        try:
            with Image.open(path) as img:
                resized = resize_image(img, options)
                dest_file = output_dir / path.name
                saved_file = save_image(resized, dest_file, options.output_format, options.quality)
                results.append(saved_file)
        except Exception as err:
            # Still notify progress even on skip
            print(f"Warning: Skipping {path.name} due to error: {err}")
        finally:
            if progress_callback:
                progress_callback(idx, total, path)

    return results
