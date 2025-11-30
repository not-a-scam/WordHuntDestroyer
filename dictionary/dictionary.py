from dictionary.trie import Trie
import json

class Dictionary:
    
    trie: Trie = None
    
    def __init__(self):
        with open("data/dict/words_dictionary.json", "r") as file:
            words = json.load(file).keys()

        self.trie = Trie(words)
        
    def has_word(self, word: str) -> bool:
        return self.trie.in_trie(word)
    
    def has_prefix(self, prefix: str) -> bool:
        return self.trie.has_prefix(prefix)