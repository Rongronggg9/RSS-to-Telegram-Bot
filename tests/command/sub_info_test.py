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


@pytest.mark.sqlite
async def test_subscription_description_is_plain_text_and_can_be_edited_remotely(sqlite_state: None) -> None:
    from telethon.extensions import html as telegram_html

    from src.command.inner.customization import get_customization_buttons, get_sub_info

    user, _feed, sub = await create_active_subscription(user_id=-1001234567890)
    sub.description = "<b>Team</b> & notes"
    text, _ = telegram_html.parse(await get_sub_info(sub, lang="en"))
    assert sub.description in text

    for tail, target in (("", ""), ("%+1234567890", f"{user.id} ")):
        buttons = await get_customization_buttons(sub, lang="en", tail=tail)
        queries = [getattr(b, "query", "") for row in buttons for b in row]
        assert f"/set_description {target}{sub.id} " in queries
