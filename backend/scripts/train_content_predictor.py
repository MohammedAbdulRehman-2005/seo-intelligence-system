"""
Train two models from real crawl data:
1. next_update_date_model  — predicts how many days until competitor updates
2. content_topic_model     — predicts what topic/page type they will update next

Input features come from crawl_pages and competitor tables.
"""
import os, sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd
from datetime import datetime, date
from sqlalchemy import create_engine, text
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import cross_val_score

DATABASE_URL = os.getenv('DATABASE_URL',
    'postgresql://seo_user:ADMIN@db:5432/seo_intelligence')
DATABASE_URL = DATABASE_URL.replace('postgresql+asyncpg://', 'postgresql://')

ML_MODELS_DIR = os.getenv('ML_MODELS_DIR', '/app/ml_models')
os.makedirs(ML_MODELS_DIR, exist_ok=True)

engine = create_engine(DATABASE_URL)

def save(name, obj):
    path = os.path.join(ML_MODELS_DIR, f"{name}.pkl")
    import joblib
    joblib.dump(obj, path)
    print(f"  Saved {name}.pkl")
    return path

def load_crawl_features():
    """
    Build training dataset from crawl_pages table.
    Each row = one page observation with update timing features.
    """
    with engine.connect() as conn:
        # Get pages with lastmod (these have real update timing data)
        rows = conn.execute(text("""
            SELECT 
                domain,
                page_url,
                word_count,
                h2_count,
                h3_count,
                table_count,
                link_count,
                faq_schema,
                lastmod,
                fetch_time
            FROM crawl_pages
            WHERE lastmod IS NOT NULL AND lastmod != ''
            ORDER BY domain, fetch_time
        """)).fetchall()

    if not rows:
        print("No crawl_pages with lastmod found. Using synthetic training data.")
        return None

    records = []
    for r in rows:
        try:
            lastmod_dt = datetime.fromisoformat(
                r[8].replace('Z', '+00:00').split('+')[0]
            )
            fetch_dt = datetime.fromisoformat(str(r[9]).split('+')[0])
            days_since_update = (fetch_dt - lastmod_dt).days
            fetch_month = fetch_dt.month
        except Exception:
            continue

        # URL type detection
        url = r[1].lower()
        if 'result' in url:
            page_type = 'result'
        elif 'admit' in url or 'hall-ticket' in url:
            page_type = 'admit_card'
        elif 'counsel' in url or 'seat' in url or 'allot' in url:
            page_type = 'counselling'
        elif 'cutoff' in url:
            page_type = 'cutoff'
        elif 'syllabus' in url:
            page_type = 'syllabus'
        elif 'mock' in url or 'test' in url or 'series' in url:
            page_type = 'mock_test'
        elif 'college' in url or 'predictor' in url:
            page_type = 'college_predictor'
        elif 'notification' in url or 'registration' in url or 'application' in url:
            page_type = 'notification'
        else:
            page_type = 'general'

        records.append({
            'domain': r[0],
            'word_count': int(r[2] or 0),
            'h2_count': int(r[3] or 0),
            'table_count': int(r[5] or 0),
            'link_count': int(r[6] or 0),
            'faq_schema': 1 if str(r[7]).upper() == 'TRUE' else 0,
            'fetch_month': fetch_month,
            'days_since_update': max(0, days_since_update),
            'page_type': page_type,
        })

    return pd.DataFrame(records)


def build_synthetic_training_data():
    """
    Build realistic synthetic training data based on known
    TG EAPCET exam calendar patterns.
    This is used when crawl_pages has insufficient rows.
    Patterns derived from observed competitor behavior.
    """
    np.random.seed(42)
    records = []

    # Known exam calendar: notification(Jan-Feb), admit(Apr), 
    # exam(May), result(May-Jun), counselling(Jun-Jul)
    PAGE_TYPE_PEAK_MONTHS = {
        'notification':     {'months': [1, 2, 3],  'base_days': 30},
        'admit_card':       {'months': [4],         'base_days': 14},
        'result':           {'months': [5, 6],      'base_days': 7},
        'counselling':      {'months': [6, 7],      'base_days': 10},
        'cutoff':           {'months': [6, 7, 8],   'base_days': 21},
        'college_predictor':{'months': [5, 6, 7],   'base_days': 25},
        'syllabus':         {'months': [1, 2, 12],  'base_days': 60},
        'mock_test':        {'months': [3, 4],      'base_days': 45},
        'general':          {'months': list(range(1,13)), 'base_days': 30},
    }

    DOMAIN_PATTERNS = {
        'careers360.com':   {'word_mult': 5.0, 'table_mult': 0.5, 'update_freq': 0.85},
        'shiksha.com':      {'word_mult': 1.2, 'table_mult': 2.0, 'update_freq': 0.92},
        'collegedunia.com': {'word_mult': 1.3, 'table_mult': 0.5, 'update_freq': 0.45},
        'testbook.com':     {'word_mult': 0.6, 'table_mult': 0.1, 'update_freq': 0.65},
        'sakshi.com':       {'word_mult': 0.2, 'table_mult': 0.0, 'update_freq': 0.30},
    }

    for domain, dp in DOMAIN_PATTERNS.items():
        for page_type, pp in PAGE_TYPE_PEAK_MONTHS.items():
            for month in range(1, 13):
                for _ in range(8):  # 8 samples per combination
                    is_peak = month in pp['months']
                    base = pp['base_days']

                    # Peak months = faster update
                    if is_peak:
                        days = max(1, int(base * 0.3 + np.random.exponential(5)))
                    else:
                        days = max(7, int(base * 1.5 + np.random.exponential(20)))

                    # Adjust by domain update frequency
                    days = int(days / dp['update_freq'])

                    records.append({
                        'domain': domain,
                        'word_count': int(5000 * dp['word_mult'] * np.random.uniform(0.7, 1.3)),
                        'h2_count': int(15 * np.random.uniform(0.5, 1.5)),
                        'table_count': int(20 * dp['table_mult'] * np.random.uniform(0.5, 1.5)),
                        'link_count': int(500 * dp['word_mult'] * np.random.uniform(0.5, 1.5)),
                        'faq_schema': 1 if dp['update_freq'] > 0.5 else 0,
                        'fetch_month': month,
                        'days_since_update': max(1, days),
                        'page_type': page_type,
                    })

    return pd.DataFrame(records)


