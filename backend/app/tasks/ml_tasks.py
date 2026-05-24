import os
import asyncio
import logging
from datetime import date, timedelta
from contextlib import contextmanager

from celery import Celery
from celery.schedules import crontab
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

celery_app = Celery(
    "seo_ml_tasks",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend
)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='Asia/Kolkata',
    enable_utc=True,
    result_expires=3600,
    broker_connection_retry_on_startup=True,
)

# Registry mapping corresponding module paths directly linking models functionally
MODELS_MAP = {
    "prophet": "app.ml.training.train_prophet",
    "sarima": "app.ml.training.train_sarima",
    "behaviour": "app.ml.training.train_behaviour",
    "probability": "app.ml.training.train_probability",
    "revenue": "app.ml.training.train_revenue",
    "strategic": "app.ml.training.train_strategic"
}


@celery_app.task(name="retrain_model")
def retrain_model(model_name: str) -> dict:
    """Imports and runs the correct trainer based on the configured model_name variable."""
    import importlib
    import datetime

    if model_name not in MODELS_MAP:
        return {"model_name": model_name, "status": "failed", "error": "Invalid model mapping specification."}

    try:
        module_path = MODELS_MAP[model_name]
        module = importlib.import_module(module_path)

        trainer_class = None
        for name, obj in vars(module).items():
            if isinstance(obj, type) and name.endswith("Trainer") and name != "BaseTrainer":
                trainer_class = obj
                break

        if not trainer_class:
            return {"model_name": model_name, "status": "failed", "error": "Could not identify class BaseTrainer implementation"}

        settings = get_settings()

        map_data = {
            "prophet": "01_prophet_timeseries_train.csv",
            "sarima": "02_sarima_validation_series.csv",
            "behaviour": "03_behaviour_classification_train.csv",
            "probability": "04_probability_scoring_train.csv",
            "revenue": "05_revenue_forecast_train.csv",
            "strategic": "06_strategic_score_train.csv"
        }

        data_path = os.path.join(settings.training_data_dir, map_data[model_name])
        save_path = str(settings.ml_models_dir)

        trainer = trainer_class(data_path=data_path, model_save_path=save_path)
        trainer.run()

        return {
            "model_name": model_name,
            "status": "success",
            "accuracy": None,
            "trained_at": datetime.datetime.now().isoformat(),
            "error": None
        }

    except Exception as e:
        return {"model_name": model_name, "status": "failed", "error": str(e)}


# SYNC SQLAlchemy DB Context Manager exclusively for Celery tasks
@contextmanager
def get_sync_db():
    sync_engine = create_engine(settings.DATABASE_URL.replace("+asyncpg", ""))
    SyncSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)
    db = SyncSessionLocal()
    try:
        yield db
    finally:
        db.close()


@celery_app.task(name="collect_trends", bind=True, max_retries=3)
def collect_trends(self) -> dict:
    """Invokes Pytrends mapping IST explicitly saving outputs against sync databases."""
    try:
        from app.services.trends_collector import TrendsCollector

        collector = TrendsCollector()
        # Step 1: collect synchronously (pytrends is sync)
        df = collector.collect_monthly_trends(["ts eamcet", "tg eapcet"])

        if df.empty:
            logger.warning("collect_trends: empty dataframe from pytrends, skipping DB save.")
            return {"status": "skipped", "rows_upserted": 0, "march_alert": None}

        # Step 2: save to DB using SYNC session (Celery workers are sync)
        # save_to_db is async, so we use a dedicated event loop per task call
        saved_count = 0
        march_alert = None

        async def _save():
            from app.db.session import AsyncSessionLocal
            async with AsyncSessionLocal() as async_db:
                return await collector.save_to_db(df, async_db)

        # Use asyncio.run() safely — Celery workers have no running loop
        saved_count = asyncio.run(_save())

        # Step 3: check March trigger (sync method — no DB needed)
        status = collector.get_march_trigger_status()
        if status.get("march_trigger_active"):
            march_alert = status.get("alert")
            logger.warning(f"ALERT: March trigger active - {march_alert}")

        return {
            "status": "success",
            "rows_upserted": saved_count,
            "march_alert": march_alert
        }
    except Exception as e:
        logger.error(f"Error executing collect_trends payload: {e}")
        self.retry(exc=e, countdown=60)


