import pytest

torch = pytest.importorskip("torch")

from own_model.model import SmallCausalLM
from own_model.tokenizer import ByteTokenizer


def test_model_forward_and_parameter_count():
    model = SmallCausalLM(vocab_size=259, context_length=16, width=16, layers=2, heads=2)
    inputs = torch.tensor([[257, 97, 258]])
    logits, loss = model(inputs, inputs)
    assert tuple(logits.shape) == (1, 3, 259)
    assert loss is not None and torch.isfinite(loss)
    assert model.parameter_count() > 0
    assert model.parameter_count(trainable_only=True) == model.parameter_count()


def test_model_rejects_invalid_dimensions_and_dropout():
    with pytest.raises(ValueError, match="divisible"):
        SmallCausalLM(width=15, heads=2)
    with pytest.raises(ValueError, match="dropout"):
        SmallCausalLM(dropout=1.0)


def test_model_rejects_invalid_input_shapes_and_token_ids():
    model = SmallCausalLM(vocab_size=259, context_length=16, width=16, layers=1, heads=2)
    with pytest.raises(ValueError, match="shape"):
        model(torch.tensor([1, 2, 3]))
    with pytest.raises(ValueError, match="vocabulary"):
        model(torch.tensor([[300]]))


def test_model_rejects_target_shape_mismatch():
    model = SmallCausalLM(vocab_size=259, context_length=16, width=16, layers=1, heads=2)
    with pytest.raises(ValueError, match="same shape"):
        model(torch.tensor([[1, 2]]), torch.tensor([[1]]))


def test_byte_tokenizer_round_trips_multilingual_text():
    tokenizer = ByteTokenizer()
    text = "Mujhe Python code likh do — یہ اردو ہے — English too."
    assert tokenizer.decode(tokenizer.encode(text)) == text


def test_byte_tokenizer_batch_padding_and_masks():
    tokenizer = ByteTokenizer()
    rows, masks = tokenizer.encode_batch(["hi", "hello"])
    assert len(rows) == 2 and len(rows[0]) == len(rows[1])
    assert masks[0].count(0) > 0
    assert masks[1] == [1] * len(masks[1])
    assert tokenizer.count_tokens("abc") == 5


def test_byte_tokenizer_rejects_invalid_special_token_configuration():
    with pytest.raises(ValueError, match="unique"):
        ByteTokenizer(pad_id=256, bos_id=256, eos_id=258)
