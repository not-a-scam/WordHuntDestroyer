from dataclasses import dataclass

@dataclass
class Cell:
    character: str = ''
    row: int = -1
    col: int = -1
    
    def __init__(self, character: str, row: int = -1, col: int = -1):
        self.character = character
        self.row = row
        self.col = col
        
    def set_character(self, character: str):
        self.character = character
        
    def get_character(self) -> str:
        return self.character