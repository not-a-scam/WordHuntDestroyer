from dictionary.trie import Trie
import json

class Dictionary:
    """Dictionary helper that exposes a class-level `trie` built from
    `data/dict/words_dictionary.json`.
    """

    trie: Trie = None

    @classmethod
    def _ensure_trie(cls):
        """Load the trie from the JSON file if it hasn't been loaded yet."""
        if cls.trie is None:
            with open("data/dict/words_dictionary.json", "r") as file:
                words = json.load(file).keys()
            cls.trie = Trie(words)

    @classmethod
    def has_word(cls, word: str) -> bool:
        cls._ensure_trie()
        return cls.trie.in_trie(word)

    @classmethod
    def has_prefix(cls, prefix: str) -> bool:
        cls._ensure_trie()
        return cls.trie.has_prefix(prefix)


# Eagerly load the trie at import time so the class provides a ready static reference.
Dictionary._ensure_trie()
