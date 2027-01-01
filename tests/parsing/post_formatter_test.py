from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from src.parsing.post_formatter import PostFormatter

_TITLE = 'Entry Title'
_LINK = 'https://example.test/entry'
_LINKED_TITLE = f'<a href="{_LINK}">{_TITLE}</a>'

_RSSTT = 0
_FLOWERSS = 1
_COMPLETELY_DISABLE_VIA = -2
_LINK_AS_POST_TITLE_VIA = -3


async def _render(formatter: PostFormatter, *, style: int, display_via: int, display_title_underline: int) -> str:
    formatted = await formatter.get_formatted_post(
        send_mode=2,  # force message, no Telegraph
        display_author=-1,
        display_via=display_via,
        display_title=1,
        display_title_underline=display_title_underline,
        style=style,
    )
    assert formatted is not None
    return formatted[0]


@pytest.mark.unit
@pytest.mark.parametrize(('style', 'display_via', 'title_html'), [
    pytest.param(_RSSTT, _COMPLETELY_DISABLE_VIA, _TITLE, id='rsstt'),
    pytest.param(_RSSTT, _LINK_AS_POST_TITLE_VIA, _LINKED_TITLE, id='rsstt-title-as-link'),
    pytest.param(_FLOWERSS, _COMPLETELY_DISABLE_VIA, _TITLE, id='flowerss'),
    pytest.param(_FLOWERSS, _LINK_AS_POST_TITLE_VIA, _LINKED_TITLE, id='flowerss-title-as-link'),
])
async def test_display_title_underline(style: int, display_via: int, title_html: str) -> None:
    from src.parsing.post_formatter import PostFormatter

    formatter = PostFormatter(html='<p>Body marker</p>', title=_TITLE, feed_title='Fixture Feed', link=_LINK)
    underlined = f'<b><u>{title_html}</u></b>\n\nBody marker'
    not_underlined = f'<b>{title_html}</b>\n\nBody marker'

    # reuse the formatter so that a post cached for one value is never returned for the other
    for display_title_underline, expected in ((1, underlined), (-1, not_underlined), (1, underlined)):
        assert await _render(
            formatter,
            style=style,
            display_via=display_via,
            display_title_underline=display_title_underline,
        ) == expected
