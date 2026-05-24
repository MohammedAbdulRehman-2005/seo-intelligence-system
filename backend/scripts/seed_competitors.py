import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL',
    'postgresql://seo_user:ADMIN@db:5432/seo_intelligence'
).replace('postgresql+asyncpg://', 'postgresql://')

print(f"Connecting to: {DATABASE_URL}")
engine = create_engine(DATABASE_URL, echo=False)

COMPETITORS = [
    {'name':'careers360.com','display_name':'Careers360','strategy_type':'fortress','predictability_score':0.93,'word_count':29907,'h2_count':34,'h3_count':31,'table_count':21,'link_count':578,'faq_schema':True,'has_lastmod':True,'url_mismatch':True,'url_pattern':'/exams/ts-eamcet'},
    {'name':'shiksha.com','display_name':'Shiksha','strategy_type':'living_page','predictability_score':0.91,'word_count':5987,'h2_count':16,'h3_count':20,'table_count':86,'link_count':1580,'faq_schema':True,'has_lastmod':True,'url_mismatch':True,'url_pattern':'/engineering/ts-eamcet-exam'},
    {'name':'collegedunia.com','display_name':'CollegeDunia','strategy_type':'passive','predictability_score':0.45,'word_count':6009,'h2_count':34,'h3_count':7,'table_count':18,'link_count':253,'faq_schema':True,'has_lastmod':False,'url_mismatch':True,'url_pattern':'/exams/ts-eamcet'},
    {'name':'testbook.com','display_name':'Testbook','strategy_type':'da_blitz','predictability_score':0.72,'word_count':2945,'h2_count':7,'h3_count':0,'table_count':0,'link_count':105,'faq_schema':True,'has_lastmod':False,'url_mismatch':True,'url_pattern':'/ts-eamcet-exam/test-series'},
    {'name':'sakshi.com','display_name':'Sakshi Education','strategy_type':'passive','predictability_score':0.35,'word_count':748,'h2_count':6,'h3_count':1,'table_count':0,'link_count':175,'faq_schema':False,'has_lastmod':False,'url_mismatch':True,'url_pattern':'/eamcet'},
]

KEYWORDS = [
    ('ts eamcet','exam',110000,False,False),
    ('tg eapcet','exam',90500,False,False),
    ('ts eamcet 2025 exam date','exam',18100,False,False),
    ('ts eamcet syllabus 2026','exam',14800,False,False),
    ('ts eamcet admit card 2025','admit_card',22000,False,False),
    ('ts eamcet result 2025','result',40500,False,False),
    ('ts eamcet rank card download','result',12100,False,False),
    ('ts eamcet marks vs rank','exam',9900,False,False),
    ('tg eapcet cutoff 2025','counselling',8100,False,False),
    ('ts eamcet college predictor','counselling',9900,False,False),
    ('ts eamcet counselling dates 2025','counselling',5400,True,False),
    ('ts eamcet notification 2026','exam',2900,True,True),
    ('tg eapcet result date 2025','result',6600,True,False),
    ('ts eamcet mock test 2025','mock_test',3600,True,False),
    ('tg eapcet seat allotment 2025','counselling',4400,True,False),
]

CALENDAR = [
    ('/tg-eapcet-2026','2026-03-01','CRITICAL',10,45.0,82.0,'March trigger active. ts_trend>=18. Publish before C360 March update.'),
    ('/tg-eapcet-notification-2026','2026-03-05','CRITICAL',10,38.0,79.0,'March trigger window. First-mover before C360 March refresh.'),
    ('/tg-eapcet-syllabus-2026','2026-03-05','CRITICAL',10,32.0,74.0,'Rising season. Publish before competitor March refresh.'),
    ('/tg-eapcet-admit-card-2026','2026-03-15','HIGH',46,28.0,68.0,'Shiksha April silence confirmed. 46-day uncontested window.'),
    ('/tg-eapcet-mock-test-2026','2026-03-15','HIGH',46,22.0,61.0,'Shiksha April silence. Testbook has 0 tables - beatable.'),
    ('/tg-eapcet-result-2026','2026-04-25','CRITICAL',14,55.0,88.0,'Result intent = highest CPM. Publish 2 weeks early.'),
    ('/tg-eapcet-counselling-2026','2026-06-15','CRITICAL',17,72.0,95.0,'Shiksha June silence. 30-day window before Jul 2 phase swap.'),
    ('/tg-eapcet-college-predictor','2026-06-20','CRITICAL',12,65.0,91.0,'June silence window. High intent, strong CPM.'),
    ('/tg-eapcet-seat-allotment','2026-06-20','HIGH',22,48.0,77.0,'C360 July blind spot starts Jul 1. Publish in June.'),
]

