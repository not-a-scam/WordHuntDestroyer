import os
import sys
from typing import Optional, Tuple
from PIL import Image
import numpy as np
import mss
import cv2
import glob

# Allow running this script directly (python detector/detector.py) by ensuring
# the project root (parent directory of this package) is on sys.path so
# `import model` succeeds.
_this_dir = os.path.dirname(__file__)
_project_root = os.path.abspath(os.path.join(_this_dir, '..'))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from model.board import Board


class Detector:

    # bbox5x5: Tuple[int, int, int, int] = (36, 360, 248, 248)
    # bbox format: (left, top, width, height)
    SS_LEFT = 51 + 2
    SS_TOP = 375 + 1
    SS_WIDTH = 219
    SS_HEIGHT = 219
    bbox: Tuple[int, int, int, int] = (SS_LEFT, SS_TOP, SS_WIDTH, SS_HEIGHT)

    # Grid layout constants (pixels)
    # `GRID_LEFT_OFFSET` and `GRID_TOP_OFFSET` are the pixel offsets from the
    # top-left of the captured image to the top-left of the first cell.
    # `GRID_GUTTER` is the pixel spacing between adjacent cells.
    GRID_LEFT_OFFSET: int = 7
    GRID_RIGHT_OFFSET: int = 6
    GRID_TOP_OFFSET: int = 6
    GRID_BOTTOM_OFFSET: int = 6
    GRID_GUTTER: int = 18

    def capture_screenshot(self, bbox: Optional[Tuple[int, int, int, int]] = None) -> Image.Image:
        """Capture a region of the screen using mss and return a PIL Image.

        If `bbox` is None, `self.bbox` will be used. `bbox` should be (left, top, width, height).
        """
        if bbox is None:
            bbox = self.bbox

        with mss.mss() as sct:
            monitor = {
                "left": int(bbox[0]),
                "top": int(bbox[1]),
                "width": int(bbox[2]),
                "height": int(bbox[3]),
            }
            sct_img = sct.grab(monitor)
            img = Image.frombytes("RGB", sct_img.size, sct_img.rgb)
            return img
        
    @staticmethod
    def crop_grid(img: Image.Image, rows: int, cols: int) -> list[Tuple[Tuple[int, int], Image.Image, Tuple[int, int]]]:
        """Crop a grid of `rows` x `cols` from `img` and return a list of
        ((row, col), crop, (center_x, center_y)) tuples where centers are
        pixel coordinates relative to the top-left of `img`.
        """
        w, h = img.size

        left_offset = Detector.GRID_LEFT_OFFSET
        right_offset = Detector.GRID_RIGHT_OFFSET
        top_offset = Detector.GRID_TOP_OFFSET
        bottom_offset = Detector.GRID_BOTTOM_OFFSET
        gutter = Detector.GRID_GUTTER

        # Compute cell size by distributing available pixels across cells.
        # Available width/height exclude the initial offsets and the gutters
        # between cells (there are `cols - 1` vertical gutters and
        # `rows - 1` horizontal gutters).
        cell_w = (w - left_offset - right_offset - gutter * (cols - 1)) / cols
        cell_h = (h - top_offset - bottom_offset - gutter * (rows - 1)) / rows

        crops: list[Tuple[Tuple[int, int], Image.Image, Tuple[int, int]]] = []
        for r in range(rows):
            for c in range(cols):
                left = int(round(left_offset + c * (cell_w + gutter)))
                upper = int(round(top_offset + r * (cell_h + gutter)))
                right = int(round(left + cell_w))
                lower = int(round(upper + cell_h))
                crop = img.crop((left, upper, right, lower))
                # center relative to image top-left
                center_x = int(round(left + (cell_w / 2.0)))
                center_y = int(round(upper + (cell_h / 2.0)))
                crops.append(((r, c), crop, (center_x, center_y)))

        return crops

    def board_from_screenshot(self, img: Image.Image, rows: int, cols: int) -> Board:
        crops = self.crop_grid(img, rows=rows, cols=cols)

        # Load templates from data/templates; template filenames are like
        # 'a.png', 'b.png' ... map them to uppercase letters.
        templates_dir = os.path.join(_project_root, 'data', 'templates')
        template_paths = sorted(glob.glob(os.path.join(templates_dir, '*.png')))

        templates: dict[str, np.ndarray] = {}
        for p in template_paths:
            try:
                tpl = Image.open(p).convert('L')
                templates[os.path.splitext(os.path.basename(p))[0].upper()] = np.array(tpl)
            except Exception:
                continue

        board = Board(rows, cols)

        # For each crop, find the best-matching template by lowest combined
        # score. The combined score mixes grayscale MAE, edge MAE and gradient
        # MAE so small structural differences (tails/legs) are emphasized.
        for (r, c), crop, center in crops:
            crop_gray = crop.convert('L')
            crop_arr = np.array(crop_gray).astype(np.float32)
            ch, cw = crop_arr.shape

            best_letter = ''
            best_score = float('inf')

            # helper to compute a combined score between crop and template
            def _combined_score(crop_f32: np.ndarray, tpl_f32: np.ndarray) -> float:
                # resize template to crop size
                try:
                    tpl_resized = cv2.resize(tpl_f32.astype(np.float32), (cw, ch), interpolation=cv2.INTER_AREA)
                except Exception:
                    return float('inf')

                # Grayscale MAE normalized
                mae = float(np.mean(np.abs(crop_f32 - tpl_resized)) / 255.0)

                # Edge MAE: use Canny edges on uint8 images
                crop_u8 = np.clip(crop_f32, 0, 255).astype(np.uint8)
                tpl_u8 = np.clip(tpl_resized, 0, 255).astype(np.uint8)
                try:
                    edges_crop = cv2.Canny(crop_u8, 50, 150)
                    edges_tpl = cv2.Canny(tpl_u8, 50, 150)
                except Exception:
                    edges_crop = np.zeros_like(crop_u8)
                    edges_tpl = np.zeros_like(tpl_u8)

                edge_diff = float(np.mean(np.abs(edges_crop.astype(np.float32) - edges_tpl.astype(np.float32))) / 255.0)

                # Gradient magnitude MAE
                grad_crop_x = cv2.Sobel(crop_u8, cv2.CV_32F, 1, 0, ksize=3)
                grad_crop_y = cv2.Sobel(crop_u8, cv2.CV_32F, 0, 1, ksize=3)
                grad_tpl_x = cv2.Sobel(tpl_u8, cv2.CV_32F, 1, 0, ksize=3)
                grad_tpl_y = cv2.Sobel(tpl_u8, cv2.CV_32F, 0, 1, ksize=3)
                grad_crop = np.sqrt(grad_crop_x ** 2 + grad_crop_y ** 2)
                grad_tpl = np.sqrt(grad_tpl_x ** 2 + grad_tpl_y ** 2)
                # normalize gradient mags to [0,1] by dividing by 255*sqrt(2)
                grad_norm = float(np.mean(np.abs(grad_crop - grad_tpl)) / (255.0 * 1.4142))

                # Weighted sum: emphasize edges (structural differences)
                score = 0.50 * mae + 0.40 * edge_diff + 0.10 * grad_norm
                return score

            # compute scores for all templates
            scores: list[tuple[str, float]] = []
            for letter, tpl_arr in templates.items():
                s = _combined_score(crop_arr, tpl_arr)
                scores.append((letter, s))

            if not scores:
                continue

            # pick the best and second-best to allow tie-breaking
            scores.sort(key=lambda x: x[1])
            best_letter, best_score = scores[0]

            # If the top two are very close, use a stricter binary-XOR tie-breaker
            if len(scores) > 1 and (scores[1][1] - best_score) < 0.04:
                # binarize both and pick the one with smaller XOR to the crop
                crop_u8 = np.clip(crop_arr, 0, 255).astype(np.uint8)
                _, crop_bin = cv2.threshold(crop_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                xor_scores: dict[str, float] = {}
                for letter, _ in scores[:3]:
                    tpl_resized = cv2.resize(templates[letter].astype(np.float32), (cw, ch), interpolation=cv2.INTER_AREA)
                    tpl_u8 = np.clip(tpl_resized, 0, 255).astype(np.uint8)
                    _, tpl_bin = cv2.threshold(tpl_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
                    xor = np.mean(np.abs((crop_bin > 0).astype(np.uint8) ^ (tpl_bin > 0).astype(np.uint8)))
                    xor_scores[letter] = xor
                # choose letter with minimal xor
                best_letter = min(xor_scores.items(), key=lambda x: x[1])[0]

            # Fallback: if nothing matched, leave empty string; otherwise set
            # the best letter (use only first character to be safe).
            if best_letter:
                # convert image-local center to screen coordinates using bbox
                screen_left = int(self.bbox[0])
                screen_top = int(self.bbox[1])
                screen_x = screen_left + int(center[0])
                screen_y = screen_top + int(center[1])
                board.set_cell(r, c, best_letter[0], coord=(screen_x, screen_y))

        return board
        

if __name__ == "__main__":
    detector = Detector()
    screenshot = detector.capture_screenshot()
    screenshot.save("test.png")

    _rows = 4
    _cols = 4

    board = detector.board_from_screenshot(screenshot, rows=_rows, cols=_cols)
    for r in range(_rows):
        print(" ".join(board.get_cell(r, c).get_character() or '.' for c in range(_cols)))
    answers = board.find_words()

    # print(f"Found {len(answers.keys())} words")
    # for w in sorted(answers.keys()):
    #     print(f"{w}: {answers[w]}")
