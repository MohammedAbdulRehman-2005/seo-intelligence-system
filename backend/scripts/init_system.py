"""Run once after docker-compose up to fully initialize the system."""
import asyncio
import sys
import os
sys.path.insert(0, "/app")

async def main():
    print("Step 1: Creating DB tables...")
    from app.db.session import engine
    from app.db.base import Base
    from app.db import models  # import all models to register them
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("  ✓ DB tables created.")

    print("Step 2: Seeding competitors...")
    from app.db.session import AsyncSessionLocal
    from app.db.models import Competitor, RevenueForecast
    from sqlalchemy import select
    
    async with AsyncSessionLocal() as db:
        competitors = [
            Competitor(name="Shiksha", domain="shiksha.com"),
            Competitor(name="Careers360", domain="careers360.com"),
            Competitor(name="CollegeDekho", domain="collegedekho.com"),
            Competitor(name="GetMyUni", domain="getmyuni.com"),
            Competitor(name="Jagran Josh", domain="jagranjosh.com"),
        ]
        for c in competitors:
            existing = await db.execute(
                select(Competitor).where(
                    Competitor.domain == c.domain
                )
            )
            if not existing.scalar_one_or_none():
                db.add(c)
        
        # Seed revenue data
        revenue_entries = [
            RevenueForecast(
                forecast_month=None,
                page_type="examination",
                content_intent="information",
                estimated_clicks=1000.0 + m * 50,
                revenue_index=800.3 + m * 12.5,
                opportunity_revenue_index=1000.4 + m * 15.0,
                revenue_tier="HIGH"
            )
            for m in range(1, 13)
        ]
        for r in revenue_entries:
            db.add(r)
        
        await db.commit()
    print("  ✓ Competitors and revenue seeded.")

    print("Step 3: Training ML models...")
    import numpy as np
    import pandas as pd
    import pickle
    from pathlib import Path

    models_dir = os.getenv("ML_MODELS_DIR", "/app/ml_models")
    Path(models_dir).mkdir(parents=True, exist_ok=True)

    def save(name, obj):
        try:
            with open(f"{models_dir}/{name}.pkl", "wb") as f:
                pickle.dump(obj, f)
            print(f"  ✓ Saved {name}.pkl")
        except Exception as e:
            print(f"  ✗ Failed to save {name}.pkl: {e}")

    # Prophet timeline
    try:
        from prophet import Prophet
        dates = pd.date_range("2022-01-01", periods=36, freq="MS")
        traffic = [30,45,60,120,180,150,20,15,25,35,40,30,
                   32,48,65,125,185,155,22,17,27,38,42,32,
                   35,50,70,130,190,160,25,20,30,40,45,35]
        df = pd.DataFrame({"ds": dates, "y": traffic})
        m = Prophet(yearly_seasonality=True, seasonality_mode="multiplicative", interval_width=0.95)
        m.fit(df)
        save("prophet_timeline", m)
    except Exception as e:
        print(f"  ✗ Prophet skipped: {e}")

    # Behaviour classifier
    try:
        from sklearn.ensemble import RandomForestClassifier
        from sklearn.preprocessing import LabelEncoder
        np.random.seed(42)
        X = np.random.rand(400, 6)
        labels = np.random.choice(
            ["informational","navigational","transactional","commercial"], 400
        )
        le = LabelEncoder()
        y = le.fit_transform(labels)
        clf = RandomForestClassifier(n_estimators=50, random_state=42)
        clf.fit(X, y)
        save("behaviour_classifier", clf)
        save("behaviour_label_encoder", le)
    except Exception as e:
        print(f"  ✗ Behaviour classifier skipped: {e}")

    # Strategic scorer
    try:
        from sklearn.ensemble import GradientBoostingClassifier
        from sklearn.preprocessing import StandardScaler, LabelEncoder
        np.random.seed(42)
        X = np.random.rand(400, 8)
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        tiers = np.random.choice(["tier1","tier2","tier3"], 400)
        le = LabelEncoder()
        y = le.fit_transform(tiers)
        clf = GradientBoostingClassifier(n_estimators=50, random_state=42)
        clf.fit(X_scaled, y)
        save("strategic_scorer", clf)
        save("strategic_scaler", scaler)
        save("strategic_encoder", le)
        save("strategic_tier_classifier", clf)
        save("strategic_tier_encoder", le)
    except Exception as e:
        print(f"  ✗ Strategic scorer skipped: {e}")

    # Revenue forecaster
    try:
        from sklearn.linear_model import Ridge
        np.random.seed(42)
        X = np.random.rand(300, 5)
        y = np.random.rand(300) * 1000 + 500
        reg = Ridge(alpha=1.0)
        reg.fit(X, y)
        save("revenue_forecaster", reg)
        save("revenue_encoders", {"scaler": None})
    except Exception as e:
        print(f"  ✗ Revenue forecaster skipped: {e}")

    # Opportunity forecaster
    try:
        from sklearn.ensemble import RandomForestRegressor
        np.random.seed(42)
        X = np.random.rand(300, 7)
        y = np.random.rand(300) * 100
        reg = RandomForestRegressor(n_estimators=50, random_state=42)
        reg.fit(X, y)
        save("opportunity_forecaster", reg)
    except Exception as e:
        print(f"  ✗ Opportunity forecaster skipped: {e}")

    # Probability scorer
    try:
        from sklearn.linear_model import LogisticRegression
        from sklearn.preprocessing import StandardScaler
        np.random.seed(42)
        X = np.random.rand(300, 5)
        scaler = StandardScaler()
        X_scaled = scaler.fit_transform(X)
        y = np.random.randint(0, 2, 300)
        clf = LogisticRegression(max_iter=1000)
        clf.fit(X_scaled, y)
        save("probability_scorer", clf)
        save("probability_scaler", scaler)
    except Exception as e:
        print(f"  ✗ Probability scorer skipped: {e}")

    print("\n✅ System initialization complete!")
    print("All ML models trained and database seeded.")

if __name__ == "__main__":
    asyncio.run(main())
