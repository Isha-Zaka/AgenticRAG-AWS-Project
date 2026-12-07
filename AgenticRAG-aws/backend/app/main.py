from contextlib import asynccontextmanager
import time
from fastapi import FastAPI
from langgraph.checkpoint.postgres import PostgresSaver
from app.config import Settings
from app.services.database import Database
from app.services.llm_service import create_llm
from app.services.embedding_service import create_embeddings
from app.services.storage_service import LocalStorage
from app.services.vector_service import VectorStore
from app.rag.ingestion import IngestionService
from app.rag.retrieval import Retriever
from app.agent.graph import build_graph
from app.api.routes import router

@asynccontextmanager
async def lifespan(app):
    s=Settings()
    app.state.settings=s
    db=Database(s.database_url)
    try:
        for attempt in range(20):
            try:
                vectors=VectorStore(s,create_embeddings(s)); break
            except Exception:
                if attempt==19: raise
                time.sleep(2)
        try:
            saver=PostgresSaver(db.pool)
            saver.setup()
            app.state.db=db
            app.state.ingestion=IngestionService(LocalStorage(s.document_dir),vectors,db)
            app.state.graph=build_graph(create_llm(s),Retriever(vectors,s.top_k),saver,s.max_searches)
            yield
        finally: vectors.close()
    finally: db.pool.close()

app=FastAPI(title='Enterprise Agentic RAG',lifespan=lifespan)
app.include_router(router)
@app.get('/health')
def health(): return {'status':'ok'}
