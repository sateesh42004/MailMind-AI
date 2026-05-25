import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from backend.utils.logger import setup_logger
from backend.utils.config import config
from backend.services.gmail import load_all_authenticated_services, fetch_unread_emails
from backend.services.ai import classify_and_summarize
from backend.services.telegram import send_telegram_notification
from backend.services.crud import email_exists, save_email, mark_email_notified

logger = setup_logger("scheduler")
scheduler = AsyncIOScheduler()

async def poll_and_process():
    """Main polling logic: Fetch -> Check DB -> Classify -> Save -> Notify for ALL accounts"""
    logger.info("🔄 Starting multi-account email poll cycle...")
    
    # Load all authenticated accounts
    services_map = await asyncio.to_thread(load_all_authenticated_services)
    
    if not services_map:
        logger.warning("No authenticated Gmail accounts found. Please run add_account.py.")
        return {"status": "error", "message": "No accounts authenticated."}
        
    total_fetched = 0
    total_processed = 0
    total_notified = 0
    
    # Process each account sequentially
    for receiver_email, service in services_map.items():
        logger.info(f"📬 Polling inbox for: {receiver_email}")
        
        # Fetch from Gmail (running sync function in thread to avoid blocking loop)
        emails = await asyncio.to_thread(fetch_unread_emails, service, receiver_email, 20)
        
        if not emails:
            logger.info(f"No new unread emails for {receiver_email}.")
            continue
            
        total_fetched += len(emails)
        
        for i, email_data in enumerate(emails):
            msg_id = email_data["message_id"]
            
            # 1. Check if already processed (duplicate prevention)
            if await email_exists(msg_id):
                logger.debug(f"Skipping duplicate email: {msg_id}")
                continue
                
            logger.info(f"🤖 Classifying: {email_data['subject'][:60]}")
            
            # 2. Classify with AI
            ai_result = await classify_and_summarize(
                sender=email_data["sender"],
                subject=email_data["subject"],
                body=email_data["body"]
            )
            
            # 3. Save to Database
            db_id = await save_email(email_data, ai_result)
            if not db_id:
                continue # Skipped due to race condition duplicate
                
            total_processed += 1
            
            # 4. Notify if important
            if ai_result.get("importance"):
                # Construct complete payload for telegram
                notify_payload = {**email_data, **ai_result}
                success = await send_telegram_notification(notify_payload)
                if success:
                    await mark_email_notified(db_id)
                    total_notified += 1
                    logger.info(f"📨 Notified Telegram: [{ai_result.get('category')}] {email_data['subject'][:40]}")
                    
            # 5. Rate Limiting for Gemini Free Tier
            # Delay between Gemini calls to avoid 429 Too Many Requests
            await asyncio.sleep(4.1)
            
    logger.info(f"✅ Multi-account poll complete. Fetched: {total_fetched}, Processed: {total_processed}, Notified: {total_notified}")
    return {"status": "success", "fetched": total_fetched, "processed": total_processed, "notified": total_notified}

def start_scheduler():
    scheduler.add_job(poll_and_process, "interval", minutes=config.POLL_INTERVAL_MINUTES, id="poll_emails")
    scheduler.start()
    logger.info(f"⏰ Scheduler started — polling every {config.POLL_INTERVAL_MINUTES} minutes.")
