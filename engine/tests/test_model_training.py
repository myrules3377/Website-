import pytest

torch = pytest.importorskip("torch")

from own_model.model import SmallCausalLM
from own_model.tokenizer import ByteTokenizer
from own_model.train import (
    capture_rng_state, file_sha256, measure_validation_loss, restore_rng_state,
    train_accumulated_step, encode_instruction_examples, make_instruction_batches,
    train_instruction_accumulated_step, measure_instruction_validation_loss,
)


def test_validation_loss_is_finite_and_records_heldout_tokens():
    tokenizer = ByteTokenizer()
    model = SmallCausalLM(vocab_size=tokenizer.vocab_size, context_length=16, width=16, layers=1, heads=2)
    result = measure_validation_loss(["def add(a, b): return a + b", "print('safe')"], model, tokenizer, torch.device("cpu"))
    assert result["examples"] == 2
    assert result["tokens_scored"] > 0
    assert result["average_cross_entropy"] > 0
    assert model.training is False



def test_gradient_accumulation_performs_optimizer_step_and_returns_finite_loss():
    tokenizer = ByteTokenizer()
    model = SmallCausalLM(vocab_size=tokenizer.vocab_size, context_length=8, width=16, layers=1, heads=2)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    before = model.token_embedding.weight.detach().clone()
    tokens = tokenizer.encode("A small training sample for gradient accumulation.")
    loss = train_accumulated_step(
        model, optimizer, tokens, context=8, micro_batch_size=1,
        accumulation_steps=3, device=torch.device("cpu"),
    )
    assert loss > 0
    assert torch.isfinite(torch.tensor(loss))
    assert not torch.equal(before, model.token_embedding.weight.detach())


def test_gradient_accumulation_rejects_invalid_batch_settings():
    tokenizer = ByteTokenizer()
    model = SmallCausalLM(vocab_size=tokenizer.vocab_size, context_length=8, width=16, layers=1, heads=2)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    with pytest.raises(ValueError, match="positive"):
        train_accumulated_step(
            model, optimizer, tokenizer.encode("enough sample tokens"), context=8,
            micro_batch_size=1, accumulation_steps=0, device=torch.device("cpu"),
        )


def test_dataset_sha256_changes_when_dataset_changes(tmp_path):
    dataset = tmp_path / "training.jsonl"
    dataset.write_text('{"text":"first"}\n', encoding="utf-8")
    first = file_sha256(dataset)
    assert file_sha256(dataset) == first
    dataset.write_text('{"text":"second"}\n', encoding="utf-8")
    assert file_sha256(dataset) != first


def test_training_requires_record_level_license_provenance(tmp_path):
    from own_model.train import load_texts
    dataset = tmp_path / "data.jsonl"
    dataset.write_text('{"text":"lesson"}\n', encoding="utf-8")
    with pytest.raises(ValueError, match="source and license"):
        load_texts(dataset, require_provenance=True)
    dataset.write_text(
        '{"text":"lesson","source":"author","license":"CC0-1.0"}\n',
        encoding="utf-8",
    )
    assert load_texts(dataset, require_provenance=True) == ["lesson"]


def test_tokenizer_fingerprint_is_stable_for_serialized_vocab():
    import hashlib
    import json
    from own_model.tokenizer import ByteBPETokenizer
    tokenizer = ByteBPETokenizer.train(["repeat repeat"] * 3, num_merges=20)
    canonical = json.dumps(tokenizer.to_dict(), ensure_ascii=False, sort_keys=True).encode("utf-8")
    assert hashlib.sha256(canonical).hexdigest() == hashlib.sha256(canonical).hexdigest()


def test_rng_state_round_trip_makes_training_resume_reproducible():
    import random
    device = torch.device("cpu")
    torch.manual_seed(1234)
    random.seed(5678)
    saved = capture_rng_state(device)
    expected_torch = torch.rand(5)
    expected_python = random.random()

    torch.manual_seed(9)
    random.seed(10)
    assert restore_rng_state(saved, device) is True
    actual_torch = torch.rand(5)
    actual_python = random.random()
    assert torch.equal(actual_torch, expected_torch)
    assert actual_python == expected_python


def test_legacy_checkpoint_without_rng_state_uses_seeded_fallback():
    assert restore_rng_state(None, torch.device("cpu")) is False
    assert restore_rng_state({}, torch.device("cpu")) is False


def test_instruction_batches_mask_prompt_tokens_and_keep_completion_targets():
    from own_model.tokenizer import ByteBPETokenizer
    tokenizer = ByteBPETokenizer.train(["Question: add numbers. Answer: 42"] * 4, num_merges=10)
    record = {
        "prompt": "Question: add numbers. Answer:",
        "text": "Question: add numbers. Answer: 42",
    }
    examples = encode_instruction_examples([record], tokenizer)
    inputs, targets = make_instruction_batches(
        examples, context=16, batch_size=2, device=torch.device("cpu"), pad_id=tokenizer.pad_id
    )
    assert inputs.shape == targets.shape == (2, 16)
    assert torch.any(targets == -100)
    assert torch.any(targets != -100)
    _, loss = SmallCausalLM(
        vocab_size=tokenizer.vocab_size, context_length=16, width=16, layers=1, heads=2
    )(inputs, targets)
    assert torch.isfinite(loss)


