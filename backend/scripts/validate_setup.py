import os
import sys
import pandas as pd
import joblib
import redis
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# Load standard .env if present
load_dotenv()

def print_result(check_name, passed, details=""):
    status = "✅ PASS" if passed else "❌ FAIL"
    if not passed and details == "":
        status = "⚠️ WARN" # We requested PASS/FAIL/WARN
    print(f"[{status}] {check_name} {details}")
    return passed

def check_csv_files():
    print("\n--- 1. CSV FILES CHECK ---")
    data_dir = os.path.join(os.path.dirname(__file__), "..", "data", "training")
    
    csv_rules = {
        "01_prophet_timeseries_train.csv": 1500,
        "02_sarima_validation_series.csv": 1900,
        "03_behaviour_classification_train.csv": 1400,
        "04_probability_scoring_train.csv": 1500,
        "05_revenue_forecast_train.csv": 600,
        "06_strategic_score_train.csv": 4000,
        "07_master_seasonality_index.csv": 300
    }
    
    all_passed = True
    for file_name, min_rows in csv_rules.items():
        filepath = os.path.join(data_dir, file_name)
        if not os.path.exists(filepath):
            all_passed = False
            print_result(f"File exists: {file_name}", False, "File missing")
            continue
            
        try:
            df = pd.read_csv(filepath)
            rows = len(df)
            if rows >= min_rows:
                print_result(f"Row count: {file_name}", True, f"({rows} >= {min_rows})")
            else:
                all_passed = False
                print_result(f"Row count: {file_name}", False, f"({rows} < {min_rows})")
        except Exception as e:
            all_passed = False
            print_result(f"Read CSV: {file_name}", False, str(e))
            
    return all_passed

def check_model_files():
    print("\n--- 2. MODEL FILES CHECK ---")
    models_dir = os.path.join(os.path.dirname(__file__), "..", "ml", "models")
    
    expected_models = [
        "prophet_careers360.com.pkl", "prophet_shiksha.com.pkl",
        "prophet_collegedunia.com.pkl", "prophet_testbook.com.pkl",
        "sarima_validator.pkl", "behaviour_classifier.pkl",
        "probability_scorer.pkl", "revenue_forecaster.pkl", "strategic_scorer.pkl"
    ]
    
    all_passed = True
    for file_name in expected_models:
        filepath = os.path.join(models_dir, file_name)
        if not os.path.exists(filepath):
            all_passed = False
            print_result(f"Model exists: {file_name}", False, "File missing")
            continue
            
        try:
            model = joblib.load(filepath)
            print_result(f"Load Model: {file_name}", True)
        except Exception as e:
            all_passed = False
            print_result(f"Load Model: {file_name}", False, str(e))
            
    return all_passed

def check_database():
    print("\n--- 3. DATABASE CHECK ---")
    db_url = os.getenv("DATABASE_URL")
    if not db_url:
        print_result("DATABASE_URL env var", False, "Missing")
        return False, None
        
    sync_url = db_url.replace("+asyncpg", "")
    all_passed = True
    try:
        engine = create_engine(sync_url)
        with engine.connect() as conn:
            # Check tables count
            result = conn.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema='public'"))
            tables = [row[0] for row in result.fetchall()]
            
            if len(tables) >= 9:
                print_result("9 tables exist", True, f"Found {len(tables)} tables")
            else:
                all_passed = False
                print_result("9 tables exist", False, f"Found {len(tables)} tables: {tables}")
                
            try:
                comp_count = conn.execute(text("SELECT COUNT(*) FROM competitors")).scalar()
                if comp_count == 5:
                    print_result("Competitors table rows == 5", True)
                else:
                    all_passed = False
                    print_result("Competitors table rows == 5", False, f"Found {comp_count}")
            except Exception as e:
                all_passed = False
                print_result("Competitors table", False, str(e))
                
            try:
                kw_count = conn.execute(text("SELECT COUNT(*) FROM keywords")).scalar()
                if kw_count == 15:
                    print_result("Keywords table rows == 15", True)
                else:
                    all_passed = False
                    print_result("Keywords table rows == 15", False, f"Found {kw_count}")
            except Exception as e:
                all_passed = False
                print_result("Keywords table", False, str(e))
                
        return all_passed, sync_url
    except Exception as e:
        print_result("Database connection", False, str(e))
        return False, None

