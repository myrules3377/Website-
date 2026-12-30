"""Lossless UTF-8 byte tokenizer with reserved special tokens.

Byte tokenization works across Roman Urdu, English, Urdu script, and source
code without an external vocabulary download. It is a reliable baseline, not
an optimal compression tokenizer and not evidence of language understanding.
"""

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class ByteTokenizer:
    pad_id: int = 256
    bos_id: int = 257
    eos_id: int = 258
    vocab_size: int = 259

    def __post_init__(self) -> None:
        special_ids = (self.pad_id, self.bos_id, self.eos_id)
        if self.vocab_size <= 256:
            raise ValueError("vocab_size must leave room for all 256 UTF-8 byte values")
        if len(set(special_ids)) != 3 or any(token < 256 or token >= self.vocab_size for token in special_ids):
            raise ValueError("Special token IDs must be unique and outside the byte-token range")

    def encode(self, text: str, *, add_special_tokens: bool = True) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        tokens = list(text.encode("utf-8"))
        return [self.bos_id, *tokens, self.eos_id] if add_special_tokens else tokens

    def encode_batch(
        self, texts: Iterable[str], *, add_special_tokens: bool = True, padding: bool = True
    ) -> tuple[list[list[int]], list[list[int]]]:
        """Encode multiple strings and optionally right-pad them.

        Returns (token_ids, attention_mask); mask values are 1 for real tokens
        and 0 for padding. The causal model currently consumes unpadded rows.
        """
        rows = [self.encode(text, add_special_tokens=add_special_tokens) for text in texts]
        if not rows:
            return [], []
        if not padding:
            return rows, [[1] * len(row) for row in rows]
        width = max(len(row) for row in rows)
        padded = [row + [self.pad_id] * (width - len(row)) for row in rows]
        masks = [[1] * len(row) + [0] * (width - len(row)) for row in rows]
        return padded, masks

    def count_tokens(self, text: str, *, add_special_tokens: bool = True) -> int:
        return len(self.encode(text, add_special_tokens=add_special_tokens))

    def decode(self, token_ids: Iterable[int], *, skip_special_tokens: bool = True) -> str:
        raw = bytearray()
        for token in token_ids:
            value = int(token)
            if value in (self.pad_id, self.bos_id, self.eos_id):
                if skip_special_tokens:
                    continue
                raise ValueError("Special tokens cannot be decoded as UTF-8 bytes")
            if not 0 <= value <= 255:
                raise ValueError(f"Token ID outside vocabulary: {value}")
            raw.append(value)
        return raw.decode("utf-8", errors="replace")

    def to_dict(self) -> dict[str, int | str]:
        return {
            "type": "utf8-byte-v1",
            "vocab_size": self.vocab_size,
            "pad_id": self.pad_id,
            "bos_id": self.bos_id,
            "eos_id": self.eos_id,
        }


