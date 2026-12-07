from pathlib import Path
from uuid import uuid4
from fastapi import HTTPException

ALLOWED={'.pdf','.docx','.txt','.md'}
MAX_BYTES=10*1024*1024

class IngestionService:
    def __init__(self,storage,kb,db):
        self.storage,self.kb,self.db=storage,kb,db
    def status(self):
        state=self.db.sync_state()
        if state['job_id'] and state['status']=='SYNCING':
            job=self.kb.job(state['job_id'])
            status=job['status']
            if status=='COMPLETE':
                status='FAILED' if job.get('statistics',{}).get('numberOfDocumentsFailed',0) else 'READY'
            elif status in ('FAILED','STOPPED'): status='FAILED'
            else: status='SYNCING'
            self.db.set_sync(status,state['job_id'])
            state=self.db.sync_state()
        return state
    def start(self):
        if self.status()['status']=='SYNCING':
            return self.status()
        self.db.set_sync('DIRTY')
        job_id=self.kb.start_sync()
        self.db.set_sync('SYNCING',job_id)
        return self.db.sync_state()
    def ensure_idle(self):
        if self.status()['status']=='SYNCING':
            raise HTTPException(409,'Knowledge Base is syncing. Retry when complete.')
    def ingest(self,name,data):
        name=Path(name).name
        if Path(name).suffix.lower() not in ALLOWED or not data or len(data)>MAX_BYTES:
            raise ValueError('Use PDF, DOCX, TXT or MD, up to 10 MiB')
        self.ensure_idle()
        self.db.set_sync('DIRTY')
        key=self.storage.save(name,data)
        doc_id=str(uuid4())
        try: self.db.add_document(doc_id,name,key,0)
        except Exception:
            self.storage.delete(key)
            raise
        # Explicit sync button batches changes, avoids holding HTTP requests open.
        return {'id':doc_id,'name':name,'chunks':0,'status':'DIRTY'}
    def delete(self,doc_id):
        self.ensure_idle()
        doc=self.db.get_document(doc_id)
        if not doc: return False
        self.db.set_sync('DIRTY')
        self.storage.delete(doc['storage_key'])
        self.db.delete_document(doc_id)
        return True
