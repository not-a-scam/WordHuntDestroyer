from dictionary.trie import Trie
from dictionary.dictionary import Dictionary
import json


def find_words(board, dictionary):
    """Find all unique 3+ letter words on `board` using `dictionary` (Trie).

    Board letters may be uppercased; the trie is checked in lowercase.
    Returns a set of found words (uppercase, as they appear on the board).
    """
    rows = len(board)
    cols = len(board[0]) if rows > 0 else 0
    visited = [[False for _ in range(cols)] for _ in range(rows)]
    path = []
    found = dict()

    def recurse(prefix, r, c, path):
        # check bounds first
        if r < 0 or r >= rows or c < 0 or c >= cols:
            return
        if visited[r][c]:
            return

        # compute the new prefix including this cell's letter before mutating state
        letter = board[r][c]
        new_word = prefix + letter
        new_word_lower = new_word.lower()

        # prune early if no dictionary words start with this prefix
        if not dictionary.has_prefix(new_word_lower):
            return

        # safe to mutate visited/path now; ensure cleanup in finally
        visited[r][c] = True
        path.append((r, c))
        try:
            # record valid words of length >= 3 and their paths
            if len(new_word) >= 3 and dictionary.in_trie(new_word_lower):
                found[new_word] = list(path)

            # explore neighbors
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    if dr == 0 and dc == 0:
                        continue
                    recurse(new_word, r + dr, c + dc, path)
        finally:
            visited[r][c] = False
            path.pop()

    for row in range(rows):
        for col in range(cols):
            recurse("", row, col, path)

    return found





if __name__ == "__main__":
    _rows = 4
    _cols = 4

    dictionary = Dictionary()
    board = init_board(_rows, _cols)

    answers = find_words(board, dictionary)

    print(f"Found {len(answers.keys())} words")
    for w in sorted(answers.keys()):
        print(f"{w}: {answers[w]}")