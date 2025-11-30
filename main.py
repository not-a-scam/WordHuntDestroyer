from model.board import Board


if __name__ == "__main__":
    _rows = 4
    _cols = 4

    board = Board(_rows, _cols)
    board.fill_cells()
    for r in range(_rows):
        print(" ".join(board.get_cell(r, c).get_character() or '.' for c in range(_cols)))
    answers = board.find_words()

    print(f"Found {len(answers.keys())} words")
    for w in sorted(answers.keys()):
        print(f"{w}: {answers[w]}")