import time
import logging
import requests
import pandas as pd
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.dialects.postgresql import insert
from pytrends.request import TrendReq

logger = logging.getLogger(__name__)

class TrendsCollector:
    def __init__(self):
        # Note: Pytrends has no official API key — uses web scraping, rate limits are strict.
        # Initialize with en-US language targeting explicit IST timezone (offset -330 mins)
        self.pytrends = TrendReq(hl='en-US', tz=-330)


    def collect_monthly_trends(self, keywords: list[str] = None, timeframe: str = "today 12-m") -> pd.DataFrame:
        """
        Fetches trends data dynamically securely handling connection resets over strict Google limits natively.
        Consider caching results for 6 hours natively executing across task intervals preventing blocking.
        """
        if keywords is None:
            keywords = ["ts eamcet", "tg eapcet"]
            
        max_retries = 3
        # If blocked: implement exponential backoff (60, 120, 240 seconds)
        backoff_times = [60, 120, 240]
        
        for attempt in range(max_retries):
            try:
                # Add 2-second sleep between standard interval requests parsing
                time.sleep(2)
                
                self.pytrends.build_payload(keywords, geo='IN', timeframe=timeframe)
                df = self.pytrends.interest_over_time()
                
                if df.empty:
                    logger.warning(f"Pytrends returned an empty dataframe explicitly evaluating constraints {keywords}.")
                    return df
                
                # Drop isPartial dynamically parsing correct array targets natively
                if 'isPartial' in df.columns:
                    df = df.drop(columns=['isPartial'])
                    
                return df
                
            except requests.exceptions.Timeout:
                logger.warning(f"Timeout connecting to Google Trends. Retrying executing array index sleep {backoff_times[attempt]}s... (Attempt {attempt+1}/{max_retries})")
                time.sleep(backoff_times[attempt])
            except requests.exceptions.ConnectionError as e:
                logger.error(f"ConnectionError connecting to Google Trends: Returning execution arrays safely {str(e)}")
                # Handle ConnectionError: return empty dataframe explicitly via warning logs
                return pd.DataFrame()
            except Exception as e:
                logger.error(f"Unexpected exception mapping Google Trends request securely: {str(e)}")
                if attempt < max_retries - 1:
                    time.sleep(backoff_times[attempt])
                else:
                    return pd.DataFrame()
                    
        return pd.DataFrame()

    async def save_to_db(self, trends_df: pd.DataFrame, db: AsyncSession) -> int:
        """
        For each row in trends_df, calculate 1m and 3m velocities dynamically identifying phases and executing postgres UPSERTS natively.
        """
        # Lazy import inside function to break circular dependency
        from app.db.models import TrendObservation
        
        if trends_df.empty:
            return 0

            
        upserted_count = 0
        
        if not pd.api.types.is_datetime64_any_dtype(trends_df.index):
            trends_df.index = pd.to_datetime(trends_df.index)
            
        trends_df = trends_df.sort_index()
        
        for i in range(len(trends_df)):
            row = trends_df.iloc[i]
            date = trends_df.index[i]
            
            ts_score = float(row.get("ts eamcet", 0.0))
            tg_score = float(row.get("tg eapcet", 0.0))
            combined_score = ts_score + tg_score
            
            # Calculate trend_velocity_1m = current - previous month
            trend_velocity_1m = 0.0
            if i >= 1:
                prev_row = trends_df.iloc[i-1]
                trend_velocity_1m = combined_score - (float(prev_row.get("ts eamcet", 0.0)) + float(prev_row.get("tg eapcet", 0.0)))
                
            # Calculate trend_velocity_3m
            trend_velocity_3m = 0.0
            if i >= 3:
                prev_3_row = trends_df.iloc[i-3]
                trend_velocity_3m = combined_score - (float(prev_3_row.get("ts eamcet", 0.0)) + float(prev_3_row.get("tg eapcet", 0.0)))

            month = date.month
            
            # Determine phase natively
            phase = "off_season"
            if month == 5:
                phase = "exam_peak"
            elif month == 7:
                phase = "counselling_peak"
            elif month in [3, 4]:
                phase = "pre_exam"

            # Upsert to trend_observations table using ON CONFLICT DO UPDATE structurally correctly
            stmt = insert(TrendObservation).values(
                date=date.date(),
                ts_score=ts_score,
                tg_score=tg_score,
                combined_score=combined_score,
                trend_velocity_1m=trend_velocity_1m,
                trend_velocity_3m=trend_velocity_3m,
                phase=phase
            )
            
            update_dict = {
                "ts_score": stmt.excluded.ts_score,
                "tg_score": stmt.excluded.tg_score,
                "combined_score": stmt.excluded.combined_score,
                "trend_velocity_1m": stmt.excluded.trend_velocity_1m,
                "trend_velocity_3m": stmt.excluded.trend_velocity_3m,
                "phase": stmt.excluded.phase,
                "updated_at": datetime.now(timezone.utc)
            }
            
            # Explicit constraint target mapping Date array evaluations mapping Postgres bindings natively
            upsert_stmt = stmt.on_conflict_do_update(
                index_elements=['date'],
                set_=update_dict
            )
            
            await db.execute(upsert_stmt)
            upserted_count += 1
            
        await db.commit()
        return upserted_count

    def get_march_trigger_status(self) -> dict:
        """
        Execute real time tracking identifying threshold crossing arrays safely explicitly checking Month constraints precisely correctly formatting arrays.
        """
        # Call collect_monthly_trends for current month correctly limiting time loops
        df = self.collect_monthly_trends(timeframe="today 1-m")
        
        if df.empty:
            return {
                "ts_score": 0,
                "tg_score": 0,
                "march_trigger_active": False,
                "trend_velocity": 0.0,
                "alert": "Backend Google Trends connection block or empty state."
            }
            
        latest_idx = df.index[-1]
        latest = df.loc[latest_idx]
        
        # Pytrends returns integers occasionally masking floats resolving parsing exceptions securely natively
        ts_score = float(latest.get("ts eamcet", 0.0))
        tg_score = float(latest.get("tg eapcet", 0.0))
        combined_score = ts_score + tg_score
        
        velocity = 0.0
        if len(df) >= 2:
             prev_idx = df.index[-2]
             prev = df.loc[prev_idx]
             velocity = combined_score - (float(prev.get("ts eamcet", 0.0)) + float(prev.get("tg eapcet", 0.0)))
             
        current_month = datetime.now(timezone.utc).month
        
        march_trigger_active = bool(ts_score >= 18 and current_month == 3)
        
        alert = None
        if march_trigger_active:
             alert = f"ACTIVE TRIGGER: ts_score '{ts_score}' exceeded target 18 target floor natively."
             logger.critical(f"MARCH_TRIGGER: ts={ts_score}")

        return {
            "ts_score": ts_score,
            "tg_score": tg_score,
            "march_trigger_active": march_trigger_active,
            "trend_velocity": velocity,
            "alert": alert
        }
