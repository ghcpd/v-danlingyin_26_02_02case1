import asyncio
import time

import pytest

import panel as pn


pn.extension()


def _wait_for(predicate, timeout=5.0, interval=0.05):
    """Waits until predicate returns True or timeout expires."""
    start = time.time()
    while time.time() - start < timeout:
        if predicate():
            return True
        time.sleep(interval)
    return False


def _async_wait_for(predicate, timeout=5.0, interval=0.05):
    async def _wait():
        start = time.time()
        while time.time() - start < timeout:
            if predicate():
                return True
            await asyncio.sleep(interval)
        return False

    return _wait()


def test_chatmessage_update_accepts_value_alias():
    msg = pn.chat.ChatMessage(object="initial")

    # Act: update with a dict using the documented 'value' alias
    msg.update({"value": "updated"})

    assert msg.object == "updated"


def test_chatmessage_update_raises_when_value_and_object():
    msg = pn.chat.ChatMessage(object="initial")

    with pytest.raises(ValueError, match="Cannot set both 'value' and 'object'"):
        msg.update({"value": "v", "object": "o"})


def test_chatfeed_sync_generator_yields_value_alias():
    def echo(contents, user, instance):
        message = ""
        for char in contents:
            message += char
            yield {"value": message}

    chat_feed = pn.chat.ChatFeed(callback=echo, callback_exception="raise")

    chat_feed.send("Message", respond=True)

    assert _wait_for(lambda: len(chat_feed.objects) >= 2), "Response message was not added in time"
    assert chat_feed.objects[-1].object == "Message"


@pytest.mark.asyncio
async def test_chatfeed_async_generator_yields_value_alias():
    async def echo(contents, user, instance):
        message = ""
        for char in contents:
            message += char
            await asyncio.sleep(0)  # allow scheduling between yields
            yield {"value": message}

    chat_feed = pn.chat.ChatFeed(callback=echo, callback_exception="raise")

    chat_feed.send("Message", respond=True)

    assert await _async_wait_for(lambda: len(chat_feed.objects) >= 2), "Response message was not added in time"
    assert chat_feed.objects[-1].object == "Message"


def test_chatfeed_generator_value_object_error():
    def echo(contents, user, instance):
        yield {"value": "test", "object": "test2"}

    chat_feed = pn.chat.ChatFeed(callback=echo, callback_exception="raise")

    with pytest.raises(ValueError, match="Cannot set both 'value' and 'object'"):
        chat_feed.send("Message", respond=True)
