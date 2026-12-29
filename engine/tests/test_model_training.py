import pytest

torch = pytest.importorskip("torch")

from own_model.model import SmallCausalLM
from own_model.tokenizer import ByteTokenizer
from own_model.train import measure_validation_loss


def test_validation_loss_is_finite_and_records_heldout_tokens():
    tokenizer = ByteTokenizer()
    model = SmallCausalLM(vocab_size=tokenizer.vocab_size, context_length=16, width=16, layers=1, heads=2)
    result = measure_validation_loss(["def add(a, b): return a + b", "print('safe')"], model, tokenizer, torch.device("cpu"))
    assert result["examples"] == 2
    assert result["tokens_scored"] > 0
    assert result["average_cross_entropy"] > 0
    assert model.training is False