def check_environment(sync_url: str):
    print("\n--- 4. ENVIRONMENT CHECK ---")
    all_passed = True
    
    # Check env vars
    required_vars = ["DATABASE_URL", "CELERY_BROKER_URL", "CELERY_RESULT_BACKEND"]
    for var in required_vars:
        if os.getenv(var):
            print_result(f"Env var {var} set", True)
        else:
            all_passed = False
            print_result(f"Env var {var} set", False, "Missing")
            
    # Check Redis
    redis_url = os.getenv("CELERY_BROKER_URL")
    if redis_url:
        try:
            r = redis.from_url(redis_url, socket_timeout=3)
            r.ping()
            print_result("Redis is reachable", True)
        except Exception as e:
            all_passed = False
            print_result("Redis is reachable", False, str(e))
    else:
        all_passed = False
        print_result("Redis is reachable", False, "No URL provided")
        
    # Check Database
    if sync_url:
        try:
            engine = create_engine(sync_url)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            print_result("Database is reachable", True)
        except Exception as e:
            all_passed = False
            print_result("Database is reachable", False, str(e))
            
    return all_passed

def check_business_logic(sync_url: str):
    print("\n--- 5. BUSINESS LOGIC CHECK ---")
    if not sync_url:
        print_result("Valid DB URL needed for logic checks", False)
        return False
        
    all_passed = True
    try:
        engine = create_engine(sync_url)
        with engine.connect() as conn:
            # predictors
            pred_c360 = conn.execute(text("SELECT predictability_score FROM competitors WHERE name='careers360.com'")).scalar()
            if pred_c360 is not None and abs(pred_c360 - 0.93) < 0.001:
                print_result("careers360.com predictability == 0.93", True)
            else:
                all_passed = False
                print_result("careers360.com predictability == 0.93", False, f"Actual: {pred_c360}")
                
            pred_shiksha = conn.execute(text("SELECT predictability_score FROM competitors WHERE name='shiksha.com'")).scalar()
            if pred_shiksha is not None and abs(pred_shiksha - 0.91) < 0.001:
                print_result("shiksha.com predictability == 0.91", True)
            else:
                all_passed = False
                print_result("shiksha.com predictability == 0.91", False, f"Actual: {pred_shiksha}")
                
            # keyword
            kw_uncontested = conn.execute(text("SELECT is_uncontested FROM keywords WHERE term='ts eamcet counselling dates 2025'")).scalar()
            if kw_uncontested is True or kw_uncontested == 1:
                print_result("'ts eamcet counselling dates 2025' is_uncontested=True", True)
            else:
                all_passed = False
                print_result("'ts eamcet counselling dates 2025' is_uncontested=True", False, f"Actual: {kw_uncontested}")
                
            # calendar
            cal_item = conn.execute(text("SELECT deadline FROM calendar_items WHERE slug='/tg-eapcet-counselling-2026'")).scalar()
            if cal_item and str(cal_item) == '2026-06-15':
                print_result("/tg-eapcet-counselling-2026 deadline == 2026-06-15", True)
            else:
                all_passed = False
                print_result("/tg-eapcet-counselling-2026 deadline == 2026-06-15", False, f"Actual: {cal_item}")
                
    except Exception as e:
        all_passed = False
        print_result("Business logic queries", False, str(e))
        
    return all_passed

def main():
    print("Starting SEO Intelligence System Validation...")
    results = []
    
    results.append(check_csv_files())
    results.append(check_model_files())
    
    db_pass, sync_url = check_database()
    results.append(db_pass)
    
    results.append(check_environment(sync_url))
    results.append(check_business_logic(sync_url))
    
    failures = results.count(False)
    print("\n===============================")
    if failures == 0:
        print("✅ Setup valid — ready to deploy")
    else:
        print(f"❌ {failures} checks failed — fix before deploying")
    print("===============================\n")

if __name__ == "__main__":
    main()