SNAPSHOTS = [
    ('careers360.com',2023,3,2,'prep_refresh'),('careers360.com',2023,5,3,'exam_peak_update'),
    ('careers360.com',2023,11,2,'off_season_build'),('careers360.com',2023,12,1,'off_season_build'),
    ('careers360.com',2024,1,2,'off_season_build'),('careers360.com',2024,3,3,'prep_refresh'),
    ('careers360.com',2024,5,4,'exam_peak_update'),('careers360.com',2024,11,2,'off_season_build'),
    ('careers360.com',2024,12,1,'off_season_build'),('careers360.com',2025,1,18,'maintenance_edit'),
    ('careers360.com',2025,3,3,'prep_refresh'),('careers360.com',2025,5,4,'exam_peak_update'),
    ('careers360.com',2023,7,0,'blind_spot'),('careers360.com',2024,7,0,'blind_spot'),('careers360.com',2025,7,0,'blind_spot'),
    ('shiksha.com',2023,1,2,'prep_refresh'),('shiksha.com',2023,3,2,'prep_refresh'),
    ('shiksha.com',2023,5,3,'exam_peak_update'),('shiksha.com',2023,7,8,'phase_swap'),
    ('shiksha.com',2024,3,3,'prep_refresh'),('shiksha.com',2024,5,4,'exam_peak_update'),
    ('shiksha.com',2024,7,6,'phase_swap'),('shiksha.com',2025,2,2,'prep_refresh'),
    ('shiksha.com',2025,5,4,'exam_peak_update'),('shiksha.com',2025,7,5,'phase_swap'),
    ('shiksha.com',2024,4,0,'april_silence'),('shiksha.com',2025,4,0,'april_silence'),
    ('shiksha.com',2024,6,0,'june_silence'),('shiksha.com',2025,6,0,'june_silence'),
]


def get_cols(conn, table):
    rows = conn.execute(text(
        "SELECT column_name FROM information_schema.columns WHERE table_name=:t ORDER BY ordinal_position"
    ), {'t': table}).fetchall()
    return {r[0] for r in rows}


def ts_extra(cols):
    """Returns (extra_col_sql, extra_val_sql, extra_upd_sql) based on what timestamp cols exist."""
    c, v, u = [], [], []
    if 'created_at' in cols:
        c.append('created_at'); v.append('NOW()')
    if 'updated_at' in cols:
        c.append('updated_at'); v.append('NOW()'); u.append('updated_at = NOW()')
    ec = (', ' + ', '.join(c)) if c else ''
    ev = (', ' + ', '.join(v)) if v else ''
    eu = (', ' + ', '.join(u)) if u else ''
    return ec, ev, eu


