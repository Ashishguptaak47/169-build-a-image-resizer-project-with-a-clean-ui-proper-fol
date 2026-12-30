# Modern Image Resizer

A fast, versatile Python image resizing application featuring a modern graphical user interface and batch folder processing.

## Features

- **Flexible Resizing**: Scale by absolute pixel dimensions, percentage, or social/web presets.
- **Aspect Ratio Locking**: Keep original proportions or allow custom stretching and cropping.
- **Batch Folder Processing**: Convert single files or whole directories at once.
- **Multi-Format Conversion**: Export to JPEG, PNG, WEBP, or retain original format.
- **Quality & Compression**: Configurable compression level for web optimization.
- **Interactive GUI & CLI**: Clean Tkinter desktop interface with live thumbnail preview and non-blocking background workers, plus automated CLI support.

## Installation

```bash
pip install -r requirements.txt
```

## Running the UI

```bash
python main.py
```

## Running via Command Line

```bash
# Resize a single image to 800x600
python main.py --cli --input photo.jpg --output output/ --width 800 --height 600

# Batch resize a whole folder to 50% scale
python main.py --cli --input ./photos_dir --output ./resized --percent 50 --format WEBP
```

## Running Tests

```bash
pytest
```
