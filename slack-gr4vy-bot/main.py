import logging

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from config import load_config
from handlers.message_handler import register_message_handlers
from handlers.action_handler import register_action_handlers
from state.store import StateStore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

logger = logging.getLogger(__name__)


def main():
    config = load_config()
    state_store = StateStore(config.state_file_path)

    app = App(token=config.slack_bot_token)

    register_message_handlers(app, config, state_store)
    register_action_handlers(app, config, state_store)

    logger.info("Starting Slack Gr4vy Bot (Socket Mode)...")
    logger.info("Monitoring user: %s", config.monitored_user_id)
    logger.info(
        "Monitoring channels: %s",
        ", ".join(config.monitored_channel_ids) if config.monitored_channel_ids else "ALL",
    )

    handler = SocketModeHandler(app, config.slack_app_token)
    handler.start()


if __name__ == "__main__":
    main()
