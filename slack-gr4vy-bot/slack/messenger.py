"""Thin wrapper around Slack client calls for sending and updating messages."""

import logging

logger = logging.getLogger(__name__)


def open_dm(client, user_id: str) -> str | None:
    """Open a DM channel with a user and return the channel ID."""
    try:
        resp = client.conversations_open(users=user_id)
        return resp["channel"]["id"]
    except Exception as e:
        logger.error("Failed to open DM with %s: %s", user_id, e)
        return None


def send_dm_blocks(client, user_id: str, blocks: list[dict], fallback_text: str) -> dict | None:
    """Send a Block Kit DM to a user. Returns the response (contains channel + ts)."""
    dm_channel = open_dm(client, user_id)
    if not dm_channel:
        return None
    try:
        return client.chat_postMessage(
            channel=dm_channel,
            text=fallback_text,
            blocks=blocks,
            unfurl_links=False,
        )
    except Exception as e:
        logger.error("Failed to send DM: %s", e)
        return None


def update_dm(client, channel: str, ts: str, text: str):
    """Replace a DM message with plain text (removes Block Kit blocks)."""
    try:
        client.chat_update(channel=channel, ts=ts, text=text, blocks=[])
    except Exception as e:
        logger.error("Failed to update DM: %s", e)


def post_thread_reply(client, channel_id: str, thread_ts: str, text: str):
    """Post a reply into a thread in the given channel."""
    try:
        client.chat_postMessage(
            channel=channel_id,
            thread_ts=thread_ts,
            text=text,
            unfurl_links=False,
        )
    except Exception as e:
        logger.error("Failed to post thread reply: %s", e)
        raise
