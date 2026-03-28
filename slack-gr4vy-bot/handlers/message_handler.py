import logging

from config import Config
from services.classifier import Classifier
from services.scraper import Scraper
from services.answer_generator import AnswerGenerator
from slack.blocks import build_approval_blocks
from slack import messenger
from state.store import StateStore

logger = logging.getLogger(__name__)

# Classifier confidence threshold — messages below this are ignored
_CONFIDENCE_THRESHOLD = 0.6


def register_message_handlers(app, config: Config, state_store: StateStore):
    classifier = Classifier(config.anthropic_api_key, config.anthropic_classifier_model)
    scraper = Scraper(config.wpay_base_url, config.scraper_timeout, config.scraper_max_pages)
    answer_gen = AnswerGenerator(config.anthropic_api_key, config.anthropic_answer_model)

    def _process(event, client):
        channel_id = event.get("channel", "")
        text = event.get("text", "")
        ts = event.get("ts", "")
        # If the message is in a thread, reply to that thread; otherwise start one
        thread_ts = event.get("thread_ts") or ts

        # Channel filter (empty list = all channels)
        if config.monitored_channel_ids and channel_id not in config.monitored_channel_ids:
            return

        # Must mention the monitored user
        if f"<@{config.monitored_user_id}>" not in text:
            return

        logger.info("Mention detected in channel %s, classifying...", channel_id)
        classification = classifier.classify(text)

        if not classification.is_gr4vy_question or classification.confidence < _CONFIDENCE_THRESHOLD:
            logger.info(
                "Not a Gr4vy question (confidence=%.2f, reason=%s)",
                classification.confidence,
                classification.reason,
            )
            return

        logger.info("Gr4vy question confirmed. Scraping docs for: %s", classification.search_query)
        scrape_result = scraper.search(classification.search_query or text)

        logger.info(
            "Scraped %d page(s) via strategy=%s, is_best_effort=%s",
            len(scrape_result.pages),
            scrape_result.strategy_used,
            scrape_result.is_best_effort,
        )

        answer = answer_gen.generate(
            original_question=text,
            scraped_pages=scrape_result.pages,
            is_best_effort=scrape_result.is_best_effort,
        )

        approval_id = state_store.create(
            channel_id=channel_id,
            thread_ts=thread_ts,
            original_ts=ts,
            question=text,
            answer=answer.text,
            sources=scrape_result.source_urls,
            is_best_effort=scrape_result.is_best_effort,
        )

        blocks = build_approval_blocks(
            approval_id=approval_id,
            question=text,
            answer=answer.text,
            sources=scrape_result.source_urls,
            channel_id=channel_id,
            is_best_effort=scrape_result.is_best_effort,
        )

        resp = messenger.send_dm_blocks(
            client=client,
            user_id=config.approver_user_id,
            blocks=blocks,
            fallback_text="New Gr4vy question awaiting your review.",
        )
        if resp:
            logger.info("Approval DM sent (approval_id=%s)", approval_id)
        else:
            logger.error("Failed to send approval DM for approval_id=%s", approval_id)

    # Use lazy listener so the 3-second Slack ack window is not violated.
    # The ack callable returns immediately; _process runs in a background thread.
    @app.event("message")
    def handle_message(event, client, logger):
        # Skip bot messages, edits, deletions, and other subtypes
        if event.get("subtype") or event.get("bot_id"):
            return
        try:
            _process(event, client)
        except Exception as exc:
            logger.error("Unhandled error in message handler: %s", exc, exc_info=True)
