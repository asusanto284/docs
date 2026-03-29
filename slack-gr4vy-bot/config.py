import os
from dataclasses import dataclass, field
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    slack_bot_token: str
    slack_app_token: str
    monitored_user_id: str
    monitored_channel_ids: list[str]
    approver_user_id: str
    anthropic_api_key: str
    anthropic_classifier_model: str
    anthropic_answer_model: str
    wpay_base_url: str
    scraper_timeout: int
    scraper_max_pages: int
    state_file_path: str


def load_config() -> Config:
    required = {
        "SLACK_BOT_TOKEN": os.getenv("SLACK_BOT_TOKEN"),
        "SLACK_APP_TOKEN": os.getenv("SLACK_APP_TOKEN"),
        "MONITORED_USER_ID": os.getenv("MONITORED_USER_ID"),
        "APPROVER_USER_ID": os.getenv("APPROVER_USER_ID"),
        "ANTHROPIC_API_KEY": os.getenv("ANTHROPIC_API_KEY"),
    }
    missing = [k for k, v in required.items() if not v]
    if missing:
        raise ValueError(f"Missing required environment variables: {', '.join(missing)}")

    channel_ids_raw = os.getenv("MONITORED_CHANNEL_IDS", "").strip()
    monitored_channel_ids = [c.strip() for c in channel_ids_raw.split(",") if c.strip()]

    return Config(
        slack_bot_token=required["SLACK_BOT_TOKEN"],
        slack_app_token=required["SLACK_APP_TOKEN"],
        monitored_user_id=required["MONITORED_USER_ID"],
        monitored_channel_ids=monitored_channel_ids,
        approver_user_id=required["APPROVER_USER_ID"],
        anthropic_api_key=required["ANTHROPIC_API_KEY"],
        anthropic_classifier_model=os.getenv(
            "ANTHROPIC_CLASSIFIER_MODEL", "claude-haiku-4-5-20251001"
        ),
        anthropic_answer_model=os.getenv(
            "ANTHROPIC_ANSWER_MODEL", "claude-sonnet-4-6"
        ),
        wpay_base_url=os.getenv("WPAY_BASE_URL", "https://integration.wpay.com.au"),
        scraper_timeout=int(os.getenv("SCRAPER_REQUEST_TIMEOUT", "15")),
        scraper_max_pages=int(os.getenv("SCRAPER_MAX_PAGES", "5")),
        state_file_path=os.getenv("STATE_FILE_PATH", "./state/pending.json"),
    )
