import hashlib
import json
import pytest

torch = pytest.importorskip("torch")

from own_model.inference import generate_text, load_owned_model
from own_model.model import SmallCausalLM
from own_model.tokenizer import ByteBPETokenizer, ByteTokenizer


def _write_checkpoint(folder, model, tokenizer, *, architecture=None):
    folder.mkdir(parents=True, exist_ok=True)
    checkpoint = folder / "checkpoint.pt"
    saved_config = dict(model.config)
    if saved_config["architecture"] == "small-causal-transformer-v1":
        saved_config.pop("kv_heads", None)
        saved_config.pop("feed_forward_type", None)
    torch.save({"model_state": model.state_dict(), "config": saved_config}, checkpoint)
    digest = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    manifest = {
        "format_version": 2,
        "model_name": "test-owned-model",
        "architecture": architecture or model.config["architecture"],
        "model_config": saved_config,
        "tokenizer": tokenizer.to_dict(),
        "tokenizer_sha256": hashlib.sha256(
            json.dumps(tokenizer.to_dict(), ensure_ascii=False, sort_keys=True).encode("utf-8")
        ).hexdigest(),
        "training_origin": "random_initialization",
        "checkpoint": {"file": checkpoint.name, "sha256": digest},
    }
    (folder / "model-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")


def test_legacy_v1_checkpoint_still_loads(tmp_path):
    tokenizer = ByteTokenizer()
    model = SmallCausalLM(
        vocab_size=tokenizer.vocab_size, context_length=32, width=16,
        layers=1, heads=2, dropout=0.0, position_encoding="learned_absolute",
        kv_heads=2, normalization="pre_layer_norm", feed_forward_type="gelu",
    )
    folder = tmp_path / "v1"
    _write_checkpoint(folder, model, tokenizer)
    loaded, loaded_tokenizer, manifest = load_owned_model(folder)
    assert loaded.config["architecture"] == "small-causal-transformer-v1"
    assert isinstance(loaded_tokenizer, ByteTokenizer)
    assert manifest["training_origin"] == "random_initialization"


def test_v2_bpe_checkpoint_loads_with_exact_vocabulary(tmp_path):
    examples = ["English hello", "Roman Urdu mujhe code do", "اردو مثال"]
    tokenizer = ByteBPETokenizer.train(examples * 3, num_merges=20)
    model = SmallCausalLM(
        vocab_size=tokenizer.vocab_size, context_length=32, width=16,
        layers=1, heads=2, dropout=0.0,
    )
    folder = tmp_path / "v2"
    _write_checkpoint(folder, model, tokenizer)
    loaded, loaded_tokenizer, _ = load_owned_model(folder)
    assert loaded.config["position_encoding"] == "rope"
    assert loaded.config["vocab_size"] == loaded_tokenizer.vocab_size
    assert loaded_tokenizer.decode(loaded_tokenizer.encode(examples[1])) == examples[1]


def test_generation_rolls_context_window_without_exceeding_cache(monkeypatch):
    tokenizer = ByteTokenizer()
    model = SmallCausalLM(
        vocab_size=tokenizer.vocab_size, context_length=8, width=16,
        layers=1, heads=2, dropout=0.0,
    )
    model.eval()
    monkeypatch.setattr(
        torch, "multinomial",
        lambda probabilities, num_samples: torch.tensor([[65]], device=probabilities.device),
    )
    output = generate_text(model, tokenizer, "abc", max_new_tokens=20, top_k=1)
    assert output.startswith("abc")
    assert output.count("A") >= 10


def test_loader_rejects_tokenizer_manifest_fingerprint_mismatch(tmp_path):
    examples = ["repeat this text", "repeat this code", "repeat these words"]
    tokenizer = ByteBPETokenizer.train(examples * 3, num_merges=20)
    model = SmallCausalLM(
        vocab_size=tokenizer.vocab_size, context_length=32, width=16,
        layers=1, heads=2, dropout=0.0,
    )
    folder = tmp_path / "tampered-tokenizer"
    _write_checkpoint(folder, model, tokenizer)
    manifest_path = folder / "model-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["tokenizer"]["merges"]
    manifest["tokenizer"]["merges"][0] = [3, 5]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="Tokenizer SHA-256"):
        load_owned_model(folder)