@dataclass
class ByteBPETokenizer:
    """Trainable byte-level BPE tokenizer with a lossless UTF-8 fallback.

    IDs 0..2 are pad/BOS/EOS; 3..258 are raw bytes; learned merges begin at 259.
    The merge table is deterministic and serializable for checkpoint compatibility.
    """
    merges: list[tuple[int, int]]
    pad_id: int = 0
    bos_id: int = 1
    eos_id: int = 2

    def __post_init__(self) -> None:
        if len({self.pad_id, self.bos_id, self.eos_id}) != 3 or set(
            (self.pad_id, self.bos_id, self.eos_id)
        ) != {0, 1, 2}:
            raise ValueError("BPE special token IDs must be the reserved values 0, 1 and 2")

    @property
    def vocab_size(self) -> int:
        return 259 + len(self.merges)

    @classmethod
    def train(cls, texts: Iterable[str], *, num_merges: int = 1000, min_frequency: int = 2):
        if num_merges < 0 or min_frequency < 2:
            raise ValueError("num_merges must be non-negative and min_frequency at least 2")
        sequences = [list(text.encode("utf-8")) for text in texts if isinstance(text, str) and text]
        if not sequences:
            raise ValueError("Tokenizer training needs at least one non-empty text")
        merges: list[tuple[int, int]] = []
        for _ in range(num_merges):
            from collections import Counter
            counts = Counter()
            for sequence in sequences:
                counts.update(zip(sequence, sequence[1:]))
            if not counts:
                break
            pair, frequency = min(counts.items(), key=lambda item: (-item[1], item[0]))
            if frequency < min_frequency:
                break
            new_id = 259 + len(merges)
            merges.append((pair[0] + 3, pair[1] + 3))
            raw_left, raw_right = pair
            updated = []
            for sequence in sequences:
                result = []
                index = 0
                while index < len(sequence):
                    if index + 1 < len(sequence) and sequence[index] == raw_left and sequence[index + 1] == raw_right:
                        result.append(new_id - 3)
                        index += 2
                    else:
                        result.append(sequence[index])
                        index += 1
                updated.append(result)
            sequences = updated
        return cls(merges=merges)

    def _expanded_vocab(self) -> dict[int, bytes]:
        vocab = {index + 3: bytes([index]) for index in range(256)}
        for token_id, (left, right) in enumerate(self.merges, start=259):
            vocab[token_id] = vocab[left] + vocab[right]
        return vocab

    def encode(self, text: str, *, add_special_tokens: bool = True) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        tokens = [value + 3 for value in text.encode("utf-8")]
        for merge_index, (left, right) in enumerate(self.merges):
            merged_id = 259 + merge_index
            result = []
            index = 0
            while index < len(tokens):
                if index + 1 < len(tokens) and tokens[index] == left and tokens[index + 1] == right:
                    result.append(merged_id)
                    index += 2
                else:
                    result.append(tokens[index])
                    index += 1
            tokens = result
        return [self.bos_id, *tokens, self.eos_id] if add_special_tokens else tokens

    def decode(self, token_ids: Iterable[int], *, skip_special_tokens: bool = True) -> str:
        vocabulary = self._expanded_vocab()
        raw = bytearray()
        for item in token_ids:
            token = int(item)
            if token in (self.pad_id, self.bos_id, self.eos_id):
                if skip_special_tokens:
                    continue
                raise ValueError("Special tokens cannot be decoded as UTF-8 bytes")
            if token not in vocabulary:
                raise ValueError(f"Token ID outside vocabulary: {token}")
            raw.extend(vocabulary[token])
        return raw.decode("utf-8", errors="replace")

    def count_tokens(self, text: str, *, add_special_tokens: bool = True) -> int:
        return len(self.encode(text, add_special_tokens=add_special_tokens))

    def to_dict(self) -> dict:
        return {
            "type": "byte-bpe-v1", "pad_id": self.pad_id, "bos_id": self.bos_id,
            "eos_id": self.eos_id, "merges": [list(pair) for pair in self.merges],
            "vocab_size": self.vocab_size,
        }

    @classmethod
    def from_dict(cls, data: dict):
        if data.get("type") != "byte-bpe-v1" or not isinstance(data.get("merges"), list):
            raise ValueError("Unsupported BPE tokenizer format")
        merges = []
        for pair in data["merges"]:
            if not isinstance(pair, list) or len(pair) != 2 or not all(isinstance(x, int) for x in pair):
                raise ValueError("Invalid BPE merge record")
            merges.append((pair[0], pair[1]))
        tokenizer = cls(merges=merges, pad_id=int(data.get("pad_id", 0)),
                        bos_id=int(data.get("bos_id", 1)), eos_id=int(data.get("eos_id", 2)))
        if int(data.get("vocab_size", tokenizer.vocab_size)) != tokenizer.vocab_size:
            raise ValueError("BPE tokenizer vocabulary size does not match its merge table")
        # Validate that every merge references a token already present.
        available = set(range(3, 259))
        for token_id, (left, right) in enumerate(tokenizer.merges, start=259):
            if left not in available or right not in available:
                raise ValueError(f"BPE merge {token_id} references an unknown token")
            available.add(token_id)
        return tokenizer
