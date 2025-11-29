from cell import Cell
class Board:
    rows: int
    cols: int
    grid: list[list[Cell]]
    
    def __init__(self, rows, cols):
        self.rows = rows
        self.cols = cols
        self.grid = [[0 for _ in range(cols)] for _ in range(rows)]

    def set_cell(self, row: int, col: int, character: str):
        self.grid[row][col] = Cell(character)

    def get_cell(self, row: int, col: int) -> Cell:
        return self.grid[row][col]