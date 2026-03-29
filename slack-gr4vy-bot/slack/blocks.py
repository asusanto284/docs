"""Block Kit builders for the approval DM and edit modal."""

import json


def build_approval_blocks(
    approval_id: str,
    question: str,
    answer: str,
    sources: list[str],
    channel_id: str,
    is_best_effort: bool = False,
) -> list[dict]:
    blocks: list[dict] = []

    blocks.append({
        "type": "header",
        "text": {"type": "plain_text", "text": "Gr4vy Question Detected"},
    })

    if is_best_effort:
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "⚠️ *Limited documentation found* — answer may be incomplete.",
            },
        })

    blocks.append({
        "type": "section",
        "text": {
            "type": "mrkdwn",
            "text": f"*Channel:* <#{channel_id}>\n*Question:*\n>{question[:300]}",
        },
    })

    blocks.append({"type": "divider"})

    # Split answer into chunks of max 2900 chars (Block Kit limit is 3000)
    answer_chunks = _chunk_text(answer, 2900)
    for i, chunk in enumerate(answer_chunks):
        label = "*Suggested Reply:*\n" if i == 0 else ""
        blocks.append({
            "type": "section",
            "text": {"type": "mrkdwn", "text": f"{label}{chunk}"},
        })

    if sources:
        source_links = " | ".join(
            f"<{url}|{url.rstrip('/').split('/')[-1] or 'link'}>" for url in sources[:3]
        )
        blocks.append({
            "type": "context",
            "elements": [{"type": "mrkdwn", "text": f"Sources: {source_links}"}],
        })

    blocks.append({"type": "divider"})

    blocks.append({
        "type": "actions",
        "elements": [
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "Send Reply"},
                "style": "primary",
                "action_id": "send_reply",
                "value": approval_id,
                "confirm": {
                    "title": {"type": "plain_text", "text": "Send this reply?"},
                    "text": {
                        "type": "mrkdwn",
                        "text": "This will post the answer as a thread reply in the original channel.",
                    },
                    "confirm": {"type": "plain_text", "text": "Send"},
                    "deny": {"type": "plain_text", "text": "Cancel"},
                },
            },
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "Edit"},
                "action_id": "edit_answer",
                "value": approval_id,
            },
            {
                "type": "button",
                "text": {"type": "plain_text", "text": "Dismiss"},
                "style": "danger",
                "action_id": "dismiss",
                "value": approval_id,
            },
        ],
    })

    return blocks


def build_edit_modal(
    approval_id: str,
    current_answer: str,
    dm_channel: str,
    dm_ts: str,
) -> dict:
    private_metadata = json.dumps({
        "approval_id": approval_id,
        "dm_channel": dm_channel,
        "dm_ts": dm_ts,
    })
    return {
        "type": "modal",
        "callback_id": "edit_answer_modal",
        "private_metadata": private_metadata,
        "title": {"type": "plain_text", "text": "Edit Reply"},
        "submit": {"type": "plain_text", "text": "Send"},
        "close": {"type": "plain_text", "text": "Cancel"},
        "blocks": [
            {
                "type": "input",
                "block_id": "answer_block",
                "element": {
                    "type": "plain_text_input",
                    "action_id": "answer_input",
                    "multiline": True,
                    "initial_value": current_answer[:3000],
                },
                "label": {"type": "plain_text", "text": "Reply text"},
            }
        ],
    }


def _chunk_text(text: str, chunk_size: int) -> list[str]:
    chunks = []
    while text:
        chunks.append(text[:chunk_size])
        text = text[chunk_size:]
    return chunks or [""]
