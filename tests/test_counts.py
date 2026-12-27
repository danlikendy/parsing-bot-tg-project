from types import SimpleNamespace
from telethon.tl.types import ReactionEmoji
from src.utils.data_processor import process_reactions


def test_malformed_counts_do_not_break_total():
    reactions = SimpleNamespace(results=[
        SimpleNamespace(count=n, reaction=ReactionEmoji("👍"))
        for n in ("3", None, "unknown", -2, 4)
    ])
    positive, _, _, _, total = process_reactions(reactions)
    assert total == 7
    assert sum(int(row.split()[-1]) for row in positive) == total
