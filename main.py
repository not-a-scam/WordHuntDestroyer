from detector.detector import Detector
from solver.solver import play_answers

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
    play_answers(
        board,
        answers,
        move_duration=0.03,
        pause_between_words=0.05,
        words=sorted(answers.keys(), key=lambda s: (-len(s), s)),
    )
