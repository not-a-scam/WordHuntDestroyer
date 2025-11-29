class Cell:
    def __init__(self, character: str = ''):
        self.character = character

    def get_character(self) -> str:
        return self.character