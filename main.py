from model.board import Board
from detector.image_board import detect_board_from_screenshot


if __name__ == "__main__":
    _rows = 4
    _cols = 4

    bbox = (0, 45, 322, 673)
    board = detect_board_from_screenshot(bbox=bbox, rows=_rows, cols=_cols)
    for r in range(_rows):
        print(" ".join(board.get_cell(r, c).get_character() or '.' for c in range(_cols)))
    answers = board.find_words()

    print(f"Found {len(answers.keys())} words")
    for w in sorted(answers.keys()):
        print(f"{w}: {answers[w]}")