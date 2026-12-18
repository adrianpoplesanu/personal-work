"""Turn characters into integers and back.

A character that never appears in the training file has no row in the
embedding table, so encoding refuses it.
"""


class CharTokenizer:
    def __init__(self, text: str) -> None:
        # Sorting makes the ids stable: the same file always yields the same ids.
        self._build("".join(sorted(set(text))))

    def _build(self, chars: str) -> None:
        self.chars = chars
        self.stoi = {ch: index for index, ch in enumerate(chars)}
        self.itos = {index: ch for index, ch in enumerate(chars)}

    @property
    def vocab_size(self) -> int:
        return len(self.chars)

    def encode(self, text: str) -> list[int]:
        ids: list[int] = []
        for ch in text:
            try:
                ids.append(self.stoi[ch])
            except KeyError:
                raise ValueError(
                    f"{ch!r} is not in the training vocabulary. "
                    "A prompt can only use characters that appeared in the training file."
                ) from None
        return ids

    def decode(self, ids: list[int]) -> str:
        return "".join(self.itos[index] for index in ids)

    def state_dict(self) -> dict[str, str]:
        return {"chars": self.chars}

    @classmethod
    def from_state_dict(cls, state: dict[str, str]) -> "CharTokenizer":
        tokenizer = cls.__new__(cls)
        tokenizer._build(state["chars"])
        return tokenizer
