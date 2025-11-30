#!/usr/bin/env python3
"""
generate_templates.py

Crop a board image into a grid of tiles and save each tile as a letter template.

Usage examples:
  # Interactive labeling (shows each tile and asks for letter)
  python scripts/generate_templates.py --input data/screenshots/board_0.png --rows 4 --cols 4

  # Non-interactive mapping: provide letters string (length rows*cols)
  python scripts/generate_templates.py --input data/screenshots/board_0.png --rows 4 --cols 4 --letters TAGFRSYTFBGOEERC;
  python scripts/generate_templates.py --input data/screenshots/board_1.png --rows 4 --cols 4 --letters CFPBDEOAYNENSSOT;
  python scripts/generate_templates.py --input data/screenshots/board_2.png --rows 4 --cols 4 --letters AEHKHPBIMNIVASPR;
  python scripts/generate_templates.py --input data/screenshots/board_3.png --rows 4 --cols 4 --letters NTSMOATXNEHOHIIA;
  python scripts/generate_templates.py --input data/screenshots/board_4.png --rows 4 --cols 4 --letters FTTSIOBFLHEOHGNE;
  python scripts/generate_templates.py --input data/screenshots/board_5.png --rows 4 --cols 4 --letters LTNGMFWFRUIYILEU;
  python scripts/generate_templates.py --input data/screenshots/board_6.png --rows 4 --cols 4 --letters KIMELTWNABILAHQN;

Requirements: Pillow (PIL). The script uses `Image.show()` for interactive labeling.
"""
import argparse
import os
import sys
from PIL import Image

GRID_LEFT_OFFSET: int = 7
GRID_TOP_OFFSET: int = 6
GRID_GUTTER: int = 18


def crop_grid(img: Image.Image, rows: int, cols: int):
        """Crop a grid of `rows` x `cols` from `img` and return a list of
        ((row, col), crop) tuples.
        """
        w, h = img.size

        left_offset = GRID_LEFT_OFFSET
        right_offset = 6
        top_offset = GRID_TOP_OFFSET
        bottom_offset = 6
        gutter = GRID_GUTTER

        # Compute cell size by distributing available pixels across cells.
        # Available width/height exclude the initial offsets and the gutters
        # between cells (there are `cols - 1` vertical gutters and
        # `rows - 1` horizontal gutters).
        cell_w = (w - left_offset - right_offset - gutter * (cols - 1)) / cols
        cell_h = (h - top_offset - bottom_offset - gutter * (rows - 1)) / rows

        crops = []
        for r in range(rows):
            for c in range(cols):
                left = int(round(left_offset + c * (cell_w + gutter)))
                upper = int(round(top_offset + r * (cell_h + gutter)))
                right = int(round(left + cell_w))
                lower = int(round(upper + cell_h))
                crops.append(((r, c), img.crop((left, upper, right, lower))))

        return crops


def unique_path(outdir, letter, ext="png", overwrite=False):
    base = f"{letter}.{ext}"
    path = os.path.join(outdir, base)
    if overwrite:
        return path
    if not os.path.exists(path):
        return path
    # find a non-colliding suffix
    i = 1
    while True:
        candidate = os.path.join(outdir, f"{letter}_{i}.{ext}")
        if not os.path.exists(candidate):
            return candidate
        i += 1


def save_tile(tile_img, outdir, letter, overwrite=False):
    letter = letter.lower()
    if not letter.isalpha() or len(letter) != 1:
        raise ValueError("Letter must be a single alphabetic character")
    path = unique_path(outdir, letter, overwrite=overwrite)
    tile_img.save(path)
    return path


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate letter templates from a board image")
    parser.add_argument("--input", "-i", default="board.png", help="Path to board image")
    parser.add_argument("--rows", "-r", type=int, default=4, help="Number of rows in grid (default: 4)")
    parser.add_argument("--cols", "-c", type=int, default=4, help="Number of columns in grid (default: 4)")
    parser.add_argument("--outdir", "-o", default="data/templates", help="Output directory for templates")
    parser.add_argument("--letters", help="Optional: string of letters length rows*cols to auto-map and save (row-major order)")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing files if present")
    args = parser.parse_args(argv)

    if not os.path.exists(args.input):
        print(f"Input file not found: {args.input}")
        sys.exit(1)

    os.makedirs(args.outdir, exist_ok=True)

    img = Image.open(args.input).convert("RGBA")
    crops = crop_grid(img, args.rows, args.cols)
    n = len(crops)

    if args.letters:
        letters = args.letters.strip()
        if len(letters) != n:
            print(f"--letters length ({len(letters)}) does not match rows*cols ({n})")
            sys.exit(1)
        saved = []
        for idx, ((r, c), tile) in enumerate(crops):
            letter = letters[idx]
            try:
                path = save_tile(tile, args.outdir, letter, overwrite=args.overwrite)
                saved.append(path)
                print(f"Saved {letter} -> {path}")
            except Exception as e:
                print(f"Skipping index {idx} (letter={letter}): {e}")
        print(f"Done. {len(saved)} tiles saved to {args.outdir}")
        return

    print("Interactive labeling mode. For each tile a preview window will open; enter the corresponding letter when prompted.")
    print("Controls: enter single letter to save, blank to skip, 'q' to quit.")

    saved = 0
    for idx, ((r, c), tile) in enumerate(crops):
        print(f"Tile {idx+1}/{n} at row {r}, col {c}")
        # show a resized preview to avoid huge windows
        preview = tile.copy()
        maxdim = 400
        preview.thumbnail((maxdim, maxdim))
        preview.show()
        while True:
            s = input("Enter letter (or blank to skip, 'qq' to quit): ").strip().lower()
            if s == "":
                print("Skipped.")
                break
            if s == "qq":
                print("Quitting interactive labeling.")
                print(f"Saved {saved} tiles to {args.outdir}")
                return
            if len(s) != 1 or not s.isalpha():
                print("Please enter a single letter (a-z), or blank to skip, or 'q' to quit.")
                continue
            try:
                path = save_tile(tile, args.outdir, s, overwrite=args.overwrite)
                print(f"Saved {s} -> {path}")
                saved += 1
            except Exception as e:
                print(f"Failed to save: {e}")
            break

    print(f"Done. Saved {saved} tiles to {args.outdir}")


if __name__ == "__main__":
    main()
