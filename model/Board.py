from model.cell import Cell
from dictionary.dictionary import Dictionary

class Board:
    rows: int
    cols: int
    grid: list[list[Cell]]
    
    def __init__(self, rows: int, cols: int):
        self.rows = rows
        self.cols = cols
        self.grid = [[Cell('') for _ in range(cols)] for _ in range(rows)]

    def fill_cells(self):
        for r in range(self.rows):
            while(True):
                rawrow = input(f"Enter characters for row {r} (length {self.cols}): ").strip().upper()
                if len(rawrow) != self.cols:
                    continue
                for c in range(self.cols):
                    self.get_cell(r, c).set_character(rawrow[c])
                break

    def set_cell(self, row: int, col: int, character: str, coord: tuple[int, int] = (0, 0)):
        self.get_cell(row, col).set_character(character)
        self.get_cell(row, col).set_coord(coord)

    def get_cell(self, row: int, col: int) -> Cell:
        return self.grid[row][col]
    
    def find_words(self):
        """Find all unique 3+ letter words on `board` using `dictionary` (Trie).

        Board letters may be uppercased; the trie is checked in lowercase.
        Returns a set of found words (uppercase, as they appear on the board).
        """
        visited = [[False for _ in range(self.cols)] for _ in range(self.rows)]
        path = []
        found = dict()

        def recurse(prefix, r, c, path):
            # check bounds first
            if r < 0 or r >= self.rows or c < 0 or c >= self.cols:
                return
            if visited[r][c]:
                return

            # compute the new prefix including this cell's letter before mutating state
            letter = self.get_cell(r, c).get_character()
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

        for row in range(self.rows):
            for col in range(self.cols):
                recurse("", row, col, path)

        return found    
