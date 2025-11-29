from dataclasses import dataclass

@dataclass
class Cell:
    character: str = ''
    
    def __init__(self, character: str):
        self.character = character