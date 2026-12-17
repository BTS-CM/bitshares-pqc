import sqlite3, json, re, time

DB = '/home/oracle/.local/share/opencode/opencode.db'
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
cur = con.cursor()

# Dec 15 2026 approx epoch ms (Oct 15 2026 = 1792072268 s; +61 days)
# Let's just list all DeepSeek sessions with dates so we can pick the Dec 15 one
cur.execute("SELECT DISTINCT session_id FROM message WHERE data LIKE '%deepseek%'")
ds_sessions = [r['session_id'] for r in cur.fetchall()]
placeholders = ','.join('?'*len(ds_sessions))

cur.execute(f"SELECT id, title, time_created FROM session WHERE id IN ({placeholders}) ORDER BY time_created", ds_sessions)
print('=== All DeepSeek sessions (date sorted) ===')
for r in cur.fetchall():
    print(f"  {r['id']}  ts={r['time_created']} ({time.strftime('%Y-%m-%d %H:%M', time.localtime(r['time_created']/1000))})  title={r['title']!r}")

con.close()
