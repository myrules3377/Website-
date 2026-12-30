from own_model.tokenizer import ByteTokenizer


def test_tokenizer_round_trips_roman_urdu_english_and_urdu():
    tokenizer = ByteTokenizer()
    text = "Mujhe Python code likh do — یہ اردو ہے — English too."
    assert tokenizer.decode(tokenizer.encode(text)) == text


def test_tokenizer_can_encode_without_special_tokens():
    tokenizer = ByteTokenizer()
    assert tokenizer.encode("abc", add_special_tokens=False) == [97, 98, 99]


def test_tokenizer_rejects_invalid_token_ids():
    tokenizer = ByteTokenizer()
    try:
        tokenizer.decode([300])
    except ValueError as error:
        assert "outside vocabulary" in str(error)
    else:
        raise AssertionError("Expected invalid token ID to be rejected")


def test_byte_bpe_round_trips_english_urdu_roman_urdu_and_code():
    from own_model.tokenizer import ByteBPETokenizer
    samples = [
        "English: write a Python function.",
        "Roman Urdu: mujhe simple code samjhao.",
        "اردو: یہ ایک تعلیمی مثال ہے۔",
        "const greeting = 'hello';",
    ]
    tokenizer = ByteBPETokenizer.train(samples * 4, num_merges=80, min_frequency=2)
    for sample in samples:
        assert tokenizer.decode(tokenizer.encode(sample)) == sample


def test_byte_bpe_learns_merges_and_saves_loads():
    from own_model.tokenizer import ByteBPETokenizer
    texts = ["repeat repeat repeat", "repeat repeat code", "repeat repeat"]
    tokenizer = ByteBPETokenizer.train(texts, num_merges=30, min_frequency=2)
    assert tokenizer.vocab_size > 259
    text = "repeat repeat"
    encoded = tokenizer.encode(text, add_special_tokens=False)
    assert len(encoded) < len(text.encode("utf-8"))
    restored = ByteBPETokenizer.from_dict(tokenizer.to_dict())
    assert restored.decode(restored.encode(text)) == text


def test_byte_bpe_rejects_invalid_merge_reference():
    import pytest
    from own_model.tokenizer import ByteBPETokenizer
    with pytest.raises(ValueError, match="unknown token"):
        ByteBPETokenizer.from_dict({
            "type": "byte-bpe-v1", "merges": [[9999, 9998]], "vocab_size": 260
        })
