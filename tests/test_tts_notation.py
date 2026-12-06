from engine.voice_gen import clean_for_tts


def test_scientific_notation_keeps_its_sign_and_is_read_aloud():
    out = clean_for_tts("Its cross\u2011section is 5.1\u202f\u00d7\u202f10\u207b\u00b3\u00b9\u202fm\u00b2. With roughly 2\u202f\u00d7\u202f10\u00b2\u2075 molecules.")
    assert "5.1 times ten to the power of minus 31 m squared" in out
    assert "2 times ten to the power of 25 molecules" in out


def test_a_plain_multiplication_sign_is_read_as_times():
    assert clean_for_tts("A 3 \u00d7 4 grid") == "A 3 times 4 grid"
    assert clean_for_tts("It is 100\u00b0C outside") == "It is 100 degrees Celsius outside"