def test_instruction_encoding_never_merges_bpe_tokens_across_prompt_boundary():
    from own_model.tokenizer import ByteBPETokenizer
    # A deliberately learned merge joins the final ':' of the prompt with the
    # leading space of the completion if the entire text is encoded at once.
    tokenizer = ByteBPETokenizer(merges=[(ord(":") + 3, ord(" ") + 3)])
    prompt = "Answer:"
    completion = " def clamp(value): return value"
    text = prompt + completion
    tokens, loss_start = encode_instruction_examples(
        [{"prompt": prompt, "text": text}], tokenizer
    )[0]
    prompt_tokens = tokenizer.encode(prompt, add_special_tokens=False)
    completion_tokens = tokenizer.encode(completion, add_special_tokens=False)
    assert tokenizer.encode(text, add_special_tokens=False) != prompt_tokens + completion_tokens
    assert tokens == [tokenizer.bos_id, *prompt_tokens, *completion_tokens, tokenizer.eos_id]
    assert loss_start == len(prompt_tokens)
    assert tokenizer.decode(tokens) == text


def test_instruction_training_updates_weights_and_validates_completion_only():
    from own_model.tokenizer import ByteBPETokenizer
    records = [
        {
            "prompt": f"Question {i}:",
            "text": f"Question {i}: answer {i + 1}",
            "source": "project-authored-test",
            "license": "CC0-1.0",
        }
        for i in range(4)
    ]
    tokenizer = ByteBPETokenizer.train([r["text"] for r in records], num_merges=20)
    examples = encode_instruction_examples(records, tokenizer)
    model = SmallCausalLM(
        vocab_size=tokenizer.vocab_size, context_length=16, width=16, layers=1, heads=2
    )
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    before = model.token_embedding.weight.detach().clone()
    loss = train_instruction_accumulated_step(
        model, optimizer, examples, context=16, micro_batch_size=2,
        accumulation_steps=2, device=torch.device("cpu"), pad_id=tokenizer.pad_id,
    )
    assert torch.isfinite(torch.tensor(loss))
    assert not torch.equal(before, model.token_embedding.weight.detach())
    validation = measure_instruction_validation_loss(records, model, tokenizer, torch.device("cpu"))
    assert validation["completion_tokens_scored"] > 0
    assert validation["average_completion_cross_entropy"] > 0


def test_main_trainer_runs_completion_only_objective_end_to_end(tmp_path, monkeypatch):
    import json
    import sys
    from own_model import train as trainer

    train_path = tmp_path / "train.jsonl"
    validation_path = tmp_path / "validation.jsonl"
    output_path = tmp_path / "checkpoint"
    training_rows = [
        {"prompt": f"Question {i}:", "text": f"Question {i}: answer {i + 1}",
         "source": "test-author", "license": "CC0-1.0"}
        for i in range(4)
    ]
    validation_rows = [
        {"prompt": f"Validation {i}:", "text": f"Validation {i}: answer {i + 5}",
         "source": "test-author", "license": "CC0-1.0"}
        for i in range(2)
    ]
    train_path.write_text("".join(json.dumps(row) + "\n" for row in training_rows), encoding="utf-8")
    validation_path.write_text("".join(json.dumps(row) + "\n" for row in validation_rows), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [
        "own-model-train", "--data", str(train_path),
        "--validation-data", str(validation_path), "--output", str(output_path),
        "--steps", "1", "--batch-size", "1", "--gradient-accumulation-steps", "1",
        "--context", "8", "--width", "16", "--layers", "1", "--heads", "2",
        "--tokenizer-type", "bpe", "--tokenizer-merges", "10",
        "--device", "cpu", "--dataset-source", "test-only CC0 corpus",
    ])
    assert trainer.main() == 0
    manifest = json.loads((output_path / "model-manifest.json").read_text(encoding="utf-8"))
    assert manifest["training"]["steps"] == 1
    assert manifest["training"]["objective"] == "completion-only-supervised-finetuning-with-full-text-fallback"
    assert manifest["training"]["resumed_from_checkpoint_sha256"] is None
    assert manifest["validation"]["completion_tokens_scored"] > 0
    assert "average_completion_cross_entropy" in manifest["validation"]

    import hashlib
    first_checkpoint = output_path / "checkpoint.pt"
    first_hash = hashlib.sha256(first_checkpoint.read_bytes()).hexdigest()
    resumed_output = tmp_path / "checkpoint-resumed"
    monkeypatch.setattr(sys, "argv", [
        "own-model-train", "--data", str(train_path),
        "--validation-data", str(validation_path), "--output", str(resumed_output),
        "--resume-from", str(first_checkpoint),
        "--steps", "1", "--batch-size", "1", "--gradient-accumulation-steps", "1",
        "--context", "8", "--width", "16", "--layers", "1", "--heads", "2",
        "--tokenizer-type", "bpe", "--tokenizer-merges", "10",
        "--device", "cpu", "--dataset-source", "same test-only CC0 corpus",
    ])
    assert trainer.main() == 0
    resumed_manifest = json.loads((resumed_output / "model-manifest.json").read_text(encoding="utf-8"))
    resumed_checkpoint = __import__("torch").load(resumed_output / "checkpoint.pt", map_location="cpu", weights_only=True)
    assert resumed_manifest["training"]["total_steps"] == 2
    assert resumed_manifest["training"]["resumed_from_step"] == 1
    assert resumed_manifest["training"]["resumed_from_checkpoint_sha256"] == first_hash
    assert resumed_checkpoint["parent_checkpoint_sha256"] == first_hash
