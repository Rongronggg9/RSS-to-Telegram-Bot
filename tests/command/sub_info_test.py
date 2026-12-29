from __future__ import annotations

import pytest

from tests.support.models import create_active_subscription


@pytest.mark.sqlite
async def test_sub_info_keeps_titles_and_url_as_plain_text(
    sqlite_state: None,
) -> None:
    from telethon.extensions import html as telegram_html

    from src.command.inner.customization import get_sub_info

    link = "https://example.test/feed?lang=en&region=us"
    _user, _feed, subscription = await create_active_subscription(link=link, title="Vec<T> weekly")
    subscription.title = "<antirez> &amp; friends"

    text, _ = telegram_html.parse(await get_sub_info(subscription, lang="en"))

    assert "Vec<T> weekly" in text
    assert "<antirez> &amp; friends" in text
    assert link in text
