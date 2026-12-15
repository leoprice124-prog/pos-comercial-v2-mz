import os, sqlite3
def get_auth_db():
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url: return sqlite3.connect("contas_lojas_v2.db", check_same_thread=False)
    import psycopg2
    class PgConn:
        def __init__(self, u): self.c = psycopg2.connect(u); self.c.autocommit = True
        def execute(self, sql, params=()):
            q = sql.replace("?", "%s").replace("INSERT OR IGNORE INTO chaves_usadas VALUES (?,?,?)", "INSERT INTO chaves_usadas VALUES (%s,%s,%s) ON CONFLICT (chave) DO NOTHING").replace("INTEGER PRIMARY KEY", "SERIAL PRIMARY KEY")
            cur = self.c.cursor(); cur.execute(q, params); return cur
        def commit(self): pass
    return PgConn(url)