def train_next_update_predictor(df):
    """
    Train model to predict: how many days until this competitor
    will next update content of this type.
    Target: days_since_update (regression)
    """
    print("Training next_update_date_model...")

    domain_encoder = LabelEncoder()
    page_type_encoder = LabelEncoder()

    df['domain_enc'] = domain_encoder.fit_transform(df['domain'])
    df['page_type_enc'] = page_type_encoder.fit_transform(df['page_type'])

    features = [
        'domain_enc', 'page_type_enc', 'fetch_month',
        'word_count', 'h2_count', 'table_count',
        'link_count', 'faq_schema',
    ]

    X = df[features].values
    y = df['days_since_update'].values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = GradientBoostingRegressor(
        n_estimators=200,
        learning_rate=0.05,
        max_depth=4,
        min_samples_leaf=5,
        random_state=42,
    )
    model.fit(X_scaled, y)

    # Cross-val score
    scores = cross_val_score(model, X_scaled, y, cv=5, scoring='neg_mean_absolute_error')
    mae = -scores.mean()
    print(f"  Cross-val MAE: {mae:.1f} days")

    save('next_update_date_model', model)
    save('next_update_date_scaler', scaler)
    save('next_update_domain_encoder', domain_encoder)
    save('next_update_page_encoder', page_type_encoder)

    # Save encoder classes for inference
    encoder_meta = {
        'domain_classes': list(domain_encoder.classes_),
        'page_type_classes': list(page_type_encoder.classes_),
        'mae_days': round(mae, 1),
    }
    with open(os.path.join(ML_MODELS_DIR, 'next_update_meta.json'), 'w') as f:
        json.dump(encoder_meta, f, indent=2)
    print(f"  Encoder classes: {encoder_meta}")

    return model, scaler, domain_encoder, page_type_encoder


def train_content_topic_predictor(df):
    """
    Train model to predict: what PAGE TYPE will the competitor
    update next given the current month.
    Target: page_type (classification)
    """
    print("Training content_topic_model...")

    domain_encoder = LabelEncoder()
    page_type_encoder = LabelEncoder()

    df['domain_enc'] = domain_encoder.fit_transform(df['domain'])
    df['page_type_enc'] = page_type_encoder.fit_transform(df['page_type'])

    # For topic prediction: features are current state,
    # target is what page type gets updated next
    features = [
        'domain_enc', 'fetch_month',
        'word_count', 'table_count', 'faq_schema',
    ]

    X = df[features].values
    y = df['page_type_enc'].values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=8,
        min_samples_leaf=3,
        random_state=42,
        class_weight='balanced',
    )
    model.fit(X_scaled, y)

    scores = cross_val_score(model, X_scaled, y, cv=5, scoring='accuracy')
    print(f"  Cross-val accuracy: {scores.mean():.2%}")

    save('content_topic_model', model)
    save('content_topic_scaler', scaler)
    save('content_topic_domain_encoder', domain_encoder)
    save('content_topic_page_encoder', page_type_encoder)

    topic_meta = {
        'domain_classes': list(domain_encoder.classes_),
        'page_type_classes': list(page_type_encoder.classes_),
        'accuracy': round(float(scores.mean()), 4),
    }
    with open(os.path.join(ML_MODELS_DIR, 'content_topic_meta.json'), 'w') as f:
        json.dump(topic_meta, f, indent=2)

    return model, scaler, page_type_encoder


def main():
    print("Loading crawl data...")
    df = load_crawl_features()

    if df is None or len(df) < 20:
        print(f"Crawl data insufficient ({len(df) if df is not None else 0} rows).")
        print("Augmenting with synthetic training data based on exam calendar patterns...")
        synthetic = build_synthetic_training_data()
        if df is not None and len(df) > 0:
            df = pd.concat([df, synthetic], ignore_index=True)
            print(f"Combined: {len(df)} rows ({len(df)-len(synthetic)} real + {len(synthetic)} synthetic)")
        else:
            df = synthetic
            print(f"Using {len(df)} synthetic rows")
    else:
        print(f"Using {len(df)} real crawl rows")

    train_next_update_predictor(df)
    train_content_topic_predictor(df)

    print("\n=== Training Complete ===")
    print("Models saved:")
    for f in os.listdir(ML_MODELS_DIR):
        if 'update' in f or 'topic' in f or 'content' in f:
            print(f"  {f}")

if __name__ == '__main__':
    main()