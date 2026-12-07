from contextlib import asynccontextmanager
from fastapi import FastAPI
from langgraph.checkpoint.postgres import PostgresSaver
from app.config import Settings
from app.services.database import Database
from app.services.llm_service import create_llm
from app.services.storage_service import S3Storage
from app.services.knowledge_base_service import KnowledgeBase
from app.services.guardrail_service import Guardrails
from app.rag.ingestion import IngestionService
from app.rag.retrieval import Retriever
from app.agent.graph import build_graph
from app.api.routes import router

@asynccontextmanager
async def lifespan(app):
    s=Settings(); app.state.settings=s
    db=Database(s.db_url())
    try:
        db.init_sync()
        saver=PostgresSaver(db.pool); saver.setup()
        kb=KnowledgeBase(s)
        app.state.db=db
        app.state.guardrails=Guardrails(s)
        app.state.ingestion=IngestionService(S3Storage(s),kb,db)
        app.state.graph=build_graph(create_llm(s),Retriever(kb),saver,s.max_searches,app.state.guardrails)
        yield
    finally: db.pool.close()

app=FastAPI(title='Enterprise Agentic RAG — AWS Traditional',lifespan=lifespan)
app.include_router(router)
@app.get('/health')
def health(): return {'status':'ok'}
