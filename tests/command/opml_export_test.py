from __future__ import annotations

from xml.etree import ElementTree

import listparser
import pytest

from tests.support.models import create_active_subscription


@pytest.mark.sqlite
async def test_opml_export_keeps_titles_separate_for_users_sharing_a_feed(sqlite_state: None) -> None:
    from src import db
    from src.command.inner.sub import export_opml

    user, feed, sub = await create_active_subscription(
        link="https://example.test/feed?lang=en&format=rss",
        title="News & Updates",
    )
    sub.title = 'Daily <news> & "café"'
    sub.description = 'Source <A> & "café"'
    await sub.save()
    other = await db.User.create(id=102, state=1)
    await db.Sub.create(user=other, feed=feed, state=1)

    for owner, expected_text in ((user, sub.title), (other, feed.title)):
        exported = await export_opml(owner.id)
        assert exported is not None
        (outline,) = listparser.parse(exported).feeds
        assert outline.url == feed.link
        assert outline.title_orig == feed.title
        assert outline.text == expected_text
        (item,) = ElementTree.fromstring(exported).findall("body/outline")
        assert item.get("description") == (sub.description if owner == user else None)


@pytest.mark.sqlite
async def test_opml_export_returns_none_for_user_without_subscriptions(sqlite_state: None) -> None:
    from src import db
    from src.command.inner.sub import export_opml

    await create_active_subscription()
    empty = await db.User.create(id=102, state=1)

    assert await export_opml(empty.id) is None
