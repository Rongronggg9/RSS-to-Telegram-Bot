from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest


_USER_ID = 1301


async def _create_subscriptions(titles: tuple[str | None, ...]) -> list[int]:
    from src import db

    user = await db.User.create(id=_USER_ID, state=1)
    sub_ids = []
    for n, title in enumerate(titles, start=1):
        feed = await db.Feed.create(state=1, link=f"https://example.test/{n}", title=f"Feed {n}")
        sub_ids.append((await db.Sub.create(state=1, user=user, feed=feed, title=title)).id)
    return sub_ids


async def _import_opml(titles: dict[int, str]) -> AsyncMock:
    """
    Import an OPML file setting custom titles and return the message holding the result.
    """
    from src.command.opml import opml_import

    outlines = "".join(
        f'<outline type="rss" text="{title}" title="Feed {n}" xmlUrl="https://example.test/{n}"/>'
        for n, title in titles.items()
    )
    opml = f'<opml version="2.0"><head/><body>{outlines}</body></opml>'
    message = AsyncMock()
    message.edit.return_value = message
    event = SimpleNamespace(
        chat_id=_USER_ID,
        chat=SimpleNamespace(id=_USER_ID),
        is_private=True,
        is_group=False,
        get_reply_message=AsyncMock(return_value=None),
        download_media=AsyncMock(return_value=opml.encode()),
        reply=AsyncMock(return_value=message),
    )
    await opml_import.__wrapped__(event)
    return message


def _get_delete_titles_data(message: AsyncMock) -> str:
    buttons = message.edit.await_args.kwargs["buttons"]
    button = buttons[0][0]
    return button.data.decode()


@pytest.mark.sqlite
@pytest.mark.parametrize("position", (2, 3, 4))
async def test_deleting_imported_titles_spares_the_subscriptions_in_between(
    sqlite_state: None,
    position: int,
) -> None:
    ids = await _create_subscriptions(
        tuple("Mine" if n == position else None for n in range(1, 6))
    )

    message = await _import_opml({1: "Imported 1", 5: "Imported 5"})

    assert _get_delete_titles_data(message) == (
        f"del_subs_title={ids[0]}-{ids[0]}|{ids[4]}-{ids[4]}"
    )


@pytest.mark.sqlite
async def test_imported_titles_are_merged_into_one_range_if_no_other_title_is_in_between(
    sqlite_state: None,
) -> None:
    ids = await _create_subscriptions((None,) * 5)

    message = await _import_opml({1: "Imported 1", 5: "Imported 5"})

    assert _get_delete_titles_data(message) == f"del_subs_title={ids[0]}-{ids[4]}"
