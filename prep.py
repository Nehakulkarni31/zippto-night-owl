"""Run cleaning SQL, answer the 12 questions, export data for the dashboard."""
import duckdb, json, re
db = duckdb.connect()
db.execute(open('sql/clean.sql').read())
ans = {}
for block in re.split(r'^-- (?=Q\d)', open('sql/questions.sql').read(), flags=re.M)[1:]:
    q, sql = block.split('\n', 1)
    df = db.execute(sql).df()
    ans[q] = {'sql': sql.strip(), 'result': df.to_dict('records')}
    print(q, ans[q]['result'])
json.dump(ans, open('out/answers.json', 'w'), indent=1, default=str)
db.execute("COPY orders TO 'data/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)")
db.execute("COPY store_nights TO 'data/store_nights.csv' (HEADER)")
counts = {t: db.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in ['raw','dedup','valid','refunds','orders']}
checks = {
 'city_variants_fixed': "SELECT count(*) FROM raw WHERE city NOT IN ('Bengaluru','Mumbai','Gurugram','Hyderabad')",
 'exact_duplicate_rows': "SELECT count(*)-(SELECT count(*) FROM (SELECT DISTINCT * FROM raw)) FROM raw",
 'test_rows_raw': "SELECT count(*) FROM raw WHERE is_test",
 'test_rows_after_dedup': "SELECT count(*) FROM dedup WHERE is_test",
 'refund_rows': "SELECT count(*) FROM valid WHERE status='REFUNDED'",
 'cancelled_rows': "SELECT count(*) FROM valid WHERE status='CANCELLED'",
 'empty_store_nights': "SELECT count(*) FROM store_nights s WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.night AND o.store_id=s.store_id AND o.ts::DATE=s.night_date)",
 'night_orders_at_non_night_stores': "SELECT count(*) FROM orders WHERE night AND post AND store_id NOT IN (SELECT store_id FROM store_nights)",
}
counts.update({k: db.execute(v).fetchone()[0] for k, v in checks.items()})
counts['night_cm_if_refunds_deducted'] = db.execute("SELECT (sum(net_revenue-rider_cost-packaging-refund)-(SELECT sum(store_cost) FROM store_nights))/count(*) FROM orders WHERE post AND night").fetchone()[0]
json.dump(counts, open('out/quality.json', 'w'), indent=1); print(counts)
