from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from tests.support.models import create_active_subscription


async def _set_description(chat_id: int, sub_id: int, note: str = "") -> AsyncMock:
    from src.command.customization import cmd_set_description

    event = SimpleNamespace(
        chat_id=chat_id,
        chat=SimpleNamespace(id=chat_id),
        is_private=True,
        raw_text=f"/set_description {sub_id}" + (f" {note}" if note else ""),
        respond=AsyncMock(),
    )
    await cmd_set_description.__wrapped__(event, lang="en")
    event.respond.assert_awaited_once()
    return event.respond


@pytest.mark.sqlite
@pytest.mark.parametrize("clear_text", ["", "  \n "])
async def test_set_and_clear_subscription_description(sqlite_state: None, clear_text: str) -> None:
    from src.i18n import i18n

    user, _feed, sub = await create_active_subscription()
    response = await _set_description(user.id, sub.id, "  my weekly reading  ")
    await sub.refresh_from_db()
    assert sub.description == "my weekly reading"
    assert response.await_args.args[0].startswith(i18n["en"]["set_description_success"] + "\n")
    assert response.await_args.args[0].count("my weekly reading") == 1
    assert response.await_args.kwargs["buttons"][0].data == f"set={sub.id}".encode()

    response = await _set_description(user.id, sub.id, clear_text)
    await sub.refresh_from_db()
    assert sub.description is None
    assert response.await_args.args[0].startswith(i18n["en"]["set_description_success_cleared"])
    assert "my weekly reading" not in response.await_args.args[0]


@pytest.mark.sqlite
async def test_cannot_edit_another_chats_description(sqlite_state: None) -> None:
    from src import db
    from src.i18n import i18n

    _owner, feed, sub = await create_active_subscription()
    other = await db.User.create(id=102, state=1)
    other_sub = await db.Sub.create(user=other, feed=feed, state=1)
    response = await _set_description(other.id, sub.id, "unrelated")
    await sub.refresh_from_db()
    await other_sub.refresh_from_db()
    assert sub.description is None
    assert other_sub.description is None
    assert response.await_args.args[0] == i18n["en"]["permission_denied_no_direct_use"] % "/set"


@pytest.mark.sqlite
async def test_description_limit_is_applied_after_trimming(sqlite_state: None) -> None:
    from src.i18n import i18n

    user, _feed, sub = await create_active_subscription()
    limit = "字" * 256
    await _set_description(user.id, sub.id, f" {limit} ")
    response = await _set_description(user.id, sub.id, limit + "x")
    await sub.refresh_from_db()
    assert sub.description == limit
    assert response.await_args.args[0] == i18n["en"]["cmd_set_description_usage_prompt_html"]
    assert limit not in response.await_args.args[0]