def seed():
    with engine.begin() as conn:

        # Introspect all table schemas upfront
        print("\n[0] Introspecting schemas...")
        comp_cols = get_cols(conn, 'competitors')
        kw_cols   = get_cols(conn, 'keywords')
        cal_cols  = get_cols(conn, 'content_calendar')
        snap_cols = get_cols(conn, 'competitor_snapshots')
        for tname, cols in [('competitors',comp_cols),('keywords',kw_cols),('content_calendar',cal_cols),('competitor_snapshots',snap_cols)]:
            has_ca = 'created_at' in cols
            has_ua = 'updated_at' in cols
            print(f"  {tname}: created_at={has_ca}, updated_at={has_ua}")

        # Clean up NULL/orphan competitor rows (FK-safe)
        print("\n[1] Cleaning up incomplete competitor rows...")
        null_ids = conn.execute(text("SELECT id FROM competitors WHERE word_count IS NULL")).fetchall()
        for (cid,) in null_ids:
            conn.execute(text("DELETE FROM ml_predictions WHERE competitor_id=:id"), {'id':cid})
            conn.execute(text("DELETE FROM competitor_snapshots WHERE competitor_id=:id"), {'id':cid})
            conn.execute(text("DELETE FROM competitors WHERE id=:id"), {'id':cid})
            print(f"  Removed id={cid}")
        if not null_ids:
            print("  No incomplete rows found.")

        # Seed competitors
        print("\n[2] Seeding competitors...")
        ec, ev, eu = ts_extra(comp_cols)
        for c in COMPETITORS:
            conn.execute(text(f"""
                INSERT INTO competitors (
                    name,display_name,strategy_type,predictability_score,
                    word_count,h2_count,h3_count,table_count,link_count,
                    faq_schema,has_lastmod,url_mismatch,url_pattern{ec}
                ) VALUES (
                    :name,:display_name,:strategy_type,:predictability_score,
                    :word_count,:h2_count,:h3_count,:table_count,:link_count,
                    :faq_schema,:has_lastmod,:url_mismatch,:url_pattern{ev}
                )
                ON CONFLICT (name) DO UPDATE SET
                    word_count=EXCLUDED.word_count, h2_count=EXCLUDED.h2_count,
                    h3_count=EXCLUDED.h3_count, table_count=EXCLUDED.table_count,
                    link_count=EXCLUDED.link_count, predictability_score=EXCLUDED.predictability_score,
                    strategy_type=EXCLUDED.strategy_type, display_name=EXCLUDED.display_name,
                    faq_schema=EXCLUDED.faq_schema, has_lastmod=EXCLUDED.has_lastmod,
                    url_mismatch=EXCLUDED.url_mismatch, url_pattern=EXCLUDED.url_pattern{eu}
            """), c)
        rows = conn.execute(text("SELECT name,word_count,table_count,predictability_score FROM competitors")).fetchall()
        print(f"  {len(rows)} competitors:")
        for r in rows:
            print(f"    {r[0]}: wc={r[1]}, tables={r[2]}, pred={r[3]}")

        # Seed keywords
        print("\n[3] Seeding keywords...")
        ec, ev, eu = ts_extra(kw_cols)
        for kw,ktype,vol,unc,surge in KEYWORDS:
            conn.execute(text(f"""
                INSERT INTO keywords (keyword,keyword_type,avg_monthly_volume,is_uncontested,is_surge_keyword{ec})
                VALUES (:kw,:ktype,:vol,:unc,:surge{ev})
                ON CONFLICT (keyword) DO UPDATE SET
                    avg_monthly_volume=EXCLUDED.avg_monthly_volume,
                    is_uncontested=EXCLUDED.is_uncontested,
                    is_surge_keyword=EXCLUDED.is_surge_keyword{eu}
            """), {'kw':kw,'ktype':ktype,'vol':vol,'unc':unc,'surge':surge})
        unc_count = conn.execute(text("SELECT COUNT(*) FROM keywords WHERE is_uncontested=true")).scalar()
        print(f"  {len(KEYWORDS)} keywords seeded, {unc_count} uncontested")

        # Seed content calendar
        print("\n[4] Seeding content calendar...")
        ec, ev, _ = ts_extra(cal_cols)
        for slug,deadline,tier,days_adv,rev_idx,strat_score,evidence in CALENDAR:
            conn.execute(text(f"""
                INSERT INTO content_calendar (
                    our_page_slug,publish_deadline,priority_tier,
                    days_advantage,revenue_index,strategic_score,
                    evidence_chain,publish_status{ec}
                ) VALUES (
                    :slug,:deadline,:tier,:days_adv,
                    :rev_idx,:strat_score,:evidence,'pending'{ev}
                )
                ON CONFLICT DO NOTHING
            """), {'slug':slug,'deadline':deadline,'tier':tier,'days_adv':days_adv,
                   'rev_idx':rev_idx,'strat_score':strat_score,'evidence':evidence})
        crit = conn.execute(text("SELECT COUNT(*) FROM content_calendar WHERE priority_tier='CRITICAL'")).scalar()
        print(f"  {len(CALENDAR)} calendar items, {crit} CRITICAL")

        # Seed competitor snapshots
        print("\n[5] Seeding competitor snapshots...")
        ec, ev, _ = ts_extra(snap_cols)
        comp_ids = {r[0]:r[1] for r in conn.execute(text("SELECT name,id FROM competitors")).fetchall()}
        from datetime import date as _date
        snap_count = 0
        for comp_name,year,month,snaps,event_type in SNAPSHOTS:
            comp_id = comp_ids.get(comp_name)
            if not comp_id:
                continue
            # Use Python date object to avoid ::date cast conflicting with f-string params
            snap_date = _date(year, month, 1)
            if month == 5: phase = 'exam_peak'
            elif month == 7: phase = 'counselling_peak'
            elif month in (3, 4): phase = 'pre_exam'
            else: phase = 'off_season'
            conn.execute(text(f"""
                INSERT INTO competitor_snapshots (
                    competitor_id,snapshot_date,snapshot_count,
                    word_count,h2_count,h3_count,table_count,link_count,
                    phase,event_type{ec}
                )
                SELECT :comp_id,:snap_date,:snaps,
                    c.word_count,c.h2_count,c.h3_count,c.table_count,c.link_count,
                    :phase,:event_type{ev}
                FROM competitors c WHERE c.id=:comp_id
                ON CONFLICT DO NOTHING
            """), {'comp_id':comp_id,'snap_date':snap_date,'snaps':snaps,
                   'phase':phase,'event_type':event_type})
            snap_count += 1
        print(f"  {snap_count} snapshot records seeded")

        # Final verification
        print("\n" + "="*55)
        print("VERIFICATION:")
        print("="*55)
        for label, query in [
            ("Competitors tracked",   "SELECT COUNT(*) FROM competitors"),
            ("Keywords total",        "SELECT COUNT(*) FROM keywords"),
            ("Uncontested keywords",  "SELECT COUNT(*) FROM keywords WHERE is_uncontested=true"),
            ("CRITICAL actions",      "SELECT COUNT(*) FROM content_calendar WHERE priority_tier='CRITICAL' AND publish_status='pending'"),
            ("Snapshot records",      "SELECT COUNT(*) FROM competitor_snapshots"),
            ("Careers360 word_count", "SELECT word_count FROM competitors WHERE name='careers360.com'"),
            ("Shiksha table_count",   "SELECT table_count FROM competitors WHERE name='shiksha.com'"),
        ]:
            val = conn.execute(text(query)).scalar()
            print(f"  {label}: {val}")
        print("="*55)
        print("Seed complete - restart backend and refresh browser")

if __name__ == '__main__':
    seed()