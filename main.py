from dictionary.trie import Trie
import json


def find_words(board, dictionary):
    """Find all unique 3+ letter words on `board` using `dictionary` (Trie).

    Board letters may be uppercased; the trie is checked in lowercase.
    Returns a set of found words (uppercase, as they appear on the board).
    """
    rows = len(board)
    cols = len(board[0]) if rows > 0 else 0
    visited = [[False for _ in range(cols)] for _ in range(rows)]
    found = set()

    def recurse(prefix, r, c):
        # check bounds first
        if r < 0 or r >= rows or c < 0 or c >= cols:
            return
        if visited[r][c]:
            return

        letter = board[r][c]
        new_word = prefix + letter
        new_word_lower = new_word.lower()

        # prune if no words start with this prefix
        if not dictionary.has_prefix(new_word_lower):
            return

        visited[r][c] = True

        # record valid words of length >= 3
        if len(new_word) >= 3 and dictionary.in_trie(new_word_lower):
            found.add(new_word)

        # explore neighbors
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                recurse(new_word, r + dr, c + dc)

        visited[r][c] = False

    for row in range(rows):
        for col in range(cols):
            recurse("", row, col)

    return found


def init_dictionary():
    with open("data/dict/words_dictionary.json", "r") as file:
        words = json.load(file).keys()

    dictionary = Trie(words)
    return dictionary


def init_board(_rows, _cols):
    board = [[0 for _ in range(_cols)] for _ in range(_rows)]
    for r in range(_rows):
        rawrow = input(f"Enter characters for row {r} (length {_cols}): ").strip().upper()
        if len(rawrow) == _cols:
            for c in range(_cols):
                board[r][c] = rawrow[c]
        else:
            print("Invalid row length. Please enter characters one by one.")
            for c in range(_cols):
                board[r][c] = input(f"Enter character for cell ({r}, {c}): ").strip().upper()
    return board


if __name__ == "__main__":
    _rows = 4
    _cols = 4

    dictionary = init_dictionary()
    board = init_board(_rows, _cols)

    answers = find_words(board, dictionary)

    print(f"Found {len(answers)} words")
    for w in sorted(answers):
        print(w)
