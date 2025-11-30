from model.board import Board
from detector.detector import Detector


if __name__ == "__main__":
    
    detector = Detector()
    screenshot = detector.capture_screenshot()
    
    _rows = 4
    _cols = 4

    board = detector.board_from_screenshot(screenshot, _rows, _cols)
    for r in range(_rows):
        print(" ".join(board.get_cell(r, c).get_character() or '.' for c in range(_cols)))
    answers = board.find_words()

    print(f"Found {len(answers.keys())} words")
    for w in sorted(answers.keys()):
        print(f"{w}: {answers[w]}")