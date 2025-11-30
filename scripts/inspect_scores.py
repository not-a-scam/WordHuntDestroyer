#!/usr/bin/env python3
"""Inspect per-cell top-N template scores for a screenshot.

Usage: python scripts/inspect_scores.py [image_path] [rows] [cols]
Defaults: image_path=data/screenshots/board_0.png, rows=4, cols=4
"""
import sys
import os
from PIL import Image
import numpy as np
import glob
import cv2

_this_dir = os.path.dirname(__file__)
_project_root = os.path.abspath(os.path.join(_this_dir, '..'))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from detector.detector import Detector


def load_templates(templates_dir: str) -> dict:
    paths = sorted(glob.glob(os.path.join(templates_dir, '*.png')))
    templates = {}
    for p in paths:
        try:
            tpl = Image.open(p).convert('L')
            templates[os.path.splitext(os.path.basename(p))[0].upper()] = np.array(tpl)
        except Exception:
            continue
    return templates


def combined_score(crop_arr: np.ndarray, tpl_arr: np.ndarray, cw: int, ch: int) -> float:
    try:
        tpl_resized = cv2.resize(tpl_arr.astype(np.float32), (cw, ch), interpolation=cv2.INTER_AREA)
    except Exception:
        return float('inf')

    mae = float(np.mean(np.abs(crop_arr - tpl_resized)) / 255.0)

    crop_u8 = np.clip(crop_arr, 0, 255).astype(np.uint8)
    tpl_u8 = np.clip(tpl_resized, 0, 255).astype(np.uint8)
    try:
        edges_crop = cv2.Canny(crop_u8, 50, 150)
        edges_tpl = cv2.Canny(tpl_u8, 50, 150)
    except Exception:
        edges_crop = np.zeros_like(crop_u8)
        edges_tpl = np.zeros_like(tpl_u8)

    edge_diff = float(np.mean(np.abs(edges_crop.astype(np.float32) - edges_tpl.astype(np.float32))) / 255.0)

    grad_crop_x = cv2.Sobel(crop_u8, cv2.CV_32F, 1, 0, ksize=3)
    grad_crop_y = cv2.Sobel(crop_u8, cv2.CV_32F, 0, 1, ksize=3)
    grad_tpl_x = cv2.Sobel(tpl_u8, cv2.CV_32F, 1, 0, ksize=3)
    grad_tpl_y = cv2.Sobel(tpl_u8, cv2.CV_32F, 0, 1, ksize=3)
    grad_crop = np.sqrt(grad_crop_x ** 2 + grad_crop_y ** 2)
    grad_tpl = np.sqrt(grad_tpl_x ** 2 + grad_tpl_y ** 2)
    grad_norm = float(np.mean(np.abs(grad_crop - grad_tpl)) / (255.0 * 1.4142))

    score = 0.50 * mae + 0.40 * edge_diff + 0.10 * grad_norm
    return score


def bin_xor(crop_arr: np.ndarray, tpl_arr: np.ndarray, cw: int, ch: int) -> float:
    crop_u8 = np.clip(crop_arr, 0, 255).astype(np.uint8)
    _, crop_bin = cv2.threshold(crop_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    tpl_resized = cv2.resize(tpl_arr.astype(np.float32), (cw, ch), interpolation=cv2.INTER_AREA)
    tpl_u8 = np.clip(tpl_resized, 0, 255).astype(np.uint8)
    _, tpl_bin = cv2.threshold(tpl_u8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    xor = np.mean(np.abs((crop_bin > 0).astype(np.uint8) ^ (tpl_bin > 0).astype(np.uint8)))
    return float(xor)


def main():
    img_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(_project_root, 'data', 'screenshots', 'board_0.png')
    rows = int(sys.argv[2]) if len(sys.argv) > 2 else 4
    cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4

    img = Image.open(img_path).convert('RGB')

    templates_dir = os.path.join(_project_root, 'data', 'templates')
    templates = load_templates(templates_dir)
    if not templates:
        print('No templates found in', templates_dir)
        return

    crops = Detector.crop_grid(img, rows=rows, cols=cols)

    for (r, c), crop in crops:
        crop_gray = crop.convert('L')
        crop_arr = np.array(crop_gray).astype(np.float32)
        ch, cw = crop_arr.shape

        scores = []
        for letter, tpl_arr in templates.items():
            s = combined_score(crop_arr, tpl_arr, cw, ch)
            scores.append((letter, s))

        scores.sort(key=lambda x: x[1])
        top3 = scores[:3]

        print(f'Cell ({r},{c}):')
        for idx, (letter, s) in enumerate(top3, start=1):
            print(f'  {idx}. {letter} -> score={s:.4f}')

        # if top two are close, print binary xor tie-break values for top 3
        if len(scores) > 1 and (scores[1][1] - scores[0][1]) < 0.04:
            print('  Close top-two; binary XOR tie-break:')
            for letter, _ in top3:
                xor = bin_xor(crop_arr, templates[letter], cw, ch)
                print(f'    {letter} xor={xor:.4f}')

    print('Done')


if __name__ == '__main__':
    main()
