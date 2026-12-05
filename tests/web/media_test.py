from __future__ import annotations

from io import BytesIO

import pytest
from PIL import Image

from tests.support.http import LocalFeedServer


_TELEGRAM_USER_AGENT = "TelegramBot (like TwitterBot)"


def _png(width: int, height: int) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", (width, height)).save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.mark.unit
def test_media_headers_follow_media_user_agent() -> None:
    from src import env
    from src.web import media

    assert media.MEDIA_HEADERS == {"User-Agent": env.MEDIA_USER_AGENT}


@pytest.mark.http
async def test_medium_info_is_probed_with_media_user_agent(
    local_feed_server: LocalFeedServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src import env
    from src.web import get, get_medium_info, media

    monkeypatch.setattr(media, "MEDIA_HEADERS", {"User-Agent": _TELEGRAM_USER_AGENT})
    body = _png(64, 48)
    local_feed_server.enqueue(headers={"Content-Type": "image/png"}, body=body)
    local_feed_server.enqueue(body=b"not a medium")
    base_url = f"http://127.0.0.1:{local_feed_server.port}"

    medium_info = await get_medium_info(f"{base_url}/probed-with-media-user-agent.png")
    await get(f"{base_url}/page", timeout=1)

    assert medium_info == (len(body), 64, 48, "image/png")
    assert [
        (request.path_qs, request.headers["User-Agent"])
        for request in local_feed_server.requests
    ] == [
        ("/probed-with-media-user-agent.png", _TELEGRAM_USER_AGENT),
        ("/page", env.USER_AGENT),
    ]
