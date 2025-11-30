from cell import Cell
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
