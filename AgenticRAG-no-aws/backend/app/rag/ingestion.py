from pathlib import Path
from uuid import uuid4
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

ALLOWED = {'.pdf','.docx','.txt','.md'}
MAX_BYTES = 10 * 1024 * 1024

def parse_chunks(path, name):
    ext = Path(name).suffix.lower()
    if ext not in ALLOWED:
        raise ValueError('Unsupported document type')
    loader = PyPDFLoader(str(path)) if ext == '.pdf' else Docx2txtLoader(str(path)) if ext == '.docx' else TextLoader(str(path), encoding='utf-8')
    docs = loader.load()
    parts = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150).split_documents(docs)
    return [{'text':d.page_content,'source':name,'page':d.metadata.get('page',-1)+1,'chunk':i+1} for i,d in enumerate(parts) if d.page_content.strip()]

class IngestionService:
    # AWS lesson 5: replace parsing, chunking, embeddings and indexing with Knowledge Bases sync.
    def __init__(self, storage, vectors, db):
        self.storage,self.vectors,self.db=storage,vectors,db
    def ingest(self,name,data):
        name=Path(name).name
        if Path(name).suffix.lower() not in ALLOWED or not data or len(data)>MAX_BYTES:
            raise ValueError('Use PDF, DOCX, TXT or MD, up to 10 MiB')
        path=self.storage.save(name,data)
        doc_id=str(uuid4())
        try:
            chunks=parse_chunks(path,name)
            if not chunks: raise ValueError('No extractable text; scanned PDFs require OCR')
            self.vectors.index(doc_id,chunks)
            self.db.add_document(doc_id,name,path.name,len(chunks))
        except Exception:
            try: self.vectors.delete(doc_id)
            finally: self.storage.delete(path.name)
            raise
        return {'id':doc_id,'name':name,'chunks':len(chunks)}
    def delete(self,doc_id):
        doc=self.db.get_document(doc_id)
        if not doc: return False
        self.vectors.delete(doc_id)
        self.storage.delete(doc['storage_key'])
        self.db.delete_document(doc_id)
        return True
