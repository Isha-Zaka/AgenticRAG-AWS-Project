from psycopg_pool import ConnectionPool
from psycopg.rows import dict_row

class Database:
    def __init__(self, url):
        self.pool = ConnectionPool(url, min_size=1, max_size=8, kwargs={'autocommit':True,'row_factory':dict_row,'prepare_threshold':0}, open=False)
        self.pool.open(wait=True)
        with self.pool.connection() as c:
            c.execute("CREATE TABLE IF NOT EXISTS documents (id text PRIMARY KEY, name text NOT NULL, storage_key text NOT NULL, chunks int NOT NULL, created_at timestamptz DEFAULT now())")
    def list_documents(self):
        with self.pool.connection() as c:
            return c.execute('SELECT id,name,chunks,created_at FROM documents ORDER BY created_at DESC').fetchall()
    def add_document(self, id, name, key, chunks):
        with self.pool.connection() as c:
            c.execute('INSERT INTO documents(id,name,storage_key,chunks) VALUES (%s,%s,%s,%s)', (id,name,key,chunks))
    def get_document(self, id):
        with self.pool.connection() as c:
            return c.execute('SELECT * FROM documents WHERE id=%s',(id,)).fetchone()
    def delete_document(self, id):
        with self.pool.connection() as c:
            c.execute('DELETE FROM documents WHERE id=%s',(id,))
    def init_sync(self):
        with self.pool.connection() as c:
            c.execute("CREATE TABLE IF NOT EXISTS kb_sync (id int PRIMARY KEY, status text NOT NULL, job_id text)")
            c.execute("INSERT INTO kb_sync VALUES (1,'DIRTY',NULL) ON CONFLICT DO NOTHING")
    def sync_state(self):
        with self.pool.connection() as c:
            return c.execute('SELECT status,job_id FROM kb_sync WHERE id=1').fetchone()
    def set_sync(self,status,job_id=None):
        with self.pool.connection() as c:
            c.execute('UPDATE kb_sync SET status=%s, job_id=%s WHERE id=1',(status,job_id))
    def exclusive(self):
        from contextlib import contextmanager
        @contextmanager
        def locked():
            with self.pool.connection() as c:
                c.execute('SELECT pg_advisory_lock(7123901)')
                try: yield
                finally: c.execute('SELECT pg_advisory_unlock(7123901)')
        return locked()
