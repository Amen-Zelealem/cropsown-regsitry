"""The Farmer ID message allows 10 or 12 digits."""
from seed_rows import translations

OLD = "followed by exactly 12 digits, preserving leading zeroes."
NEW = "followed by exactly 10 or 12 digits, preserving leading zeroes."


def test_the_message_names_both_lengths():
    messages = list(map(str, translations().values()))
    assert any(NEW in text for text in messages)
    assert not any(OLD in text for text in messages)
