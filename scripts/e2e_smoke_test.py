import sys
import io

# Fix Windows cp1252 encoding for emoji output
if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(
        sys.stdout.buffer, 
        encoding='utf-8', 
        errors='replace'
    )
    sys.stderr = io.TextIOWrapper(
        sys.stderr.buffer, 
        encoding='utf-8', 
        errors='replace'
    )

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def run_test(name, fn):
    print(f"🔄 Running: {name}...")
    try:
        fn()
        print(f"✅ PASS: {name}")
        return True
    except AssertionError as e:
        print(f"❌ FAIL: {name} | Assertion Error: {e}")
        return False
    except Exception as e:
        print(f"❌ FAIL: {name} | Exception: {e}")
        return False

def test_health():
    res = requests.get(f"{BASE_URL}/health")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    print("   Healthcheck successful.")

def test_boot_status():
    res = requests.get(f"{BASE_URL}/api/v1/system/boot-status")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    data = res.json()
    assert data.get("ready_for_predictions") is True, f"System not ready for predictions: {data}"
    print("   Boot status fully ready.")

def test_predictions():
    payload = {"competitor": "careers360.com", "month": 7, "year": 2026}
    res = requests.post(f"{BASE_URL}/api/v1/predictions/update-probability", json=payload)
    assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
    data = res.json()
    prob = data.get("probability", 1.0)
    assert prob < 0.2, f"Probability too high: {prob}"
    assert data.get("blind_spot_warning") is not None, "Missing blind_spot_warning"
    print(f"   Prediction payload correctly identified probability {prob} and blind spot.")

def test_seasonality():
    res = requests.get(f"{BASE_URL}/api/v1/trends/seasonality")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    data = res.json()
    assert len(data) == 12, "Seasonality data length should be 12"
    
    # Assert July has highest opportunity_index
    july = next((m for m in data if m["month"] == 7), None)
    highest_opp = max(m["opportunity_index"] for m in data)
    assert july["opportunity_index"] == highest_opp, "July should have highest opp_index"
    print("   Seasonality trends mapped July gap successfully.")

def test_calendar():
    res = requests.get(f"{BASE_URL}/api/v1/calendar/gantt-data")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    data = res.json()
    pages = data.get("pages", [])
    
    target = next((p for p in pages if p["slug"] == "/tg-eapcet-counselling-2026"), None)
    assert target is not None, "Could not find /tg-eapcet-counselling-2026 missing from timeline"
    print(f"   Calendar items extracted successfully: {target.get('slug')}")

def main():
    print("==========================================")
    print("Starting E2E Smoke Tests against Localhost")
    print("==========================================")
    
    # Wait for API to boot simply mapping explicit retries Native dynamically testing deployments
    max_retries = 3
    for _ in range(max_retries):
        try:
            requests.get(BASE_URL)
            break
        except requests.exceptions.ConnectionError:
            time.sleep(2)
            
    tests = [
        ("Health & Core Service Active", test_health),
        ("Boot Status Readiness", test_boot_status),
        ("Predictions Pipeline & Anomaly Warning", test_predictions),
        ("Seasonality Opportunity Index Constraints", test_seasonality),
        ("Calendar Timeline Gantt Fetching", test_calendar)
    ]
    
    failed = 0
    for title, test_fn in tests:
        if not run_test(title, test_fn):
            failed += 1
            
    print("\n==========================================")
    if failed == 0:
        print("✅ All smoke tests passed — system ready")
    else:
        print(f"❌ {failed}/{len(tests)} tests failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()
