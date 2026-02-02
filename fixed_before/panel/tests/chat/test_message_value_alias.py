import asyncio
import inspect

import pytest

import panel as pn
from panel.chat import ChatMessage


@pytest.fixture(scope="module", autouse=True)
def _extension():
    # Initialize Panel extension once for all tests
    pn.extension()


def _maybe_await(result):
    if inspect.isawaitable(result):
        return asyncio.get_event_loop().run_until_complete(result)
    return result


def test_chat_message_update_accepts_value_alias():
    msg = ChatMessage(object="initial", user="user")
    msg.update({"value": "updated"})
    assert msg.object == "updated"


def test_chat_message_update_value_and_object_conflict():
    msg = ChatMessage(object="initial", user="user")
    with pytest.raises(ValueError, match="Cannot set both 'value' and 'object'"):
        msg.update({"value": "a", "object": "b"})


def test_chat_feed_generator_dict_value():
    def echo(contents, user, instance):
        message = ""
        for char in contents:
            message += char
            yield {"value": message}

    chat_feed = pn.chat.ChatFeed(callback=echo)
    _maybe_await(chat_feed.send("Message", respond=True))

    # The last object should reflect the final yielded value aliasing to object
    assert chat_feed.objects[-1].object == "Message"


@pytest.mark.asyncio
async def test_chat_feed_async_generator_dict_value():
    async def echo(contents, user, instance):
        message = ""
        for char in contents:
            message += char
            await asyncio.sleep(0)  # allow scheduling
            yield {"value": message}

    chat_feed = pn.chat.ChatFeed(callback=echo)
    result = chat_feed.send("Message", respond=True)
    if inspect.isawaitable(result):
        await result
    # allow async generator to flush
    await asyncio.sleep(0)

    assert chat_feed.objects[-1].object == "Message"


def test_chat_feed_generator_dict_value_and_object_error():
    def echo(contents, user, instance):
        yield {"value": "test", "object": "test2"}

    chat_feed = pn.chat.ChatFeed(callback=echo)
    with pytest.raises(ValueError, match="Cannot set both 'value' and 'object'"):
        _maybe_await(chat_feed.send("Message", respond=True))
