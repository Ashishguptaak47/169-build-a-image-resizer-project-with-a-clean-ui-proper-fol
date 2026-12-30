import argparse
import os
import sys
import threading
from pathlib import Path
from typing import List, Optional
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk

from resizer.core import (
    ImageResizeOptions,
    ResizeMode,
    SUPPORTED_EXTENSIONS,
    process_batch,
    resize_image,
)


class ImageResizerApp(tk.Tk):
    PRESETS = {
        "Custom": None,
        "FHD (1920x1080)": (1920, 1080),
        "HD (1280x720)": (1280, 720),
        "Instagram Square (1080x1080)": (1080, 1080),
        "Web Avatar (256x256)": (256, 256),
        "Thumbnail (150x150)": (150, 150),
    }

    def __init__(self):
        super().__init__()
        self.title("PhotoResizer Pro")
        self.geometry("960x650")
        self.minsize(850, 550)
        self.selected_files: List[Path] = []
        self.preview_image_ref = None
        self.is_processing = False

        self._setup_styles()
        self._build_layout()

    def _setup_styles(self):
        self.style = ttk.Style(self)
        self.style.theme_use("clam")
        self.configure(bg="#f4f6f9")

        self.style.configure("TFrame", background="#f4f6f9")
        self.style.configure("Card.TFrame", background="#ffffff", relief="flat")
        self.style.configure("TLabel", background="#ffffff", font=("Segoe UI", 9))
        self.style.configure("Header.TLabel", background="#f4f6f9", font=("Segoe UI", 14, "bold"))
        self.style.configure("SubHeader.TLabel", background="#ffffff", font=("Segoe UI", 10, "bold"))
        self.style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), background="#2563eb", foreground="#ffffff")
        self.style.map("Accent.TButton", background=[("active", "#1d4ed8")])

    def _build_layout(self):
        # Top Banner
        header_frame = ttk.Frame(self)
        header_frame.pack(fill="x", padx=20, pady=(15, 10))
        ttk.Label(header_frame, text="Image Resizer & Converter", style="Header.TLabel").pack(side="left")

        # Main Content Panes
        container = ttk.Frame(self)
        container.pack(fill="both", expand=True, padx=20, pady=5)

        # Left: File Management & Queue
        left_frame = ttk.Frame(container, style="Card.TFrame", padding=10)
        left_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

        btn_box = ttk.Frame(left_frame, style="Card.TFrame")
        btn_box.pack(fill="x", pady=(0, 10))
        ttk.Button(btn_box, text="Add Files", command=self._add_files).pack(side="left", padx=2)
        ttk.Button(btn_box, text="Add Folder", command=self._add_folder).pack(side="left", padx=2)
        ttk.Button(btn_box, text="Clear List", command=self._clear_files).pack(side="right", padx=2)

        self.file_listbox = tk.Listbox(left_frame, selectmode=tk.SINGLE, borderwidth=1, relief="solid", font=("Segoe UI", 9))
        self.file_listbox.pack(fill="both", expand=True, pady=(0, 5))
        self.file_listbox.bind("<<ListboxSelect>>", self._on_image_selected)

        self.lbl_queue_stats = ttk.Label(left_frame, text="0 items queued")
        self.lbl_queue_stats.pack(anchor="w")

        # Right: Settings & Preview
        right_frame = ttk.Frame(container, style="Card.TFrame", padding=15, width=380)
        right_frame.pack(side="right", fill="y")
        right_frame.pack_propagate(False)

        # Preview Box
        ttk.Label(right_frame, text="Selected Preview", style="SubHeader.TLabel").pack(anchor="w", pady=(0, 5))
        self.preview_canvas = tk.Canvas(right_frame, width=220, height=140, bg="#e5e7eb", highlightthickness=0)
        self.preview_canvas.pack(pady=(0, 10))
        self.lbl_preview_info = ttk.Label(right_frame, text="No image selected", foreground="#64748b")
        self.lbl_preview_info.pack(pady=(0, 10))

        # Resize Settings
        ttk.Label(right_frame, text="Resize Settings", style="SubHeader.TLabel").pack(anchor="w", pady=(5, 5))

        # Preset Selection
        preset_box = ttk.Frame(right_frame, style="Card.TFrame")
        preset_box.pack(fill="x", pady=2)
        ttk.Label(preset_box, text="Preset:").pack(side="left")
        self.preset_var = tk.StringVar(value="Custom")
        self.preset_combo = ttk.Combobox(preset_box, textvariable=self.preset_var, values=list(self.PRESETS.keys()), state="readonly")
        self.preset_combo.pack(side="right", fill="x", expand=True, padx=(10, 0))
        self.preset_combo.bind("<<ComboboxSelected>>", self._on_preset_change)

        # Dimension Controls
        dim_frame = ttk.Frame(right_frame, style="Card.TFrame")
        dim_frame.pack(fill="x", pady=4)
        ttk.Label(dim_frame, text="W:").pack(side="left")
        self.txt_width = ttk.Entry(dim_frame, width=6)
        self.txt_width.pack(side="left", padx=(5, 15))
        self.txt_width.insert(0, "1080")

        ttk.Label(dim_frame, text="H:").pack(side="left")
        self.txt_height = ttk.Entry(dim_frame, width=6)
        self.txt_height.pack(side="left", padx=(5, 0))
        self.txt_height.insert(0, "1080")

        self.lock_aspect_var = tk.BooleanVar(value=True)
        chk_aspect = ttk.Checkbutton(right_frame, text="Maintain Aspect Ratio", variable=self.lock_aspect_var)
        chk_aspect.pack(anchor="w", pady=2)

        # Scale Percentage
        scale_box = ttk.Frame(right_frame, style="Card.TFrame")
        scale_box.pack(fill="x", pady=4)
        self.use_scale_var = tk.BooleanVar(value=False)
        chk_scale = ttk.Checkbutton(scale_box, text="By %:", variable=self.use_scale_var)
        chk_scale.pack(side="left")
        self.scale_slider = ttk.Scale(scale_box, from_=10, to=200, value=100, orient="horizontal")
        self.scale_slider.pack(side="left", fill="x", expand=True, padx=(5, 5))
        self.lbl_scale_val = ttk.Label(scale_box, text="100%")
        self.lbl_scale_val.pack(side="right")
        self.scale_slider.configure(command=lambda val: self.lbl_scale_val.config(text=f"{int(float(val))}%"))

        # Format & Quality
        fmt_box = ttk.Frame(right_frame, style="Card.TFrame")
        fmt_box.pack(fill="x", pady=4)
        ttk.Label(fmt_box, text="Format:").pack(side="left")
        self.format_var = tk.StringVar(value="Original")
        self.fmt_combo = ttk.Combobox(fmt_box, textvariable=self.format_var, values=["Original", "JPEG", "PNG", "WEBP"], state="readonly", width=10)
        self.fmt_combo.pack(side="left", padx=(5, 10))

        ttk.Label(fmt_box, text="Quality:").pack(side="left")
        self.quality_spin = ttk.Spinbox(fmt_box, from_=1, to=100, width=5)
        self.quality_spin.pack(side="left", padx=5)
        self.quality_spin.set(85)

        # Output Folder Picker
        out_box = ttk.Frame(right_frame, style="Card.TFrame")
        out_box.pack(fill="x", pady=(10, 5))
        self.txt_out_folder = ttk.Entry(out_box)
        self.txt_out_folder.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.txt_out_folder.insert(0, str(Path.home() / "Resized_Images"))
        ttk.Button(out_box, text="Browse", command=self._browse_output_dir).pack(side="right")

        # Process Action
        self.btn_run = ttk.Button(right_frame, text="Start Resizing", style="Accent.TButton", command=self._start_processing)
        self.btn_run.pack(fill="x", pady=(15, 5))

        self.progress_bar = ttk.Progressbar(right_frame, mode="determinate")
        self.progress_bar.pack(fill="x", pady=(0, 5))
        self.lbl_status = ttk.Label(right_frame, text="Ready", foreground="#475569")
        self.lbl_status.pack(anchor="center")

    def _on_preset_change(self, event=None):
        preset = self.preset_var.get()
        dims = self.PRESETS.get(preset)
        if dims:
            self.use_scale_var.set(False)
            self.txt_width.delete(0, tk.END)
            self.txt_width.insert(0, str(dims[0]))
            self.txt_height.delete(0, tk.END)
            self.txt_height.insert(0, str(dims[1]))

    def _add_files(self):
        patterns = " ".join(f"*{ext}" for ext in sorted(SUPPORTED_EXTENSIONS))
        files = filedialog.askopenfilenames(title="Select Images", filetypes=[("Image Files", patterns)])
        if files:
            for f in files:
                p = Path(f)
                if p not in self.selected_files:
                    self.selected_files.append(p)
                    self.file_listbox.insert(tk.END, p.name)
            self._update_stats()

    def _add_folder(self):
        folder = filedialog.askdirectory(title="Select Folder")
        if folder:
            dir_path = Path(folder)
            added = 0
            for item in dir_path.rglob("*"):
                if item.suffix.lower() in SUPPORTED_EXTENSIONS and item not in self.selected_files:
                    self.selected_files.append(item)
                    self.file_listbox.insert(tk.END, item.name)
                    added += 1
            self._update_stats()

    def _clear_files(self):
        self.selected_files.clear()
        self.file_listbox.delete(0, tk.END)
        self.preview_canvas.delete("all")
        self.lbl_preview_info.config(text="No image selected")
        self._update_stats()

    def _update_stats(self):
        self.lbl_queue_stats.config(text=f"{len(self.selected_files)} items queued")

    def _browse_output_dir(self):
        folder = filedialog.askdirectory(title="Select Output Folder")
        if folder:
            self.txt_out_folder.delete(0, tk.END)
            self.txt_out_folder.insert(0, folder)

    def _on_image_selected(self, event):
        selected_indices = self.file_listbox.curselection()
        if not selected_indices:
            return
        index = selected_indices[0]
        path = self.selected_files[index]
        try:
            with Image.open(path) as img:
                w, h = img.size
                self.lbl_preview_info.config(text=f"{path.name}\nOriginal: {w}x{h} px | {img.format}")
                
                # Render thumbnail to canvas
                thumb = img.copy()
                thumb.thumbnail((220, 140), Image.Resampling.LANCZOS)
                self.preview_image_ref = ImageTk.PhotoImage(thumb)
                self.preview_canvas.delete("all")
                self.preview_canvas.create_image(110, 70, image=self.preview_image_ref)
        except Exception as e:
            self.lbl_preview_info.config(text=f"Preview failed: {e}")

    def _get_options(self) -> Optional[ImageResizeOptions]:
        try:
            fmt = self.format_var.get()
            target_fmt = None if fmt == "Original" else fmt
            quality = int(self.quality_spin.get())

            if self.use_scale_var.get():
                return ImageResizeOptions(
                    mode=ResizeMode.PERCENTAGE,
                    percent=float(self.scale_slider.get()),
                    output_format=target_fmt,
                    quality=quality
                )
            else:
                w = int(self.txt_width.get().strip() or 0)
                h = int(self.txt_height.get().strip() or 0)
                if w <= 0 and h <= 0:
                    messagebox.showerror("Validation Error", "Width or Height must be greater than 0.")
                    return None
                return ImageResizeOptions(
                    mode=ResizeMode.DIMENSIONS,
                    width=w if w > 0 else None,
                    height=h if h > 0 else None,
                    keep_aspect_ratio=self.lock_aspect_var.get(),
                    output_format=target_fmt,
                    quality=quality
                )
        except ValueError as e:
            messagebox.showerror("Invalid Input", f"Please check your input values: {e}")
            return None

    def _start_processing(self):
        if not self.selected_files:
            messagebox.showwarning("Empty Queue", "Please add images to resize.")
            return

        output_dir = Path(self.txt_out_folder.get().strip())
        options = self._get_options()
        if not options:
            return

        self.is_processing = True
        self.btn_run.config(state="disabled")
        self.progress_bar["value"] = 0
        self.lbl_status.config(text="Processing...")

        thread = threading.Thread(target=self._run_batch, args=(list(self.selected_files), output_dir, options), daemon=True)
        thread.start()

    def _run_batch(self, files: List[Path], output_dir: Path, options: ImageResizeOptions):
        def on_step(current, total, file_path):
            pct = int((current / total) * 100)
            self.after(0, lambda: self._update_progress(pct, f"{current}/{total} - {file_path.name}"))

        results = process_batch(files, output_dir, options, progress_callback=on_step)
        self.after(0, lambda: self._on_finish(len(results), output_dir))

    def _update_progress(self, percent: int, msg: str):
        self.progress_bar["value"] = percent
        self.lbl_status.config(text=msg)

    def _on_finish(self, count: int, output_dir: Path):
        self.is_processing = False
        self.btn_run.config(state="normal")
        self.lbl_status.config(text=f"Finished! Saved {count} images.")
        messagebox.showinfo("Complete", f"Successfully resized {count} images.\nSaved to: {output_dir}")


