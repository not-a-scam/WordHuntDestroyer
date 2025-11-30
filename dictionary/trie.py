class Trie:
    _end = '_end_'
    root: dict = None
    
    def __init__(self, words=None):
        if words is None:
            words = []
        self.root = Trie.make_trie(*words)
    
    @staticmethod
    def make_trie(*words: str) -> dict:
        root = dict()
        for word in words:
            current_dict = root
            for letter in word:
                current_dict = current_dict.setdefault(letter, {})
            current_dict[Trie._end] = Trie._end
        return root
    
    def has_prefix(self, prefix: str) -> bool:
        current_dict = self.root
        for letter in prefix:
            if letter not in current_dict:
                return False
            current_dict = current_dict[letter]
        return True
    
    def has_word(self, word: str) -> bool:
        current_dict = self.root
        for letter in word:
            if letter not in current_dict:
                return False
            current_dict = current_dict[letter]
        return Trie._end in current_dict
    
    def insert(self, word: str) -> None:
        current_dict = self.root
        for letter in word:
            current_dict = current_dict.setdefault(letter, {})
        current_dict[Trie._end] = Trie._end
    
    def delete(self, word: str) -> None:
        def _delete(current_dict, word, index):
            if index == len(word):
                if Trie._end in current_dict:
                    del current_dict[Trie._end]
                    return len(current_dict) == 0
                return False
            letter = word[index]
            if letter in current_dict:
                should_delete_child = _delete(current_dict[letter], word, index + 1)
                if should_delete_child:
                    del current_dict[letter]
                    return len(current_dict) == 0
            return False
        
        _delete(self.root, word, 0)