from dictionary.trie import Trie
import json

class Dictionary:
    """Dictionary helper that exposes a class-level `trie` built from
    `data/dict/Dictionary.txt`.
    """

    trie: Trie = None

    @classmethod
    def _ensure_trie(cls):
        """Load the trie from the JSON file if it hasn't been loaded yet."""
        if cls.trie is None:
            # with open("data/dict/Dictionary.txt", "r") as file:
            #     words = [line.strip() for line in file]
            with open("data/dict/words_dictionary.json", "r") as file:
                words = json.load(file).keys()
            cls.trie = Trie(words)

    @classmethod
    def has_word(cls, word: str) -> bool:
        cls._ensure_trie()
        return cls.trie.has_word(word)

    @classmethod
    def has_prefix(cls, prefix: str) -> bool:
        cls._ensure_trie()
        return cls.trie.has_prefix(prefix)


# Eagerly load the trie at import time so the class provides a ready static reference.
Dictionary._ensure_trie()
