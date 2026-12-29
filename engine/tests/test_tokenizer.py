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
