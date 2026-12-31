"""What the budget gates read as the day's spend (``worker._today_spend``).

The day's spend is the ``ai_runs`` of the day plus the ``ai_batches``
ingested that day (plan ``four-debts-before-the-big-jobs`` M1). The first
four tests never commit: each reads the spend, inserts, reads it again in
the same transaction and rolls back, so rows other tests left behind do
not matter.
"""

from __future__ import annotations

import uuid
from contextlib import contextmanager

import pytest

from docket.ai import worker
from docket.db import db


@contextmanager
def _rolled_back():
    with db() as conn:
        try:
            yield conn
        finally:
            conn.rollback()


def _insert_batch(conn, *, cost, ingested="NOW()") -> int:
    """Insert one ended batch; ``ingested`` is a SQL expression."""
    with conn.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO ai_batches
                (anthropic_batch_id, stage, wave, item_count, status,
                 cost_usd, ingested_at)
            VALUES (%s, 'stage2', 'test', 1, 'ended', %s, {ingested})
            RETURNING id
            """,
            (f"test_today_spend_{uuid.uuid4().hex}", cost),
        )
        return cur.fetchone()[0]


def test_a_batch_ingested_today_is_in_the_days_spend():
    with _rolled_back() as conn:
        before = worker._today_spend(conn)
        _insert_batch(conn, cost=1.2345)
        assert worker._today_spend(conn) - before == pytest.approx(1.2345)


def test_a_run_today_is_still_in_the_days_spend():
    with _rolled_back() as conn:
        before = worker._today_spend(conn)
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO ai_runs (started_at, stage, model, cost_usd)
                VALUES (NOW(), 'items', 'test', 0.5)
                """
            )
        assert worker._today_spend(conn) - before == pytest.approx(0.5)


def test_a_batch_ingested_on_an_earlier_day_is_not_in_the_days_spend():
    with _rolled_back() as conn:
        before = worker._today_spend(conn)
        # Two days, to stay clear of the boundary in any session time zone.
        _insert_batch(conn, cost=1.2345, ingested="NOW() - INTERVAL '2 days'")
        assert worker._today_spend(conn) - before == pytest.approx(0.0)


def test_a_batch_without_a_cost_adds_nothing():
    with _rolled_back() as conn:
        before = worker._today_spend(conn)
        _insert_batch(conn, cost=None, ingested="NULL")
        _insert_batch(conn, cost=None)
        after = worker._today_spend(conn)
        assert isinstance(after, float)
        assert after - before == pytest.approx(0.0)


def test_run_once_refuses_when_a_batch_spent_the_budget():
    with db() as conn:
        batch_id = _insert_batch(conn, cost=worker.AI_DAILY_BUDGET_USD + 1)
    try:
        with pytest.raises(worker.BudgetExceededError):
            worker.run_once(stage="items", limit=1)
    finally:
        with db() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM ai_batches WHERE id = %s", (batch_id,))
