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
