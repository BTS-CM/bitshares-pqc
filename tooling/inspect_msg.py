import sqlite3, json
con = sqlite3.connect('/home/oracle/.local/share/opencode/opencode.db')
con.row_factory = sqlite3.Row
cur = con.cursor()
cur.execute("SELECT data FROM message WHERE data LIKE '%deepseek%' LIMIT 3")
for r in cur.fetchall():
    j = json.loads(r['data'])
    print(json.dumps(j, indent=1)[:2500])
    print('=======')
con.close()
