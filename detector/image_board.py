import cv2
import numpy as np
from PIL import Image
import pytesseract

from model.board import Board


def _order_points(pts):
    # Order points: top-left, top-right, bottom-right, bottom-left
    rect = np.zeros((4, 2), dtype="float32")
    s = pts.sum(axis=1)
    rect[0] = pts[np.argmin(s)]
    rect[2] = pts[np.argmax(s)]
    diff = np.diff(pts, axis=1)
    rect[1] = pts[np.argmin(diff)]
    rect[3] = pts[np.argmax(diff)]
    return rect


def _four_point_transform(image, pts):
    rect = _order_points(pts)
    (tl, tr, br, bl) = rect

    widthA = np.linalg.norm(br - bl)
    widthB = np.linalg.norm(tr - tl)
    maxWidth = max(int(widthA), int(widthB))

    heightA = np.linalg.norm(tr - br)
    heightB = np.linalg.norm(tl - bl)
    maxHeight = max(int(heightA), int(heightB))

    dst = np.array([
        [0, 0],
        [maxWidth - 1, 0],
        [maxWidth - 1, maxHeight - 1],
        [0, maxHeight - 1]], dtype="float32")

    M = cv2.getPerspectiveTransform(rect, dst)
    warped = cv2.warpPerspective(image, M, (maxWidth, maxHeight))
    return warped


def detect_board_from_image(path: str, rows: int = 4, cols: int = 4) -> Board:
    """Detect a letter grid in `path` and return a `Board` populated with characters.

    Requires `opencv-python`, `pytesseract`, and `Pillow`.
    """
    img = cv2.imread(path)
    if img is None:
        raise FileNotFoundError(f"Image not found: {path}")

    orig = img.copy()
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 50, 150)

    # find contours and sort by area descending
    contours, _ = cv2.findContours(edged.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    contours = sorted(contours, key=cv2.contourArea, reverse=True)

    board_contour = None
    for cnt in contours:
        peri = cv2.arcLength(cnt, True)
        approx = cv2.approxPolyDP(cnt, 0.02 * peri, True)
        if len(approx) == 4:
            board_contour = approx.reshape(4, 2)
            break

    if board_contour is None:
        # fallback: crop a centered square region
        h, w = img.shape[:2]
        side = int(min(h, w) * 0.7)
        cx, cy = w // 2, h // 2
        x1 = max(0, cx - side // 2)
        y1 = max(0, cy - side // 2)
        warped = orig[y1:y1+side, x1:x1+side]
    else:
        warped = _four_point_transform(orig, board_contour)

    # convert to RGB PIL image for pytesseract
    warped_rgb = cv2.cvtColor(warped, cv2.COLOR_BGR2RGB)
    H, W = warped_rgb.shape[:2]

    cell_h = H / rows
    cell_w = W / cols

    board = Board(rows, cols)

    for r in range(rows):
        for c in range(cols):
            x1 = int(c * cell_w)
            y1 = int(r * cell_h)
            x2 = int((c + 1) * cell_w)
            y2 = int((r + 1) * cell_h)

            cell_img = warped_rgb[y1:y2, x1:x2]

            # preprocess for OCR: grayscale, threshold, enlarge
            cell_gray = cv2.cvtColor(cell_img, cv2.COLOR_RGB2GRAY)
            _, cell_th = cv2.threshold(cell_gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            # pad and resize to improve OCR
            pad = 8
            h0, w0 = cell_th.shape
            padded = 255 * np.ones((h0 + pad * 2, w0 + pad * 2), dtype=np.uint8)
            padded[pad:pad + h0, pad:pad + w0] = cell_th
            resized = cv2.resize(padded, (0, 0), fx=2.0, fy=2.0, interpolation=cv2.INTER_LINEAR)

            pil = Image.fromarray(resized)
            config = "--psm 10 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            text = pytesseract.image_to_string(pil, config=config)
            # sanitize
            text = text.strip().upper()
            if len(text) == 0:
                # try a looser whitelist with lowercase
                config2 = "--psm 10 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
                text = pytesseract.image_to_string(pil, config=config2).strip().upper()

            char = text[0] if len(text) > 0 and text[0].isalpha() else ''
            if char == '':
                # as a last resort, leave blank (could attempt template matching)
                char = ''

            board.set_cell(r, c, char)

    return board
