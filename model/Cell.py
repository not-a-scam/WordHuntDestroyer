from dataclasses import dataclass

@dataclass
class Cell:
    character: str = ''
    coord: tuple[int, int] = (0, 0)
    
    def __init__(self, character: str, coord: tuple[int, int] = (0, 0)):
        self.character = character
        self.coord = coord
        
    def set_character(self, character: str):
        self.character = character
        
    def get_character(self) -> str:
        return self.character
    
    def set_coord(self, coord: tuple[int, int]):
        self.coord = coord
        
    def get_coord(self) -> tuple[int, int]:
        return self.coord