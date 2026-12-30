import pytest
torch = pytest.importorskip("torch")
from own_model.model import SmallCausalLM
from own_model.tokenizer import ByteTokenizer


def test_cached_incremental_logits_match_full_prefix_logits():
    torch.manual_seed(7)
    model = SmallCausalLM(vocab_size=32, context_length=12, width=16, layers=2, heads=2, dropout=0.0)
    model.eval()
    tokens = torch.tensor([[1, 4, 7, 9, 3]])
    full, _ = model(tokens)
    prefill, _, cache = model(tokens[:, :3], use_cache=True)
    step, _, cache = model(tokens[:, 3:4], past_key_values=cache, use_cache=True)
    step2, _, cache = model(tokens[:, 4:5], past_key_values=cache, use_cache=True)
    assert torch.allclose(prefill[:, -1], full[:, 2], atol=1e-5, rtol=1e-4)
    assert torch.allclose(step[:, -1], full[:, 3], atol=1e-5, rtol=1e-4)
    assert torch.allclose(step2[:, -1], full[:, 4], atol=1e-5, rtol=1e-4)


def test_cache_rejects_context_overflow():
    model = SmallCausalLM(vocab_size=32, context_length=4, width=16, layers=1, heads=2, dropout=0.0)
    model.eval()
    _, _, cache = model(torch.tensor([[1, 2, 3, 4]]), use_cache=True)
    with pytest.raises(ValueError, match="context length"):
        model(torch.tensor([[5]]), past_key_values=cache, use_cache=True)


def test_multi_token_cached_chunk_matches_full_prefix_logits():
    torch.manual_seed(11)
    model = SmallCausalLM(vocab_size=32, context_length=12, width=16, layers=2, heads=2, dropout=0.0)
    model.eval()
    tokens = torch.tensor([[1, 4, 7, 9, 3]])
    full, _ = model(tokens)
    _, _, cache = model(tokens[:, :2], use_cache=True)
    chunk, _, _ = model(tokens[:, 2:], past_key_values=cache, use_cache=True)
    assert torch.allclose(chunk, full[:, 2:], atol=1e-5, rtol=1e-4)


def test_rope_supports_context_longer_than_legacy_position_table():
    torch.manual_seed(13)
    model = SmallCausalLM(vocab_size=32, context_length=640, width=32, layers=1, heads=2, dropout=0.0)
    model.eval()
    tokens = torch.randint(0, 32, (1, 513))
    logits, _ = model(tokens)
    assert logits.shape == (1, 513, 32)
    assert model.config["position_encoding"] == "rope"


def test_learned_absolute_v1_mode_remains_available_for_old_checkpoints():
    model = SmallCausalLM(
        vocab_size=32, context_length=16, width=32, layers=1, heads=2,
        dropout=0.0, position_encoding="learned_absolute",
        kv_heads=2, normalization="pre_layer_norm", feed_forward_type="gelu",
    )
    logits, _ = model(torch.tensor([[1, 2, 3]]))
    assert logits.shape == (1, 3, 32)
    assert model.config["architecture"] == "small-causal-transformer-v1"


def test_optional_dynamic_int8_cpu_quantization_preserves_forward_shape():
    from own_model.inference import quantize_model_for_cpu
    model = SmallCausalLM(vocab_size=32, context_length=16, width=32, layers=1, heads=2, dropout=0.0)
    model.eval()
    quantized = quantize_model_for_cpu(model)
    logits, _ = quantized(torch.tensor([[1, 2, 3]]))
    assert logits.shape == (1, 3, 32)


def test_gqa_cache_stores_fewer_key_value_heads_and_matches_full_attention():
    torch.manual_seed(23)
    model = SmallCausalLM(
        vocab_size=32, context_length=24, width=32, layers=2, heads=4,
        kv_heads=2, normalization="rms_norm", feed_forward_type="swiglu", dropout=0.0,
    )
    model.eval()
    tokens = torch.tensor([[1, 4, 7, 9, 3, 5]])
    full, _ = model(tokens)
    _, _, cache = model(tokens[:, :3], use_cache=True)
    assert cache[0][0].shape[1] == 2
    step, _, cache = model(tokens[:, 3:], past_key_values=cache, use_cache=True)
    assert cache[0][0].shape[1] == 2
    assert torch.allclose(step, full[:, 3:], atol=1e-5, rtol=1e-4)
    assert model.config["architecture"].startswith("small-causal-transformer-v3")


def test_gqa_requires_kv_heads_to_divide_attention_heads():
    with pytest.raises(ValueError, match="divisor"):
        SmallCausalLM(vocab_size=32, context_length=8, width=32, layers=1, heads=4, kv_heads=3)


def test_swiglu_and_rmsnorm_produce_finite_training_loss():
    model = SmallCausalLM(
        vocab_size=32, context_length=8, width=32, layers=1, heads=4,
        kv_heads=2, normalization="rms_norm", feed_forward_type="swiglu", dropout=0.0,
    )
    logits, loss = model(torch.tensor([[1, 2, 3]]), torch.tensor([[2, 3, 4]]))
    assert logits.shape == (1, 3, 32)
    assert torch.isfinite(loss)


def test_new_model_defaults_to_v3_modern_architecture():
    model = SmallCausalLM(vocab_size=32, context_length=16, width=32, layers=1, heads=4)
    assert model.config["architecture"].startswith("small-causal-transformer-v3")
    assert model.config["kv_heads"] == 2
    assert model.config["normalization"] == "rms_norm"
    assert model.config["feed_forward_type"] == "swiglu"


def test_model_accepts_masked_targets_for_completion_only_training():
    tokenizer = ByteTokenizer()
    model = SmallCausalLM(vocab_size=tokenizer.vocab_size, context_length=32, width=16, layers=1, heads=2)
    tokens = tokenizer.encode("prompt answer")
    inputs = torch.tensor([tokens[:-1]], dtype=torch.long)
    targets = torch.tensor([[-100] * (len(tokens) - 2) + [tokens[-1]]], dtype=torch.long)
    _, loss = model(inputs, targets)
    assert loss is not None and torch.isfinite(loss)


def test_model_rejects_invalid_unmasked_target_ids():
    tokenizer = ByteTokenizer()
    model = SmallCausalLM(vocab_size=tokenizer.vocab_size, context_length=8, width=16, layers=1, heads=2)
    inputs = torch.tensor([[tokenizer.bos_id, 1]], dtype=torch.long)
    targets = torch.tensor([[-101, tokenizer.eos_id]], dtype=torch.long)
    with pytest.raises(ValueError, match="Target token ID"):
        model(inputs, targets)
