# Word Hunt Destroyer

Automates solving and tracing words for iMessage/GamePigeon-style Word Hunt boards on macOS.

This project:
- Captures a fixed board region from your screen
- Detects each board letter using image templates
- Solves valid words with a trie-backed dictionary
- Drags the mouse across letter paths to play words automatically

## Requirements

- macOS
- iPhone Mirroring (or any setup that displays the board in a stable position on screen)
- Python 3.10+

## Install

1. Clone the repo and enter it.
2. Create and activate a virtual environment.
3. Install dependencies.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Quick Start

Run the main solver:

```bash
python main.py
```

The script will:
1. Capture the board area using the configured bounding box.
2. Print the detected 4x4 letters.
3. Find all words (3+ letters).
4. Start mouse automation to play words.

Press `Esc` while automation is running to abort immediately.

## Important Calibration

The default capture box is hardcoded for one screen/layout profile.

If detection is wrong or the mouse drags in the wrong place, update these constants in `detector/detector.py`:

- `SS_LEFT`
- `SS_TOP`
- `SS_WIDTH`
- `SS_HEIGHT`

These values define the screenshot region in pixels: `(left, top, width, height)`.

Grid slicing also depends on these constants in the same file:

- `GRID_LEFT_OFFSET`
- `GRID_RIGHT_OFFSET`
- `GRID_TOP_OFFSET`
- `GRID_BOTTOM_OFFSET`
- `GRID_GUTTER`

If tiles are mis-cropped, tune those values as well.

## Template Workflow

Letter detection uses template images in `data/templates`.

Generate templates from screenshots:

```bash
python scripts/generate_templates.py --input data/screenshots/board_0.png --rows 4 --cols 4 --letters TAGFRSYTFBGOEERC
```

You can also run interactive labeling mode (omit `--letters`):

```bash
python scripts/generate_templates.py --input data/screenshots/board_0.png --rows 4 --cols 4
```

Inspect template match quality per cell:

```bash
python scripts/inspect_scores.py data/screenshots/board_0.png 4 4
```

## Optional Script: Replay from Known Board

If you already know the letters and want to replay without live OCR capture:

```bash
python scripts/play_answers.py \
	--input data/screenshots/board_0.png \
	--rows 4 --cols 4 \
	--letters TAGFRSYTFBGOEERC
```

By default, `scripts/play_answers.py` uses dry-run mode (prints actions).

Enable live mouse movement with:

```bash
python scripts/play_answers.py --input data/screenshots/board_0.png --rows 4 --cols 4 --letters TAGFRSYTFBGOEERC --live
```

## Data Files

- Dictionary source: `data/dict/words_dictionary.json`
- Letter templates: `data/templates/*.png`
- Example screenshots: `data/screenshots/`

## Troubleshooting

- No/poor letter matches:
	- Regenerate templates from your own screenshots.
	- Re-check grid offsets and gutter constants.
- Mouse drags wrong cells:
	- Recalibrate screenshot bounding box (`SS_*` constants).
	- Ensure the mirrored phone window stays in the same position/scale.
- Script cannot control mouse:
	- Grant Accessibility permissions to your terminal/Python app in macOS System Settings.

## Disclaimer

For educational and personal-use experimentation. Use responsibly and in accordance with game/app terms.
