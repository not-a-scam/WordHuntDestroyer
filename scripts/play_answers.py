#!/usr/bin/env python3
"""Play found words as mouse movements from a screenshot + letter map.

This script computes each cell's pixel center from a board image using the
same grid math as `generate_templates.py`, populates a `Board` with the
provided letters and coords, runs `board.find_words()`, and then uses
`model.mouse.play_answers()` to either dry-run (print coords) or actually
move the mouse (requires `pyautogui` and `--live`).

Example:
  python scripts/play_answers.py --input data/screenshots/board_0.png --rows 4 --cols 4 --letters TAGFRSYTFBGOEERC

Options:
  --words WORD1,WORD2    Comma-separated list of words to play (defaults to all found)
  --live                 Perform real mouse movements (default: dry-run)
  --move-duration N      Time per intermediate move (seconds)
  --pause N              Pause after each word (seconds)
"""
import argparse
import sys
from PIL import Image
import os

# Allow running this script directly (python detector/detector.py) by ensuring
# the project root (parent directory of this package) is on sys.path so
# `import model` succeeds.
_this_dir = os.path.dirname(__file__)
_project_root = os.path.abspath(os.path.join(_this_dir, '..'))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from model.board import Board
from solver.solver import play_answers

# Grid geometry (mirrors generate_templates.py)
GRID_LEFT_OFFSET: int = 7
GRID_TOP_OFFSET: int = 6
GRID_GUTTER: int = 18
GRID_RIGHT_OFFSET: int = 6
GRID_BOTTOM_OFFSET: int = 6


def compute_cell_centers(img: Image.Image, rows: int, cols: int):
    w, h = img.size

    left_offset = GRID_LEFT_OFFSET
    right_offset = GRID_RIGHT_OFFSET
    top_offset = GRID_TOP_OFFSET
    bottom_offset = GRID_BOTTOM_OFFSET
    gutter = GRID_GUTTER

    cell_w = (w - left_offset - right_offset - gutter * (cols - 1)) / cols
    cell_h = (h - top_offset - bottom_offset - gutter * (rows - 1)) / rows

    centers = {}
    for r in range(rows):
        for c in range(cols):
            left = int(round(left_offset + c * (cell_w + gutter)))
            upper = int(round(top_offset + r * (cell_h + gutter)))
            right = int(round(left + cell_w))
            lower = int(round(upper + cell_h))
            cx = (left + right) // 2
            cy = (upper + lower) // 2
            centers[(r, c)] = (cx, cy)
    return centers


def parse_words_arg(s: str):
    if not s:
        return None
    parts = [p.strip().upper() for p in s.replace(";", ",").split(",") if p.strip()]
    return parts if parts else None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Play board answers as mouse movements")
    parser.add_argument("--input", "-i", required=True, help="Board screenshot image")
    parser.add_argument("--rows", "-r", type=int, default=4, help="Grid rows")
    parser.add_argument("--cols", "-c", type=int, default=4, help="Grid cols")
    parser.add_argument("--letters", "-l", required=True, help="Letters string (row-major) e.g. TAGF...")
    parser.add_argument("--words", help="Comma-separated words to play (default: all found)")
    parser.add_argument("--live", action="store_true", help="Perform real mouse movements (requires pyautogui). Default: dry-run")
    parser.add_argument("--move-duration", type=float, default=0.05, help="Duration per move call (seconds)")
    parser.add_argument("--pause", type=float, default=0.2, help="Pause after each word (seconds)")

    args = parser.parse_args(argv)

    try:
        img = Image.open(args.input)
    except Exception as e:
        print(f"Failed to open image '{args.input}': {e}")
        sys.exit(1)

    rows = args.rows
    cols = args.cols
    expected = rows * cols
    letters = args.letters.strip()
    if len(letters) != expected:
        print(f"--letters length ({len(letters)}) does not match rows*cols ({expected})")
        sys.exit(1)

    centers = compute_cell_centers(img, rows, cols)

    board = Board(rows, cols)
    # populate board cells with letters and coords
    idx = 0
    for r in range(rows):
        for c in range(cols):
            ch = letters[idx].upper()
            coord = centers[(r, c)]
            board.set_cell(r, c, ch, coord=coord)
            idx += 1

    found = board.find_words()
    print(f"Found {len(found)} words on board")

    words_arg = parse_words_arg(args.words)
    if words_arg:
        # filter to found words, report missing
        present = [w for w in words_arg if w in found]
        missing = [w for w in words_arg if w not in found]
        if missing:
            print(f"Warning: the following requested words were not found and will be skipped: {', '.join(missing)}")
        to_play = present
    else:
        # default to all found words, sorted by length desc then alphabetically
        to_play = sorted(found.keys(), key=lambda s: (-len(s), s))

    if not to_play:
        print("No words to play.")
        return

    print(f"Playing {len(to_play)} words{' (LIVE)' if args.live else ' (DRY RUN)'}")

    play_answers(
        board,
        found,
        words=to_play,
        move_duration=args.move_duration,
        pause_between_words=args.pause,
        dry_run=(not args.live),
    )


if __name__ == "__main__":
    main()