def test_greedy_decoding_is_deterministic_for_fixed_checkpoint():
    tokenizer = ByteTokenizer()
    model = SmallCausalLM(
        vocab_size=tokenizer.vocab_size, context_length=32, width=16,
        layers=1, heads=2, dropout=0.0,
    )
    model.eval()
    first = generate_text(model, tokenizer, "Reasoning task:", max_new_tokens=8, do_sample=False)
    second = generate_text(model, tokenizer, "Reasoning task:", max_new_tokens=8, do_sample=False)
    assert first == second


def test_deep_reasoning_uses_two_passes_but_returns_only_reviewed_response(monkeypatch):
    import own_model.inference as inference
    calls = []

    def fake_generate(model, tokenizer, prompt, **kwargs):
        calls.append((prompt, kwargs))
        return prompt + ("Draft notes: checked the steps." if len(calls) == 1 else "Final answer: 42")

    monkeypatch.setattr(inference, "generate_text", fake_generate)
    result = inference.generate_deliberate_answer(
        object(), object(), "What is the answer?", max_new_tokens=32
    )
    assert len(calls) == 2
    assert result["reasoning_passes"] == 2
    assert result["draft_kept_private"] is True
    assert result["output"] == "Final answer: 42"
    assert "Draft notes:" not in result["output"]
    assert "Draft notes:" in calls[1][0]


def test_generate_text_rejects_out_of_range_repetition_penalty():
    tokenizer = ByteTokenizer()
    model = SmallCausalLM(vocab_size=tokenizer.vocab_size, context_length=16, width=16, layers=1, heads=2)
    with pytest.raises(ValueError, match="repetition_penalty"):
        generate_text(model, tokenizer, "hi", max_new_tokens=2, repetition_penalty=3.0)


def test_deep_reasoning_uses_verified_local_tool_for_supported_arithmetic(monkeypatch):
    import own_model.inference as inference
    def forbidden_generate(*args, **kwargs):
        raise AssertionError('Supported arithmetic should use the deterministic local reasoning tool.')
    monkeypatch.setattr(inference, 'generate_text', forbidden_generate)
    prompt = (
        "Solve the following task. Check each condition and calculation. "
        "Give a concise justification, then end with exactly 'Final answer: <answer>'.\n"
        'Question: Stock problem 100001. A shop has 45 notebooks. It receives 22 more. '
        'A stock simulation then multiplies the updated count by 5, and 16 are removed. '
        'What is the simulated final count?\nReasoning summary:'
    )
    result = inference.generate_deliberate_answer(object(), object(), prompt)
    assert result['tool_verified'] is True
    assert result['reasoning_method'] == 'deterministic-local-reasoning-tool'
    assert result['reasoning_passes'] == 0
    assert result['output'].endswith('Final answer: 319')


def test_deep_reasoning_uses_clear_fallback_when_model_returns_empty_review(monkeypatch):
    import own_model.inference as inference
    calls = []

    def fake_generate(model, tokenizer, prompt, **kwargs):
        calls.append(prompt)
        if len(calls) == 1:
            return prompt + "Draft notes: incomplete."
        return prompt  # Simulate the model immediately emitting EOS.

    monkeypatch.setattr(inference, "generate_text", fake_generate)
    result = inference.generate_deliberate_answer(
        object(), object(), "Explain a general topic.", max_new_tokens=32
    )
    assert result["reasoning_passes"] == 2
    assert result["review_fallback_used"] is True
    assert result["tool_verified"] is False
    assert "couldn't generate a reliable response" in result["output"]
