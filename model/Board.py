from model.cell import Cell
from dictionary.dictionary import Dictionary

class Board:
    rows: int
    cols: int
    grid: list[list[Cell]]
    
    def __init__(self, rows, cols):
        self.rows = rows
        self.cols = cols
        self.grid = [[0 for _ in range(cols)] for _ in range(rows)]
        for r in range(rows):
            while(True):
                rawrow = input(f"Enter characters for row {r} (length {cols}): ").strip().upper()
                if len(rawrow) != cols:
                    continue
                for c in range(cols):
                    self.grid[r][c] = Cell(rawrow[c])
                break

    def set_cell(self, row: int, col: int, character: str):
        self.grid[row][col] = Cell(character)

    def get_cell(self, row: int, col: int) -> Cell:
        return self.grid[row][col]
    
    def find_words(self):
        """Find all unique 3+ letter words on `board` using `dictionary` (Trie).

        Board letters may be uppercased; the trie is checked in lowercase.
        Returns a set of found words (uppercase, as they appear on the board).
        """
        rows = self.rows
        cols = self.cols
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
            letter = self.get_cell(r, c).character
            new_word = prefix + letter
            new_word_lower = new_word.lower()

            # prune early if no dictionary words start with this prefix
            if not Dictionary.has_prefix(new_word_lower):
                return

            # safe to mutate visited/path now; ensure cleanup in finally
            visited[r][c] = True
            path.append((r, c))
            try:
                # record valid words of length >= 3 and their paths
                if len(new_word) >= 3 and Dictionary.has_word(new_word_lower):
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
