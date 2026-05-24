import httpx
import logging
import asyncio
from datetime import date, timedelta, datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.db.models import Competitor, CompetitorSnapshot

logger = logging.getLogger(__name__)

class WaybackCollector:
    COMPETITOR_URLS = {
        "careers360.com": "https://www.careers360.com/exams/ts-eamcet",
        "shiksha.com": "https://www.shiksha.com/engineering/ts-eamcet-exam",
        "collegedunia.com": "https://collegedunia.com/exams/ts-eamcet",
        "testbook.com": "https://testbook.com/ts-eamcet-exam/test-series",
        "sakshi.com": "https://education.sakshi.com/eamcet"
    }

    async def check_new_snapshots(self, competitor_name: str, since_date: date) -> list[dict]:
        """
        Pull metadata from the Wayback CDX API capturing historical save records securely natively mapping JSON outputs over rate limits.
        """
        url = self.COMPETITOR_URLS.get(competitor_name)
        if not url:
            return []
            
        cdx_url = f"https://web.archive.org/cdx/search/cdx?url={url}&output=json&from={since_date:%Y%m%d}&limit=50"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(cdx_url, timeout=30.0)
                
            if response.status_code != 200:
                logger.warning(f"Wayback CDX returning anomaly HTTP {response.status_code} mapped vs {competitor_name}")
                return []
                
            try:
                data = response.json()
            except Exception:
                # Sometimes Wayback responds with empty payload mapping unexpected types
                return []
                
            if not data or len(data) <= 1:
                return []
                
            headers = data[0]
            try:
                idx_timestamp = headers.index("timestamp")
                idx_original = headers.index("original")
                idx_statuscode = headers.index("statuscode")
                idx_digest = headers.index("digest")
            except ValueError:
                logger.error("Missing expected structural header indices parsed from Wayback bindings.")
                return []
                
            snapshots = []
            for row in data[1:]:
                if len(row) > max(idx_timestamp, idx_original, idx_statuscode, idx_digest):
                    timestamp_str = row[idx_timestamp]
                    try:
                        ts = datetime.strptime(timestamp_str, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
                    except ValueError:
                        continue
                        
                    snapshots.append({
                        "timestamp": ts,
                        "original_url": row[idx_original],
                        "statuscode": row[idx_statuscode],
                        "digest": row[idx_digest]
                    })
                    
            # API rate limit spacing per competitor request explicitly
            await asyncio.sleep(1)
            return snapshots
            
        except Exception as e:
            logger.error(f"Error executing HTTPX pull identifying Wayback limits for {competitor_name}: {str(e)}")
            return []

    async def check_all_competitors(self, since_date: date = None) -> dict:
        """
        Aggregate loop mapping snapshots dynamically fetching past 30 days strictly identifying 7-day Burst candidates robustly.
        """
        if since_date is None:
            since_date = date.today() - timedelta(days=30)
            
        results = {
            "total_new_snapshots": 0,
            "alert_competitors": []
        }
        
        for comp_name in self.COMPETITOR_URLS.keys():
            snaps = await self.check_new_snapshots(comp_name, since_date)
            results[comp_name] = snaps
            results["total_new_snapshots"] += len(snaps)
            
            # competitors with 3+ new snaps in 7 days
            recent_limit = datetime.now(timezone.utc) - timedelta(days=7)
            recent_7_days = sum(1 for s in snaps if s["timestamp"] >= recent_limit)
            
            if recent_7_days >= 3:
                results["alert_competitors"].append(comp_name)
                
        return results

    async def save_snapshots_to_db(self, snapshots: dict, db: AsyncSession) -> int:
        """
        Upsert historical CDX maps into Postgres capturing burst cadences mapping structural annotations naturally natively tagging DB loops.
        """
        count_saved = 0
        
        for comp_name, snaps in snapshots.items():
            if comp_name in ["total_new_snapshots", "alert_competitors"] or not snaps:
                continue
                
            result = await db.execute(select(Competitor).where(Competitor.name == comp_name))
            competitor = result.scalar_one_or_none()
            
            if not competitor:
                continue
                
            # Chronological progression maps correctly modeling deltas exactly
            snaps = sorted(snaps, key=lambda x: x["timestamp"])
            
            for i, snap in enumerate(snaps):
                notes = []
                
                # Burst events maps natively: 2+ snapshots within 3 days logically tied back to specific competitor id
                if i > 0:
                    prev_snap = snaps[i-1]
                    delta = snap["timestamp"] - prev_snap["timestamp"]
                    if delta <= timedelta(days=3):
                        notes.append("Back-to-back burst")
                        
                # Detect phase swap identifying specifically high-cadence logic breaking
                month = snap["timestamp"].month
                if comp_name == "shiksha.com" and month == 7:
                    july_snaps = sum(1 for s in snaps if s["timestamp"].month == 7)
                    if july_snaps >= 4:
                        if "Counselling phase swap likely" not in notes:
                            notes.append("Counselling phase swap likely")
                            
                stmt = insert(CompetitorSnapshot).values(
                    competitor_id=competitor.id,
                    timestamp=snap["timestamp"],
                    original_url=snap["original_url"],
                    status_code=snap["statuscode"],
                    digest=snap["digest"],
                    notes=" | ".join(notes) if notes else None
                ).on_conflict_do_nothing(
                    index_elements=['competitor_id', 'timestamp']
                )
                
                res = await db.execute(stmt)
                if res.rowcount > 0:
                    count_saved += 1
                    
        await db.commit()
        return count_saved

    async def detect_update_alerts(self, db: AsyncSession) -> list[str]:
        """
        Process known Blind Spot thresholds mapping database records validating anomalous execution overlaps globally.
        """
        alerts = []
        current_year = datetime.now(timezone.utc).year
        
        # careers360.com: 3+ snaps in July
        c360_result = await db.execute(select(Competitor).where(Competitor.name == "careers360.com"))
        c360 = c360_result.scalar_one_or_none()
        if c360:
            snaps_result = await db.execute(
                select(CompetitorSnapshot).where(CompetitorSnapshot.competitor_id == c360.id)
            )
            all_snaps = snaps_result.scalars().all()
            july_count = sum(1 for s in all_snaps if s.timestamp.month == 7 and s.timestamp.year == current_year)
            if july_count >= 3:
                alerts.append("ANOMALY: careers360.com has 3+ snaps in July (breaks 3-year pattern)")
                
        # shiksha.com: any snap in June
        shiksha_result = await db.execute(select(Competitor).where(Competitor.name == "shiksha.com"))
        shiksha = shiksha_result.scalar_one_or_none()
        if shiksha:
            snaps_result = await db.execute(
                select(CompetitorSnapshot).where(CompetitorSnapshot.competitor_id == shiksha.id)
            )
            all_snaps = snaps_result.scalars().all()
            june_count = sum(1 for s in all_snaps if s.timestamp.month == 6 and s.timestamp.year == current_year)
            if june_count > 0:
                alerts.append("ANOMALY: shiksha.com active in June (breaks confirmed silence)")
                
        return alerts
