import pytest

from ff_weekly_summary.groupme import GroupMeClient


def test_recap_chunks_respect_length_and_keep_words_intact() -> None:
    words = [f"player{i}" for i in range(250)]
    chunks = GroupMeClient._split_recap(" ".join(words))

    assert len(chunks) > 1
    assert all(len(chunk) <= GroupMeClient.MAX_MESSAGE_LENGTH for chunk in chunks)
    assert [word for chunk in chunks for word in chunk.split()] == words


def test_recap_rejects_a_single_word_over_the_limit() -> None:
    oversized_word = "x" * (GroupMeClient.MAX_MESSAGE_LENGTH + 1)

    with pytest.raises(ValueError, match="single word exceeds"):
        GroupMeClient._split_recap(oversized_word)
