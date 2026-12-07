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
