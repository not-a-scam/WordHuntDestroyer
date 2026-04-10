from detector.detector import Detector
from solver.solver import play_answers

if __name__ == "__main__":
    from alignment_ui import run_alignment_ui
    
    detector = Detector()
    
    # Run alignment UI and wait for user to click Capture
    app = run_alignment_ui(detector)
    app.quit()
        
    screenshot = detector.capture_screenshot()
    
    _rows = 4
    _cols = 4

    board = detector.board_from_screenshot(screenshot, _rows, _cols)
    for r in range(_rows):
        print(" ".join(board.get_cell(r, c).get_character() or '.' for c in range(_cols)))
    answers = board.find_words()

    print(f"Found {len(answers.keys())} words")
    import multiprocessing
    p = multiprocessing.Process(
        target=play_answers,
        kwargs=dict(
            board=board,
            answers=answers,
            move_duration=0.03,
            pause_between_words=0.05,
            words=sorted(answers.keys(), key=lambda s: (-len(s), s))
        )
    )
    p.start()
    p.join()
