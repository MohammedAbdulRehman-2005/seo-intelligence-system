"""
app/core/scheduler.py

APScheduler integration for SEO Intelligence.
Wires up WaybackCollector, TrendsCollector, and SERPTracker
to run automatically on defined intervals.

Install if not present:
    pip install apscheduler

Mount in main.py:
    from app.core.scheduler import start_scheduler, shutdown_scheduler
    app.add_event_handler("startup",  start_scheduler)
    app.add_event_handler("shutdown", shutdown_scheduler)
"""

import logging
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger(__name__)

# Single shared scheduler instance
_scheduler = AsyncIOScheduler(timezone="Asia/Kolkata")


# ─────────────────────────────────────────────────────────────────────────────
# JOB 1 — Wayback Collector
# Runs daily at 02:00 IST. Checks last 30 days of snapshots for all competitors.
# Updates competitor_snapshots table. Flags burst activity and blind-spot breaks.
# ─────────────────────────────────────────────────────────────────────────────
async def job_wayback_collector():
    logger.info("[SCHEDULER] Running WaybackCollector...")
    try:
        from app.db.session import AsyncSessionLocal
        from app.services.wayback_collector import WaybackCollector

        collector = WaybackCollector()
        async with AsyncSessionLocal() as db:
            snapshots = await collector.check_all_competitors()
            saved = await collector.save_snapshots_to_db(snapshots, db)
            alerts = await collector.detect_update_alerts(db)

        logger.info(f"[SCHEDULER] Wayback: {saved} new snapshots saved.")
        if alerts:
            for alert in alerts:
                logger.warning(f"[SCHEDULER] BLIND SPOT ALERT: {alert}")
        if snapshots.get("alert_competitors"):
            logger.warning(f"[SCHEDULER] Burst alert competitors: {snapshots['alert_competitors']}")

    except Exception as e:
        logger.error(f"[SCHEDULER] WaybackCollector failed: {e}", exc_info=True)


# ─────────────────────────────────────────────────────────────────────────────
# JOB 2 — Trends Collector
# Runs every 6 hours. Fetches Google Trends for ts eamcet / tg eapcet.
# Updates trend_observations table. Detects March trigger.
# 6-hour interval respects pytrends rate limits.
# ─────────────────────────────────────────────────────────────────────────────
async def job_trends_collector():
    logger.info("[SCHEDULER] Running TrendsCollector...")
    try:
        from app.db.session import AsyncSessionLocal
        from app.services.trends_collector import TrendsCollector

        collector = TrendsCollector()

        # Collect last 12 months for full seasonality picture
        df = collector.collect_monthly_trends(timeframe="today 12-m")

        if df.empty:
            logger.warning("[SCHEDULER] TrendsCollector: empty dataframe, skipping DB save.")
            return

        async with AsyncSessionLocal() as db:
            upserted = await collector.save_to_db(df, db)

        logger.info(f"[SCHEDULER] Trends: {upserted} rows upserted.")

        # Also check March trigger status
        status = collector.get_march_trigger_status()
        if status.get("march_trigger_active"):
            logger.critical(f"[SCHEDULER] MARCH TRIGGER ACTIVE: {status}")

    except Exception as e:
        logger.error(f"[SCHEDULER] TrendsCollector failed: {e}", exc_info=True)


# ─────────────────────────────────────────────────────────────────────────────
# JOB 3 — SERP Tracker
# Runs daily at 03:00 IST. Seeds/refreshes SERP rankings for all tracked keywords.
# Updates serp_rankings table. Detects top-3 drops for tactical alerts.
# ─────────────────────────────────────────────────────────────────────────────
async def job_serp_tracker():
    logger.info("[SCHEDULER] Running SERPTracker...")
    try:
        from app.db.session import AsyncSessionLocal
        from app.services.serp_tracker import SERPTracker

        tracker = SERPTracker()

        async with AsyncSessionLocal() as db:
            inserted = await tracker.seed_rankings_to_db(db)
            logger.info(f"[SCHEDULER] SERP: {inserted} ranking rows inserted/updated.")

            # Check for top-3 drops on high-value keywords
            priority_keywords = [
                "ts eamcet",
                "ts eamcet result 2025",
                "tg eapcet cutoff 2025",
                "ts eamcet college predictor",
            ]
            for kw in priority_keywords:
                alert = await tracker.detect_ranking_changes(kw, db, days=7)
                if alert:
                    logger.warning(f"[SCHEDULER] SERP ALERT: {alert}")

    except Exception as e:
        logger.error(f"[SCHEDULER] SERPTracker failed: {e}", exc_info=True)


# ─────────────────────────────────────────────────────────────────────────────
# Startup / Shutdown
# ─────────────────────────────────────────────────────────────────────────────
async def start_scheduler():
    """Call this on FastAPI startup."""

    # Wayback — daily at 02:00 IST
    _scheduler.add_job(
        job_wayback_collector,
        trigger=CronTrigger(hour=2, minute=0, timezone="Asia/Kolkata"),
        id="wayback_collector",
        name="Wayback Competitor Snapshot Collector",
        replace_existing=True,
        misfire_grace_time=3600,  # allow 1hr late start
    )

    # Trends — every 6 hours (00:00, 06:00, 12:00, 18:00 IST)
    _scheduler.add_job(
        job_trends_collector,
        trigger=IntervalTrigger(hours=6, timezone="Asia/Kolkata"),
        id="trends_collector",
        name="Google Trends Collector",
        replace_existing=True,
        misfire_grace_time=1800,
    )

    # SERP — daily at 03:00 IST
    _scheduler.add_job(
        job_serp_tracker,
        trigger=CronTrigger(hour=3, minute=0, timezone="Asia/Kolkata"),
        id="serp_tracker",
        name="SERP Rankings Tracker",
        replace_existing=True,
        misfire_grace_time=3600,
    )

    _scheduler.start()
    logger.info("[SCHEDULER] Started. Jobs: wayback(02:00 IST daily), trends(every 6h), serp(03:00 IST daily)")

    # Run trends immediately on startup so dashboard has fresh data right away
    # (Wayback and SERP are skipped on startup to avoid slow boot)
    try:
        logger.info("[SCHEDULER] Running initial trends fetch on startup...")
        await job_trends_collector()
    except Exception as e:
        logger.warning(f"[SCHEDULER] Initial trends fetch failed (non-fatal): {e}")


async def shutdown_scheduler():
    """Call this on FastAPI shutdown."""
    if _scheduler.running:
        _scheduler.shutdown(wait=False)
        logger.info("[SCHEDULER] Stopped.")