import sqlite3, json, re, time, sys

DB = '/home/oracle/.local/share/opencode/opencode.db'
con = sqlite3.connect(DB)
con.row_factory = sqlite3.Row
cur = con.cursor()

# Keywords for the breach/key-cleanup conversation
kw = re.compile(
    r'(deepseek.*(breach|leak|exposed|key|token|ghp|github|clean|revoke|rotate|compromised)|'
    r'breach|exposed.?key|clean.?up|cleanup|rotate.?(the|key|token)|revoke|compromised|'
    r'leaked.?key|key.?leak|ghp_|github_pat_|suspected.?breach|mcp.*upload|upload.*mcp|'
    r'litepresence.*github|github.*litepresence|bitshares-core.*upload|upload.*bitshares-core)',
    re.I)

# Step 1: find DeepSeek sessions
cur.execute("SELECT DISTINCT session_id FROM message WHERE data LIKE '%deepseek%'")
ds_sessions = [r['session_id'] for r in cur.fetchall()]
print(f'DeepSeek sessions: {len(ds_sessions)}')
placeholders = ','.join('?'*len(ds_sessions))

# Step 2: get session titles + time range for context
cur.execute(f"SELECT id, title, time_created FROM session WHERE id IN ({placeholders}) ORDER BY time_created", ds_sessions)
sessions = {}
for r in cur.fetchall():
    sessions[r['id']] = {'title': r['title'], 'ts': r['time_created']}

# Step 3: scan parts of DeepSeek sessions for keywords + print surrounding context
cur.execute(f"SELECT id, session_id, message_id, time_created, data FROM part WHERE session_id IN ({placeholders}) ORDER BY time_created", ds_sessions)
parts = cur.fetchall()
print(f'DeepSeek parts: {len(parts)}')

hits = []
for p in parts:
    d = p['data'] or ''
    if kw.search(d):
        sid = p['session_id']
        info = sessions.get(sid, {})
        hits.append({
            'part_id': p['id'],
            'session': sid,
            'title': info.get('title'),
            'ts': p['time_created'],
            'data': d,
        })

print(f'Keyword hits: {len(hits)}')
for h in hits:
    ts = h['ts']
    print(f"\n=== part={h['part_id']} session={h['session']} title={h['title']!r} ts={ts} ({time.strftime('%Y-%m-%d %H:%M', time.localtime(ts/1000))}) ===")
    # Print text content if it's a text part, else summarize
    try:
        j = json.loads(h['data'])
        if j.get('type') == 'text':
            print('TEXT:', j.get('text','')[:1500])
        elif j.get('type') == 'tool':
            print(f'TOOL {j.get("tool")}: state={j.get("state",{}).get("status")}')
            inp = j.get('state',{}).get('input',{})
            if isinstance(inp, dict):
                for k,v in inp.items():
                    if isinstance(v,str) and kw.search(v):
                        print(f'  input[{k}]: {v[:500]}')
            out = j.get('state',{}).get('output','')
            if isinstance(out,str) and kw.search(out):
                print(f'  output: {out[:800]}')
        else:
            print('RAW:', h['data'][:800])
    except Exception as e:
        print('RAW:', h['data'][:800])

con.close()
