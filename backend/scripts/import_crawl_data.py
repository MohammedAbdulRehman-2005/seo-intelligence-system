"""
1. Creates the crawl_pages table if it doesn't exist
2. Imports all 4 CSV files into it
3. Deduplicates on page_url
"""

import os
import sys
import pandas as pd
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://seo_user:ADMIN@db:5432/seo_intelligence",
).replace("postgresql+asyncpg://", "postgresql://")

CSV_FILES = [
    "/app/data/training/testbook_dataset.csv",
    "/app/data/training/sakshi_education.csv",
    "/app/data/training/shiksha_and_carrer360_dataset.csv",
    "/app/data/training/collegeduniya_dataset.csv",
]

engine = create_engine(DATABASE_URL)

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS crawl_pages (
    id              SERIAL PRIMARY KEY,
    domain          TEXT,
    page_url        TEXT UNIQUE,
    lastmod         TEXT,
    word_count      INTEGER,
    h1_count        INTEGER,
    h2_count        INTEGER,
    h3_count        INTEGER,
    image_count     INTEGER,
    table_count     INTEGER,
    link_count      INTEGER,
    faq_schema      BOOLEAN,
    product_schema  BOOLEAN,
    has_schema      BOOLEAN,
    meta_desc_length INTEGER,
    content_hash    TEXT,
    status_code     INTEGER,
    fetch_time      TIMESTAMP
);
"""

def load_all_csvs():
    dfs = []
    for path in CSV_FILES:
        if not os.path.exists(path):
            print(f"  WARNING: File not found — {path}")
            continue
        df = pd.read_csv(path)
        # collegedunia has no lastmod column
        if "lastmod" not in df.columns:
            df["lastmod"] = None
        dfs.append(df)
        print(f"  Loaded {len(df)} rows from {os.path.basename(path)}")

    combined = pd.concat(dfs, ignore_index=True)
    return combined


def clean(df: pd.DataFrame) -> pd.DataFrame:
    # Normalize boolean columns
    for col in ["faq_schema", "product_schema", "has_schema"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.upper().map(
                {"TRUE": True, "FALSE": False, "1": True, "0": False, "NAN": None}
            )

    # Parse fetch_time
    df["fetch_time"] = pd.to_datetime(df["fetch_time"], errors="coerce", utc=True)
    df["fetch_time"] = df["fetch_time"].dt.tz_localize(None)  # strip tz for postgres

    # Drop dupes on page_url (keep first)
    before = len(df)
    df = df.drop_duplicates(subset=["page_url"], keep="first")
    print(f"  Deduplication: {before} → {len(df)} rows")

    # Fill numeric nulls with 0
    for col in ["word_count", "h1_count", "h2_count", "h3_count",
                "image_count", "table_count", "link_count",
                "meta_desc_length", "status_code"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

    return df


def import_to_db(df: pd.DataFrame):
    with engine.connect() as conn:
        # Create table
        conn.execute(text(CREATE_TABLE_SQL))
        conn.commit()
        print("  Table crawl_pages ready ✓")

        inserted = 0
        skipped = 0

        for _, row in df.iterrows():
            try:
                conn.execute(
                    text("""
                        INSERT INTO crawl_pages
                            (domain, page_url, lastmod, word_count, h1_count,
                             h2_count, h3_count, image_count, table_count,
                             link_count, faq_schema, product_schema, has_schema,
                             meta_desc_length, content_hash, status_code, fetch_time)
                        VALUES
                            (:domain, :page_url, :lastmod, :word_count, :h1_count,
                             :h2_count, :h3_count, :image_count, :table_count,
                             :link_count, :faq_schema, :product_schema, :has_schema,
                             :meta_desc_length, :content_hash, :status_code, :fetch_time)
                        ON CONFLICT (page_url) DO NOTHING
                    """),
                    {
                        "domain":           row.get("domain"),
                        "page_url":         row.get("page_url"),
                        "lastmod":          row.get("lastmod") if pd.notna(row.get("lastmod")) else None,
                        "word_count":       int(row.get("word_count", 0)),
                        "h1_count":         int(row.get("h1_count", 0)),
                        "h2_count":         int(row.get("h2_count", 0)),
                        "h3_count":         int(row.get("h3_count", 0)),
                        "image_count":      int(row.get("image_count", 0)),
                        "table_count":      int(row.get("table_count", 0)),
                        "link_count":       int(row.get("link_count", 0)),
                        "faq_schema":       row.get("faq_schema"),
                        "product_schema":   row.get("product_schema"),
                        "has_schema":       row.get("has_schema"),
                        "meta_desc_length": int(row.get("meta_desc_length", 0)),
                        "content_hash":     row.get("content_hash"),
                        "status_code":      int(row.get("status_code", 200)),
                        "fetch_time":       row.get("fetch_time") if pd.notna(row.get("fetch_time")) else None,
                    }
                )
                inserted += 1
            except Exception as e:
                print(f"  Row error ({row.get('page_url', '?')}): {e}")
                skipped += 1

        conn.commit()
        print(f"  Inserted: {inserted} | Skipped/errors: {skipped}")


def verify():
    with engine.connect() as conn:
        count = conn.execute(text("SELECT COUNT(*) FROM crawl_pages")).scalar()
        domains = conn.execute(
            text("SELECT domain, COUNT(*) FROM crawl_pages GROUP BY domain ORDER BY COUNT(*) DESC")
        ).fetchall()
        print(f"\n  Total rows in DB: {count}")
        for domain, cnt in domains:
            print(f"    {domain}: {cnt} pages")


def main():
    print("=== Crawl Data Importer ===\n")

    print("Step 1: Loading CSVs...")
    df = load_all_csvs()
    print(f"  Total loaded: {len(df)} rows\n")

    print("Step 2: Cleaning data...")
    df = clean(df)
    print()

    print("Step 3: Importing to PostgreSQL...")
    import_to_db(df)

    print("\nStep 4: Verification...")
    verify()

    print("\n=== Done! Now retrain the ML models: ===")
    print("  docker compose exec backend python scripts/train_content_predictor.py")


if __name__ == "__main__":
    main()