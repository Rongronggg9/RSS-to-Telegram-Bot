from __future__ import annotations

import pytest

from tests.support.models import create_active_subscription


@pytest.mark.sqlite
@pytest.mark.parametrize(
    ("own_limit", "default_limit", "expected"),
    [
        (512, 1024, "512"),
        (-100, 1024, "↩️1024"),
    ],
)
async def test_length_limit_button_shows_the_effective_limit(
    sqlite_state: None,
    own_limit: int,
    default_limit: int,
    expected: str,
) -> None:
    from src.command.inner.customization import get_customization_buttons
    from src.i18n import i18n

    user, _feed, subscription = await create_active_subscription()
    user.length_limit = default_limit
    subscription.length_limit = own_limit
    subscription.user = user

    buttons = await get_customization_buttons(subscription, lang="en")

    texts = [button.text for row in buttons for button in row]
    assert f"{i18n['en']['length_limit']}: {expected}" in texts
