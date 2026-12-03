"""Tests for deleting the /set_leaderboard message that carries the cookie."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

from telegram.error import BadRequest

from aoc_bot.command_handlers import delete_secret_command


def make_update(delete_side_effect=None):
    message = SimpleNamespace(delete=AsyncMock(side_effect=delete_side_effect))
    chat = SimpleNamespace(send_message=AsyncMock())
    return SimpleNamespace(effective_message=message, effective_chat=chat)


def make_handler():
    handler = AsyncMock()
    return handler, delete_secret_command(handler)


async def test_deletes_message_with_cookie_then_runs_handler():
    update = make_update()
    context = SimpleNamespace(args=["123456", "secretcookie"])
    handler, wrapped = make_handler()

    await wrapped(update, context)

    update.effective_message.delete.assert_awaited_once()
    update.effective_chat.send_message.assert_not_awaited()
    handler.assert_awaited_once_with(update, context)


async def test_leaves_message_without_cookie_alone():
    # Bare /set_leaderboard or just an ID: nothing secret, keep the usage flow.
    for args in ([], ["123456"]):
        update = make_update()
        context = SimpleNamespace(args=args)
        handler, wrapped = make_handler()

        await wrapped(update, context)

        update.effective_message.delete.assert_not_awaited()
        handler.assert_awaited_once()


async def test_warns_when_delete_not_allowed_and_still_runs_handler():
    update = make_update(delete_side_effect=BadRequest("Message can't be deleted"))
    context = SimpleNamespace(args=["123456", "secretcookie"])
    handler, wrapped = make_handler()

    await wrapped(update, context)

    warning = update.effective_chat.send_message.await_args.args[0]
    assert "couldn't delete" in warning
    assert "secretcookie" not in warning
    handler.assert_awaited_once()
