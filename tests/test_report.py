from types import SimpleNamespace
from telethon.tl.types import ReactionEmoji
from src.utils import data_processor as processor


def test_paid_is_already_in_reactions(monkeypatch):
    class Paid:
        pass

    monkeypatch.setattr(processor, "ReactionPaid", Paid)
    raw = SimpleNamespace(
        results=[
            SimpleNamespace(reaction=ReactionEmoji("👍"), count=6),
            SimpleNamespace(reaction=Paid(), count=2),
        ]
    )
    *_, paid, total = processor.process_reactions(raw)
    assert total == 8 and paid == ["2"]
    assert processor.calculate_engagement_rate(100, total, 1, 1, 2) == 10


def post(views, reactions, comments, forwards, paid):
    return {
        "Просмотры": views,
        "Реакции": reactions,
        "Комменты": comments,
        "Пересылки": forwards,
        "Платные": str(paid),
        "ER%": processor.calculate_engagement_rate(
            views, reactions, comments, forwards, paid
        ),
    }


def test_two_report_rows():
    rows = [post(100, 8, 1, 1, 2), post(900, 12, 3, 3, 0), post(0, 2, 0, 0, 0)]
    assert [r["ER%"] for r in rows] == [10, 2, None]
    summary = processor.calculate_summary_stats(rows)
    assert summary["ER%"] == 2.8 and summary["Реакции"] == 22
    assert processor.calculate_average_stats(rows)["ER%"] == 6


def test_no_views():
    rows = [post(0, 1, 2, 3, 0)]
    assert processor.calculate_summary_stats(rows)["ER%"] is None
    assert processor.calculate_average_stats(rows)["ER%"] is None
