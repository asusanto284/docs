import json
import logging

from config import Config
from slack.blocks import build_edit_modal
from slack import messenger
from state.store import StateStore

logger = logging.getLogger(__name__)


def register_action_handlers(app, config: Config, state_store: StateStore):

    @app.action("send_reply")
    def handle_send_reply(ack, body, client):
        ack()
        approval_id = body["actions"][0]["value"]
        pending = state_store.get(approval_id)

        dm_channel = body["container"]["channel_id"]
        dm_ts = body["container"]["message_ts"]

        if not pending:
            messenger.update_dm(client, dm_channel, dm_ts, "This reply has already been handled.")
            return

        try:
            messenger.post_thread_reply(client, pending.channel_id, pending.thread_ts, pending.answer)
            messenger.update_dm(
                client, dm_channel, dm_ts,
                f"Reply sent to <#{pending.channel_id}>."
            )
            state_store.delete(approval_id)
            logger.info("Reply sent for approval_id=%s", approval_id)
        except Exception as e:
            logger.error("Failed to send reply: %s", e)
            messenger.update_dm(
                client, dm_channel, dm_ts,
                f"Failed to send reply: {e}"
            )

    @app.action("edit_answer")
    def handle_edit_answer(ack, body, client):
        ack()
        approval_id = body["actions"][0]["value"]
        pending = state_store.get(approval_id)

        dm_channel = body["container"]["channel_id"]
        dm_ts = body["container"]["message_ts"]

        if not pending:
            messenger.update_dm(client, dm_channel, dm_ts, "This reply has already been handled.")
            return

        modal = build_edit_modal(
            approval_id=approval_id,
            current_answer=pending.answer,
            dm_channel=dm_channel,
            dm_ts=dm_ts,
        )
        try:
            client.views_open(trigger_id=body["trigger_id"], view=modal)
        except Exception as e:
            logger.error("Failed to open edit modal: %s", e)

    @app.view("edit_answer_modal")
    def handle_edit_modal_submit(ack, body, client, view):
        ack()
        try:
            meta = json.loads(view["private_metadata"])
        except (json.JSONDecodeError, KeyError):
            logger.error("Invalid private_metadata in edit modal")
            return

        approval_id = meta.get("approval_id")
        dm_channel = meta.get("dm_channel")
        dm_ts = meta.get("dm_ts")

        edited_answer = (
            view["state"]["values"]
            .get("answer_block", {})
            .get("answer_input", {})
            .get("value", "")
            .strip()
        )

        pending = state_store.get(approval_id)
        if not pending:
            return

        try:
            messenger.post_thread_reply(client, pending.channel_id, pending.thread_ts, edited_answer)
            if dm_channel and dm_ts:
                messenger.update_dm(
                    client, dm_channel, dm_ts,
                    f"Edited reply sent to <#{pending.channel_id}>."
                )
            state_store.delete(approval_id)
            logger.info("Edited reply sent for approval_id=%s", approval_id)
        except Exception as e:
            logger.error("Failed to send edited reply: %s", e)

    @app.action("dismiss")
    def handle_dismiss(ack, body, client):
        ack()
        approval_id = body["actions"][0]["value"]
        dm_channel = body["container"]["channel_id"]
        dm_ts = body["container"]["message_ts"]
        state_store.delete(approval_id)
        messenger.update_dm(client, dm_channel, dm_ts, "Dismissed.")
        logger.info("Dismissed approval_id=%s", approval_id)