def run_cli():
    parser = argparse.ArgumentParser(description="Command Line Image Resizer")
    parser.add_argument("--cli", action="store_true", help="Execute in CLI mode")
    parser.add_argument("-i", "--input", required=True, help="Path to image file or directory")
    parser.add_argument("-o", "--output", required=True, help="Output directory")
    parser.add_argument("-w", "--width", type=int, default=None, help="Target width")
    parser.add_argument("-height", "--height", type=int, default=None, help="Target height")
    parser.add_argument("-p", "--percent", type=float, default=None, help="Scale percentage (e.g. 50)")
    parser.add_argument("--format", choices=["JPEG", "PNG", "WEBP"], default=None, help="Target image format")
    parser.add_argument("-q", "--quality", type=int, default=85, help="Output quality (1-100)")
    parser.add_argument("--no-aspect", action="store_true", help="Do not preserve aspect ratio")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_dir = Path(args.output)

    if not input_path.exists():
        print(f"Error: Input path '{input_path}' does not exist.", file=sys.stderr)
        sys.exit(1)

    if input_path.is_file():
        files = [input_path]
    else:
        files = [f for f in input_path.rglob("*") if f.suffix.lower() in SUPPORTED_EXTENSIONS]

    if not files:
        print(f"No supported images found in '{input_path}'.", file=sys.stderr)
        sys.exit(1)

    mode = ResizeMode.PERCENTAGE if args.percent is not None else ResizeMode.DIMENSIONS
    opts = ImageResizeOptions(
        mode=mode,
        width=args.width,
        height=args.height,
        percent=args.percent,
        keep_aspect_ratio=not args.no_aspect,
        output_format=args.format,
        quality=args.quality,
    )

    print(f"Resizing {len(files)} files into '{output_dir}'...")
    res = process_batch(files, output_dir, opts, lambda c, t, p: print(f"[{c}/{t}] {p.name}"))
    print(f"Done! Processed {len(res)} files successfully.")


def main():
    if "--cli" in sys.argv or "-i" in sys.argv or "--input" in sys.argv:
        run_cli()
    else:
        app = ImageResizerApp()
        app.mainloop()


if __name__ == "__mainBase__" or __name__ == "__main__":
    main()
