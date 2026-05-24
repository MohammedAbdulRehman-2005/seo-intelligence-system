import logging
from datetime import date, timedelta
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.db.models.competitor import Competitor
# Assuming a SerpRanking model exists or will exist mapping to serp_rankings
# For the purpose of this implementation we assume standard schema structures 

logger = logging.getLogger(__name__)

class SERPTracker:
    def __init__(self, our_domain: str = "seo-intelligence-system.dev"):
        self.our_domain = our_domain
        
        # Hardcoded seed ranking datasets parsed from operational Excel sheets
        self.SEED_RANKINGS = {
            "ts eamcet": {"careers360.com": 4, "shiksha.com": 6, "collegedunia.com": 10, "testbook.com": None, "sakshi.com": 9},
            "ts eamcet counselling dates 2025": {"shiksha.com": 4, "collegedunia.com": 9},
            "tg eapcet result date 2025": {"testbook.com": 6},
            "ts eamcet 2025 exam date": {"careers360.com": 2, "collegedunia.com": 4},
            "ts eamcet syllabus 2026": {"shiksha.com": 2, "careers360.com": 4},
            "ts eamcet college predictor": {"shiksha.com": 1, "careers360.com": 2},
            "ts eamcet marks vs rank": {"careers360.com": 3, "shiksha.com": 9},
            "tg eapcet cutoff 2025": {"careers360.com": 1, "shiksha.com": 2},
            "ts eamcet rank card download": {"shiksha.com": 3, "careers360.com": 7},
            # Explicitly unregistered upcoming tactical targets
            "tg-eapcet-2026": {self.our_domain: None},
            "tg-eapcet-notification-2026": {self.our_domain: None},
            "tg-eapcet-syllabus-2026": {self.our_domain: None},
            "tg-eapcet-admit-card-2026": {self.our_domain: None},
            "tg-eapcet-mock-test-2026": {self.our_domain: None},
            "tg-eapcet-counselling-2026": {self.our_domain: None},
        }

    async def get_rankings(self, keyword: str) -> list[dict]:
        """
        Pull Live SERP Arrays over designated endpoint hooks securely.
        TODO: Replace with DataForSEO API call when API key is available
        DataForSEO endpoint: https://api.dataforseo.com/v3/serp/google/organic/live/regular
        """
        results = []
        today = date.today()
        
        keyword_data = self.SEED_RANKINGS.get(keyword, {})
        
        for domain, pos in keyword_data.items():
            if pos is not None:
                results.append({
                    "domain": domain,
                    "position": pos,
                    "url": f"https://{domain}/search?q={keyword.replace(' ', '+')}",
                    "date": today
                })
                
        # Simulating external DataForSEO structures reliably for mapping tests
        return sorted(results, key=lambda x: x["position"])

    async def get_our_rankings(self) -> list[dict]:
        """
        Extract specific performance parameters indexing our internal deployment natively.
        All None for now — we are not yet indexed
        """
        our_rankings = []
        today = date.today()
        
        for kw in self.SEED_RANKINGS.keys():
            our_rankings.append({
                "keyword": kw,
                "domain": self.our_domain,
                "position": None,
                "url": None,
                "date": today
            })
            
        return our_rankings

    async def seed_rankings_to_db(self, db: AsyncSession) -> int:
        """
        Insert SEED_RANKINGS into serp_rankings table mapping initial execution hooks directly into Postgres.
        """
        # We need to dynamically import the backend target mapping tracking standard execution structs
        # Assume an internal Model 'SerpRanking' exists with columns:
        # id, keyword_id, competitor_id (nullable for our_domain), domain, position, url, check_date
        
        try:
            from app.db.models.keyword import Keyword
            from app.db.models.competitor import SerpRanking
        except ImportError:
            logger.warning("Models not completely configured yet globally for SerpRanking execution, skipping full DB commit phase.")
            return 0
            
        today = date.today()
        inserted_count = 0
        
        # Map domains to Competitor IDs
        comp_result = await db.execute(select(Competitor))
        competitors = {c.name: c.id for c in comp_result.scalars().all()}
        
        # Map Keywords
        kw_result = await db.execute(select(Keyword))
        keywords = {k.term: k.id for k in kw_result.scalars().all()}
        
        for kw, domains in self.SEED_RANKINGS.items():
            kw_id = keywords.get(kw)
            if not kw_id:
                continue
                
            for domain, pos in domains.items():
                if pos is None:
                    continue
                    
                comp_id = competitors.get(domain)
                
                stmt = insert(SerpRanking).values(
                    keyword_id=kw_id,
                    competitor_id=comp_id,
                    domain=domain,
                    position=pos,
                    url=f"https://{domain}/example_internal",
                    check_date=today
                ).on_conflict_do_update(
                    index_elements=['keyword_id', 'domain', 'check_date'],
                    set_={"position": pos, "url": f"https://{domain}/example_internal"}
                )
                
                res = await db.execute(stmt)
                if res.rowcount > 0:
                    inserted_count += 1
                    
        await db.commit()
        return inserted_count

    async def detect_ranking_changes(self, keyword: str, db: AsyncSession, days: int = 7) -> Optional[dict]:
        """
        Query serp_rankings for position changes over last N days identifying tactical drops from top-3 spots cleanly.
        """
        try:
            from app.db.models.keyword import Keyword
            from app.db.models.competitor import SerpRanking
        except ImportError:
            return None
            
        target_date = date.today() - timedelta(days=days)
        
        kw_result = await db.execute(select(Keyword).where(Keyword.term == keyword))
        kw_obj = kw_result.scalar_one_or_none()
        if not kw_obj:
            return None
            
        # Get latest rankings vs target_date rankings natively
        stmt_latest = select(SerpRanking).where(
            SerpRanking.keyword_id == kw_obj.id,
            SerpRanking.check_date == date.today()
        )
        
        stmt_past = select(SerpRanking).where(
            SerpRanking.keyword_id == kw_obj.id,
            SerpRanking.check_date == target_date
        )
        
        latest_ranks = {r.domain: r.position for r in (await db.execute(stmt_latest)).scalars().all()}
        past_ranks = {r.domain: r.position for r in (await db.execute(stmt_past)).scalars().all()}
        
        for domain, new_pos in latest_ranks.items():
            old_pos = past_ranks.get(domain)
            if old_pos and new_pos:
                change = old_pos - new_pos  # Positive = improved tracking
                
                # Flag: if any competitor DROPS from top-3 = opportunity alert explicitly captured
                if old_pos <= 3 and new_pos > 3:
                     logger.info(f"TACTICAL ALERT: {domain} dropped out of top 3 for '{keyword}' ({old_pos} -> {new_pos})")
                     return {
                         "keyword": keyword,
                         "competitor": domain,
                         "old_position": old_pos,
                         "new_position": new_pos,
                         "change": change,
                         "alert_type": "top_3_drop"
                     }
                     
        return None
