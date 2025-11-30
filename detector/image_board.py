import cv2
import numpy as np
from PIL import Image
import pytesseract

from model.board import Board
 
try:
    import mss
    _HAS_MSS = True
except Exception:
    _HAS_MSS = False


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


def _find_board_contour(img: np.ndarray) -> np.ndarray | None:
    """Try to find the board contour by masking the board's green border in HSV color.

    Returns a 4x2 ndarray of ordered points or None.
    """
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    # Tuned green range to match the UI border color; may need adjustments per theme
    lower = np.array([35, 40, 40])
    upper = np.array([95, 255, 255])
    mask = cv2.inRange(hsv, lower, upper)
    # close small holes
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9))
    closed = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
    # find contours
    cnts, _ = cv2.findContours(closed.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cnts:
        return None
    # pick the largest contour by area
    c = max(cnts, key=cv2.contourArea)
    area = cv2.contourArea(c)
    h, w = img.shape[:2]
    if area < (w * h) * 0.01:
        # too small to be the board
        return None
    peri = cv2.arcLength(c, True)
    approx = cv2.approxPolyDP(c, 0.02 * peri, True)
    if len(approx) == 4:
        return approx.reshape(4, 2)
    # otherwise try minAreaRect to get a rectangle
    rect = cv2.minAreaRect(c)
    box = cv2.boxPoints(rect)
    return box.astype("float32")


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
    # try color-based board detection first (green border)
    board_contour = _find_board_contour(orig)
    if board_contour is None:
        # fallback to edge-based detection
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

            # improved OCR: use helper with confidence
            char, conf = _ocr_cell_with_confidence(cell_img)
            if (not char) or conf < 50:
                # try larger upscale as a fallback
                char2, conf2 = _ocr_cell_with_confidence(cell_img, upscale=3.0)
                if conf2 > conf:
                    char, conf = char2, conf2

            board.set_cell(r, c, char)

    return board


def detect_board_from_array(img: np.ndarray, rows: int = 4, cols: int = 4) -> Board:
    """Detect board from an already-loaded BGR OpenCV image (ndarray)."""
    img_copy = img.copy()
    orig = img_copy.copy()
    gray = cv2.cvtColor(img_copy, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edged = cv2.Canny(blurred, 50, 150)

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
        h, w = img_copy.shape[:2]
        side = int(min(h, w) * 0.7)
        cx, cy = w // 2, h // 2
        x1 = max(0, cx - side // 2)
        y1 = max(0, cy - side // 2)
        warped = orig[y1:y1+side, x1:x1+side]
    else:
        warped = _four_point_transform(orig, board_contour)

    # reuse detect logic by writing a temporary wrapper: convert warped to RGB and follow same OCR steps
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

            # improved OCR: use helper with confidence
            char, conf = _ocr_cell_with_confidence(cell_img)
            if (not char) or conf < 50:
                char2, conf2 = _ocr_cell_with_confidence(cell_img, upscale=3.0)
                if conf2 > conf:
                    char, conf = char2, conf2

            board.set_cell(r, c, char)

    return board


def detect_board_from_screenshot(bbox: tuple | None = None, rows: int = 4, cols: int = 4) -> Board:
    """Capture the desktop (or `bbox`) and detect the board.

    `bbox` is (left, top, width, height) for `mss`, or (left, top, right, bottom) for ImageGrab fallback.
    """
    # Try mss first (faster and doesn't require macOS screenshots permission dialog)
    if _HAS_MSS:
        with mss.mss() as sct:
            monitor = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
            if bbox is not None:
                # bbox expected as left, top, width, height for mss
                mon = {"left": int(bbox[0]), "top": int(bbox[1]), "width": int(bbox[2]), "height": int(bbox[3])}
                sct_img = sct.grab(mon)
            else:
                sct_img = sct.grab(monitor)
            img = np.array(sct_img)
            # mss returns BGRA
            if img.shape[2] == 4:
                img = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
            else:
                img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
    else:
        # fallback to PIL.ImageGrab (may require macOS permissions)
        try:
            from PIL import ImageGrab
        except Exception as e:
            raise RuntimeError("Neither mss nor PIL.ImageGrab available for screen capture") from e
        if bbox is not None:
            # PIL uses (left, top, right, bottom)
            left, top, w, h = bbox
            right = left + w
            bottom = top + h
            pil_img = ImageGrab.grab(bbox=(left, top, right, bottom))
        else:
            pil_img = ImageGrab.grab()
        img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

    return detect_board_from_array(img, rows=rows, cols=cols)


def _ocr_cell_with_confidence(cell_img: np.ndarray, upscale: float = 2.0) -> tuple[str, float]:
    """OCR a single cell image and return (character, confidence).

    Steps:
    - convert to gray
    - CLAHE (contrast limited adaptive histogram equalization)
    - adaptive thresholding
    - morphological opening to remove small texture noise
    - find largest contour (likely the letter) and crop to its bounding box
    - pad, upscale and OCR with tesseract (PSM 10)
    - parse confidence from image_to_data
    """
    try:
        gray = cv2.cvtColor(cell_img, cv2.COLOR_RGB2GRAY)
    except Exception:
        gray = cv2.cvtColor(cell_img, cv2.COLOR_BGR2GRAY)

    # contrast enhancement
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    cl = clahe.apply(gray)

    # adaptive threshold to cope with uneven lighting/wood grain
    th = cv2.adaptiveThreshold(cl, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                               cv2.THRESH_BINARY_INV, 15, 7)

    # morphological opening to remove small noise
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    opened = cv2.morphologyEx(th, cv2.MORPH_OPEN, kernel)

    # find contours to crop tightly around the letter
    cnts, _ = cv2.findContours(opened.copy(), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if cnts:
        # pick largest contour by area
        c = max(cnts, key=cv2.contourArea)
        x, y, w, h = cv2.boundingRect(c)
        # require the contour to be reasonably large relative to cell
        H, W = opened.shape
        if w > 0 and h > 0 and (w >= W * 0.15 and h >= H * 0.15):
            crop = cl[max(0, y-2):min(H, y+h+2), max(0, x-2):min(W, x+w+2)]
        else:
            crop = cl
    else:
        crop = cl

    # invert for OCR if we used THRESH_BINARY_INV earlier
    crop_inv = cv2.bitwise_not(crop)

    # pad and upscale
    pad = 12
    h0, w0 = crop_inv.shape
    padded = 255 * np.ones((h0 + pad * 2, w0 + pad * 2), dtype=np.uint8)
    padded[pad:pad + h0, pad:pad + w0] = crop_inv
    if upscale != 1.0:
        resized = cv2.resize(padded, (0, 0), fx=upscale, fy=upscale, interpolation=cv2.INTER_LINEAR)
    else:
        resized = padded

    pil = Image.fromarray(resized)
    # single character OCR
    config = "--oem 3 --psm 10 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    data = pytesseract.image_to_data(pil, config=config, output_type=pytesseract.Output.DICT)
    text = ""
    conf = 0.0
    if len(data.get('text', [])) > 0:
        # find the best non-empty text element
        best_idx = -1
        for i, t in enumerate(data['text']):
            if t.strip():
                best_idx = i
                break
        if best_idx >= 0:
            text = data['text'][best_idx].strip().upper()
            try:
                conf = float(data['conf'][best_idx])
            except Exception:
                conf = 0.0

    # return first alpha char and confidence
    char = text[0] if text and text[0].isalpha() else ''
    return char, conf
