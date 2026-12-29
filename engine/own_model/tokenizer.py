"""UTF-8 byte tokenizer with reserved special tokens.

Byte tokenization is intentionally simple and lossless across Roman Urdu, English,
Urdu script, and source code. It is a baseline tokenizer, not a claim of optimal
compression or language understanding.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ByteTokenizer:
    pad_id: int = 256
    bos_id: int = 257
    eos_id: int = 258
    vocab_size: int = 259

    def encode(self, text: str, *, add_special_tokens: bool = True) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        tokens = list(text.encode("utf-8"))
        return [self.bos_id, *tokens, self.eos_id] if add_special_tokens else tokens

    def decode(self, token_ids: list[int], *, skip_special_tokens: bool = True) -> str:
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
