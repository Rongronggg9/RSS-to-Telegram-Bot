from __future__ import annotations

from io import BytesIO

import pytest
from PIL import Image as PILImage
from telethon.errors import PhotoInvalidDimensionsError
from telethon.tl.types import InputMediaDocumentExternal, InputMediaPhotoExternal, MessageMediaDocument

from tests.support.http import LocalFeedServer
from tests.support.telegram import RecordingTelegram


_TELEGRAM_USER_AGENT = "TelegramBot (like TwitterBot)"


@pytest.mark.telegram
async def test_image_media_fallback_chain_preserves_text_delivery_contract(
    recording_telegram: RecordingTelegram,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src import env
    from src.parsing.post import Post

    monkeypatch.setattr(env, "LAZY_MEDIA_VALIDATION", True)
    recording_telegram.enqueue_request_outcome(PhotoInvalidDimensionsError(None))
    recording_telegram.enqueue_request_outcome(PhotoInvalidDimensionsError(None))
    post = Post(
        html=(
            '<p>Text that must survive media fallback.</p>'
            '<img src="https://images.example.test/photo.jpg">'
        ),
        title="Fallback entry",
        feed_title="Fixture Feed",
        link="https://example.test/fallback-entry",
        feed_link="https://example.test/feed",
    )

    await post.send_formatted_post(
        user_id=101,
        send_mode=2,
        display_title=1,
        display_via=-2,
    )

    uploaded_media = [request.media for request in recording_telegram.requests]
    assert [type(media) for media in uploaded_media] == [
        InputMediaPhotoExternal,
        InputMediaPhotoExternal,
        InputMediaDocumentExternal,
    ]
    assert len(recording_telegram.messages) == 1
    delivered = recording_telegram.messages[0]
    assert delivered.message == "Fallback entry\n\nText that must survive media fallback."
    assert isinstance(delivered.kwargs["file"], MessageMediaDocument)


@pytest.mark.http
async def test_image_validation_probes_with_media_user_agent(
    local_feed_server: LocalFeedServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src.parsing.medium import Image
    from src.web import media

    monkeypatch.setattr(media, "MEDIA_HEADERS", {"User-Agent": _TELEGRAM_USER_AGENT})
    buffer = BytesIO()
    PILImage.new("RGB", (640, 480)).save(buffer, format="JPEG")
    local_feed_server.enqueue(headers={"Content-Type": "image/jpeg"}, body=buffer.getvalue())
    url = f"http://127.0.0.1:{local_feed_server.port}/validated-with-media-user-agent.jpg"
    image = Image(url)

    assert await image.validate()

    assert image.chosen_url == url
    assert (image.width, image.height, image.content_type) == (640, 480, "image/jpeg")
    assert [
        (request.path_qs, request.headers["User-Agent"])
        for request in local_feed_server.requests
    ] == [("/validated-with-media-user-agent.jpg", _TELEGRAM_USER_AGENT)]


@pytest.mark.http
async def test_relay_warm_up_uses_media_user_agent(
    local_feed_server: LocalFeedServer,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from src import env
    from src.parsing import medium

    relay = f"http://127.0.0.1:{local_feed_server.port}/relay/"
    monkeypatch.setattr(env, "IMG_RELAY_SERVER", relay)
    monkeypatch.setattr(medium, "MEDIA_HEADERS", {"User-Agent": _TELEGRAM_USER_AGENT})
    local_feed_server.enqueue()
    video = medium.Video("https://media.example.test/clip.mp4")

    assert await video.change_server()

    assert video.chosen_url == f"{relay}https://media.example.test/clip.mp4"
    assert [
        (request.path_qs, request.headers["User-Agent"])
        for request in local_feed_server.requests
    ] == [("/relay/https://media.example.test/clip.mp4", _TELEGRAM_USER_AGENT)]
