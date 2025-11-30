#!/usr/bin/env python3
"""CLI helper: detect board in a screenshot and save debug cell crops.

Usage:
  python detect_board.py --image data/screenshots/test_board_0.png --rows 4 --cols 4 --out debug/

This script saves each cell as `debug/cell_r_c.png` and a warped board image `debug/board_warp.png`.
"""
import os
import argparse
import cv2
import numpy as np
from detector import image_board as ib


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--image", required=True, help="Path to screenshot image")
    p.add_argument("--rows", type=int, default=4)
    p.add_argument("--cols", type=int, default=4)
    p.add_argument("--out", default="debug")
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)

    img = cv2.imread(args.image)
    if img is None:
        raise SystemExit(f"Cannot open image: {args.image}")

    # try to find board contour via color mask
    board_contour = ib._find_board_contour(img)
    if board_contour is None:
        # fallback to previous method
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edged = cv2.Canny(blurred, 50, 150)
        contours, _ = cv2.findContours(edged.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)
        for cnt in contours:
            peri = cv2.arcLength(cnt, True)
            approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
            if len(approx) == 4:
                board_contour = approx.reshape(4, 2)
                break

    if board_contour is None:
        # fallback: centered crop
        h, w = img.shape[:2]
        side = int(min(h, w) * 0.7)
        cx, cy = w // 2, h // 2
        x1 = max(0, cx - side // 2)
        y1 = max(0, cy - side // 2)
        warped = img[y1:y1+side, x1:x1+side]
    else:
        warped = ib._four_point_transform(img.copy(), board_contour)

    # save warped board for debugging
    warp_path = os.path.join(args.out, "board_warp.png")
    cv2.imwrite(warp_path, warped)
    print(f"Saved warped board to {warp_path}")

    warped_rgb = cv2.cvtColor(warped, cv2.COLOR_BGR2RGB)
    H, W = warped_rgb.shape[:2]
    cell_h = H / args.rows
    cell_w = W / args.cols

    # crop each cell and save as PNG
    for r in range(args.rows):
        for c in range(args.cols):
            x1 = int(c * cell_w)
            y1 = int(r * cell_h)
            x2 = int((c + 1) * cell_w)
            y2 = int((r + 1) * cell_h)
            cell_img = warped_rgb[y1:y2, x1:x2]
            # convert RGB back to BGR for imwrite
            cell_bgr = cv2.cvtColor(cell_img, cv2.COLOR_RGB2BGR)
            out_path = os.path.join(args.out, f"cell_{r}_{c}.png")
            cv2.imwrite(out_path, cell_bgr)
            print(f"Saved cell ({r},{c}) -> {out_path}")

    print("Done. Inspect the images in the debug folder and run OCR/tests as needed.")


if __name__ == "__main__":
    main()
