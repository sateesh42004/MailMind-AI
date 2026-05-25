"""
scheduler.py — Background email polling loop using APScheduler.

Runs every POLL_INTERVAL_MINUTES minutes:
1. Fetch unread emails from Gmail
2. Skip already-processed emails
3. Classify + summarize with Gemini
4. Save to SQLite
5. Send Telegram notification if important
"""
import logging
from datetime import datetime, timezone

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from ai_service import classify_and_summarize
from config import MAX_EMAILS_PER_POLL, POLL_INTERVAL_MINUTES
from database import ProcessedEmail, is_email_processed, save_email
from gmail_service import fetch_unread_emails
from notifier import send_telegram_notification

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="UTC")

# Track last poll result for the API
_last_poll_stats = {
    "last_run": None,
    "emails_fetched": 0,
    "emails_processed": 0,
    "emails_notified": 0,
    "status": "idle",
    "error": None,
}


def poll_and_process() -> dict:
    """
    Main pipeline: Gmail → AI → DB → Telegram.
    Returns a stats dict describing what happened.
    """
    global _last_poll_stats

    logger.info("🔄 Starting email poll cycle...")
    _last_poll_stats["status"] = "running"
    _last_poll_stats["error"] = None
    stats = {"emails_fetched": 0, "emails_processed": 0, "emails_notified": 0}

    try:
        # Step 1: Fetch unread emails
        raw_emails = fetch_unread_emails(max_results=MAX_EMAILS_PER_POLL)
        stats["emails_fetched"] = len(raw_emails)

        for email_data in raw_emails:
            gmail_id = email_data["id"]

            # Step 2: Skip already processed emails
            if is_email_processed(gmail_id):
                logger.debug(f"Already processed: {email_data['subject']}")
                continue

            # Step 3: AI classify + summarize
            logger.info(f"🤖 Classifying: {email_data['subject'][:60]}")
            ai_result = classify_and_summarize(
                sender=email_data["sender"],
                sender_email=email_data["sender_email"],
                subject=email_data["subject"],
                body=email_data["body"],
            )

            # Step 4: Save to database
            processed = ProcessedEmail(
                gmail_message_id=gmail_id,
                sender=email_data["sender"],
                sender_email=email_data["sender_email"],
                subject=email_data["subject"],
                received_at=email_data["received_at"],
                category=ai_result["category"],
                summary=ai_result["summary"],
                is_important=ai_result["is_important"],
                raw_snippet=email_data["snippet"],
                notified=False,
            )

            # Step 5: Send Telegram notification if important
            notified = False
            if ai_result["is_important"]:
                notified = send_telegram_notification(email_data, ai_result)
                if notified:
                    stats["emails_notified"] += 1
                    logger.info(f"📨 Notified: [{ai_result['category']}] {email_data['subject'][:60]}")
                else:
                    logger.warning(f"Notification failed for: {email_data['subject'][:60]}")

            processed.notified = notified
            save_email(processed)
            stats["emails_processed"] += 1

        logger.info(
            f"✅ Poll complete — "
            f"Fetched: {stats['emails_fetched']}, "
            f"Processed: {stats['emails_processed']}, "
            f"Notified: {stats['emails_notified']}"
        )

    except Exception as e:
        logger.error(f"❌ Poll cycle failed: {e}", exc_info=True)
        stats["error"] = str(e)
        _last_poll_stats["status"] = "error"
        _last_poll_stats["error"] = str(e)
    else:
        _last_poll_stats["status"] = "idle"

    _last_poll_stats.update({
        "last_run": datetime.now(timezone.utc).isoformat(),
        **stats,
    })
    return stats


def get_poll_stats() -> dict:
    """Return stats from the last poll cycle."""
    return _last_poll_stats.copy()


def start_scheduler():
    """Start the background polling scheduler."""
    scheduler.add_job(
        poll_and_process,
        trigger=IntervalTrigger(minutes=POLL_INTERVAL_MINUTES),
        id="email_poll",
        name="Email Poll & Process",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(f"⏰ Scheduler started — polling every {POLL_INTERVAL_MINUTES} minutes.")


def stop_scheduler():
    """Gracefully stop the scheduler."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped.")
