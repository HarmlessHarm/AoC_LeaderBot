"""Tests for PollingManager task bookkeeping."""

import asyncio

import pytest

from aoc_bot.polling_manager import PollingManager


class FakeDB:
    """Returns a config for any lookup; the polling loop itself is stubbed."""

    async def get_config(self, chat_id, leaderboard_id, year):
        return (chat_id, leaderboard_id, year)


@pytest.fixture
def manager(monkeypatch):
    mgr = PollingManager(FakeDB(), "123:fake")

    async def fake_poll(self, config):
        await asyncio.Event().wait()  # run until cancelled

    monkeypatch.setattr(PollingManager, "_poll_leaderboard", fake_poll)
    return mgr


async def test_replacing_leaderboard_stops_old_task(manager):
    # Same sequence as /set_leaderboard wrong, then /set_leaderboard right.
    await manager.remove_chat("chat")
    await manager.add_leaderboard("chat", "111", 2026)
    wrong_task = manager.active_tasks[("chat", "111", 2026)]

    await manager.remove_chat("chat")
    await manager.add_leaderboard("chat", "222", 2026)
    await asyncio.sleep(0)

    assert list(manager.active_tasks) == [("chat", "222", 2026)]
    assert wrong_task.cancelled()
    await manager.stop()


async def test_remove_chat_only_touches_that_chat(manager):
    await manager.add_leaderboard("chat-a", "111", 2026)
    await manager.add_leaderboard("chat-b", "222", 2026)

    await manager.remove_chat("chat-a")

    assert list(manager.active_tasks) == [("chat-b", "222", 2026)]
    await manager.stop()


async def test_resetting_same_leaderboard_restarts_task(manager):
    # Re-running /set_leaderboard with a new cookie must restart the task,
    # not keep the old one (which holds the old cookie).
    await manager.add_leaderboard("chat", "111", 2026)
    old_task = manager.active_tasks[("chat", "111", 2026)]

    await manager.remove_chat("chat")
    await manager.add_leaderboard("chat", "111", 2026)

    assert manager.active_tasks[("chat", "111", 2026)] is not old_task
    await manager.stop()