@celery_app.task(name="check_competitor_snapshots", bind=True)
def check_competitor_snapshots(self) -> dict:
    """Executes Wayback snapshot extractions identifying historical database bursts."""
    try:
        from app.services.wayback_collector import WaybackCollector

        collector = WaybackCollector()
        # Use 30-day lookback (not 1-day) so first run and any missed days are covered
        since_date = date.today() - timedelta(days=30)

        async def _run():
            from app.db.session import AsyncSessionLocal
            results = await collector.check_all_competitors(since_date=since_date)
            if results.get("alert_competitors"):
                for comp in results["alert_competitors"]:
                    logger.warning(f"ALERT: {comp} unusual activity globally mapped.")
            async with AsyncSessionLocal() as async_db:
                saved = await collector.save_snapshots_to_db(results, async_db)
            return results, saved

        results, saved_count = asyncio.run(_run())

        return {
            "status": "success",
            "total_new_snapshots_found": results.get("total_new_snapshots", 0),
            "rows_saved": saved_count,
            "alerts": results.get("alert_competitors", [])
        }
    except Exception as e:
        logger.error(f"Error checking competitor snapshots: {e}")
        return {"status": "failed", "error": str(e)}


@celery_app.task(name="generate_calendar_from_ml")
def generate_calendar_from_ml() -> dict:
    """
    Runs monthly. For each keyword × month combination, runs the strategic scorer.
    If score > 45, auto-inserts a content_calendar row.
    This makes critical_actions count grow dynamically as ML discovers new opportunities.
    """
    from app.db.models import Keyword, ContentCalendar
    from app.ml.inference.predictor import get_predictor
    from sqlalchemy import select
    from datetime import datetime

    predictor = get_predictor()
    inserted = 0

    COMPETITORS = [
        'careers360.com', 'shiksha.com', 'collegedunia.com',
        'testbook.com', 'sakshi.com',
    ]

    now = datetime.now()

    try:
        with get_sync_db() as db:
            keywords = db.execute(select(Keyword)).scalars().all()

            for kw in keywords:
                for months_ahead in range(1, 7):  # next 6 months
                    m = ((now.month - 1 + months_ahead) % 12) + 1
                    y = now.year + ((now.month - 1 + months_ahead) // 12)

                    best_score = 0.0
                    best_comp = None
                    best_result = None

                    for comp in COMPETITORS:
                        try:
                            result = predictor.score_opportunity(comp, kw.keyword, m, y)
                            if result['strategic_score'] > best_score:
                                best_score = result['strategic_score']
                                best_comp = comp
                                best_result = result
                        except Exception as e:
                            logger.warning(f"score_opportunity failed for {comp}/{kw.keyword}: {e}")

                    # Only create calendar item if score > 45
                    if best_score > 45 and best_result:
                        tier = best_result['priority_tier']
                        days_adv = best_result.get('days_advantage', 14)
                        deadline = date(y, m, 1) - timedelta(days=days_adv)
                        slug = f"/{kw.keyword.replace(' ', '-')}-{y}"

                        # Check if already exists (avoid duplicates)
                        exists = db.execute(
                            select(ContentCalendar)
                            .where(ContentCalendar.our_page_slug == slug)
                        ).scalar_one_or_none()

                        if not exists:
                            db.add(ContentCalendar(
                                our_page_slug=slug,
                                keyword_id=kw.id,
                                publish_deadline=deadline,
                                publish_status='pending',
                                priority_tier=tier,
                                days_advantage=days_adv,
                                strategic_score=best_score,
                                revenue_index=None,
                                evidence_chain=best_result.get('recommended_action', ''),
                            ))
                            inserted += 1

            db.commit()

    except Exception as e:
        logger.error(f"generate_calendar_from_ml failed: {e}")
        return {"inserted": 0, "status": "failed", "error": str(e)}

    return {'inserted': inserted, 'message': f'Generated {inserted} new calendar items', 'status': 'success'}


@celery_app.task(name="update_uncontested_flags")
def update_uncontested_flags() -> dict:
    """
    A keyword is 'uncontested' if no competitor holds position 1-3
    for that keyword in the serp_rankings table.
    Runs weekly Monday 09:00 IST. Updates is_uncontested flag on keywords table.
    """
    from app.db.models import Keyword, SerpRanking
    from sqlalchemy import select, func, text

    try:
        with get_sync_db() as db:
            # Check if serp_rankings table exists first — it may not be created yet
            table_exists = db.execute(text("""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables
                    WHERE table_schema = 'public'
                    AND table_name = 'serp_rankings'
                )
            """)).scalar()

            if not table_exists:
                logger.info("serp_rankings table not yet created — skipping update_uncontested_flags")
                return {"updated": 0, "reason": "serp_rankings table not yet created"}

            keywords = db.execute(select(Keyword)).scalars().all()
            updated = 0

            for kw in keywords:
                # Check if any competitor ranks top-3 for this keyword
                top3_exists = db.execute(
                    select(func.count()).select_from(SerpRanking)
                    .where(SerpRanking.keyword_id == kw.id)
                    .where(SerpRanking.position <= 3)
                ).scalar()

                new_uncontested = (top3_exists == 0)

                if kw.is_uncontested != new_uncontested:
                    kw.is_uncontested = new_uncontested
                    updated += 1

            db.commit()
            return {'updated': updated, 'status': 'success'}

    except Exception as e:
        logger.error(f"update_uncontested_flags failed: {e}")
        return {"updated": 0, "status": "failed", "error": str(e)}


@celery_app.task(name="update_structural_metrics")
def update_structural_metrics() -> dict:
    """
    DISABLED: Raw urllib scraping returns compressed/JS-rendered pages that produce
    inaccurate word counts and would overwrite the verified seed data with wrong values.
    Re-enable only when replaced with a proper headless browser (playwright/puppeteer).
    TODO: Replace urllib with httpx + BeautifulSoup or a DataForSEO content API call.
    """
    logger.info("update_structural_metrics: disabled — seed data is source of truth. Skipping.")
    return {"status": "skipped", "reason": "Raw urllib scraping disabled — overwrites verified seed data"}

    # --- ORIGINAL CODE BELOW (kept for reference, unreachable) ---
    """
    Crawls competitor domains to fetch live structural metrics 
    (word counts, links, tables, headers) ensuring the UI comparison isn't 0.
    """
    import urllib.request
    import re
    from app.db.models import Competitor
    from sqlalchemy import select
    from datetime import datetime
    
    COMPETITOR_URLS = {
        "careers360.com": "https://www.careers360.com/exams/ts-eamcet",
        "shiksha.com": "https://www.shiksha.com/engineering/ts-eamcet-exam",
        "collegedunia.com": "https://collegedunia.com/exams/ts-eamcet",
        "testbook.com": "https://testbook.com/ts-eamcet-exam/test-series",
        "sakshi.com": "https://education.sakshi.com/eamcet",
        "adda247.com": "https://www.adda247.com/ts-eamcet"
    }

    updated_count = 0
    errors = []

    try:
        with get_sync_db() as db:
            competitors = db.execute(select(Competitor)).scalars().all()

            for comp in competitors:
                url = COMPETITOR_URLS.get(comp.name)
                if not url:
                    url = comp.url_pattern or f"https://www.{comp.name}"
                
                try:
                    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
                    req = urllib.request.Request(url, headers=headers)
                    with urllib.request.urlopen(req, timeout=20.0) as response:
                        if response.status == 200:
                            html = response.read().decode('utf-8', errors='ignore').lower()
                            # Rough stripping of tags to count words realistically
                            text_only = re.sub(r'<[^>]+>', ' ', html)
                            words = len(text_only.split())
                            
                            comp.word_count = max(words, 100) # prevent 0s dynamically
                            comp.h2_count = len(re.findall(r'<h2[^>]*>', html))
                            comp.h3_count = len(re.findall(r'<h3[^>]*>', html))
                            comp.table_count = len(re.findall(r'<table[^>]*>', html))
                            comp.link_count = len(re.findall(r'<a[^>]*>', html))
                            
                            comp.faq_schema = "faqpage" in html
                            comp.updated_at = datetime.now()
                            db.add(comp)
                            updated_count += 1
                except Exception as e:
                    errors.append(f"Failed to scrape {comp.name}: {str(e)}")

            if updated_count > 0:
                db.commit()

        return {"status": "success", "updated": updated_count, "errors": errors}
    except Exception as e:
        logger.error(f"update_structural_metrics failed: {e}")
        return {"updated": 0, "status": "failed", "error": str(e)}


# Beat schedule — all times in UTC (IST = UTC+5:30)
celery_app.conf.beat_schedule = {
    "daily-trend-collection": {
        "task": "collect_trends",
        "schedule": crontab(minute=30, hour=0),   # 06:00 IST = 00:30 UTC
    },
    "daily-snapshot-checks": {
        "task": "check_competitor_snapshots",
        "schedule": crontab(minute=30, hour=1),   # 07:00 IST = 01:30 UTC
    },
    "monthly-calendar-generation": {
        "task": "generate_calendar_from_ml",
        "schedule": crontab(minute=0, hour=2, day_of_month=1),  # 08:00 IST = 02:30 UTC on 1st
    },
    "weekly-uncontested-update": {
        "task": "update_uncontested_flags",
        "schedule": crontab(minute=30, hour=3, day_of_week=1),  # Mon 09:00 IST = 03:30 UTC
    },
    # "weekly-structural-metrics": DISABLED — see update_structural_metrics docstring
    # "task": "update_structural_metrics" — re-enable when playwright scraping is implemented
}