import json
import logging
from uuid import UUID
from fastapi import APIRouter, Depends, Request, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage
from app.api.auth import current_user
from app.rag.ingestion import MAX_BYTES
from app.services.guardrail_service import BLOCKED

router=APIRouter(prefix='/api')
class ChatRequest(BaseModel):
    thread_id: UUID
    message: str=Field(min_length=1,max_length=4000)

def config(user,thread):
    return {'configurable':{'thread_id':f'{user}:{thread}'},'recursion_limit':30}

def require_ready(request):
    if request.app.state.ingestion.status()['status']!='READY':
        raise HTTPException(409,'Sync the Knowledge Base and wait for READY before chatting.')

def blocked(): return {'answer':BLOCKED,'citations':[],'trace':['input_guardrail'],'attempts':0}

@router.get('/documents')
def documents(request:Request,user=Depends(current_user)):
    return request.app.state.db.list_documents()
@router.get('/sync')
def sync_status(request:Request,user=Depends(current_user)):
    with request.app.state.db.exclusive(): return request.app.state.ingestion.status()
@router.post('/sync')
def sync(request:Request,user=Depends(current_user)):
    with request.app.state.db.exclusive(): return request.app.state.ingestion.start()
@router.post('/documents')
def upload(request:Request,file:UploadFile=File(...),user=Depends(current_user)):
    try:
        with request.app.state.db.exclusive():
            return request.app.state.ingestion.ingest(file.filename or '',file.file.read(MAX_BYTES+1))
    except ValueError as e: raise HTTPException(400,str(e))
@router.delete('/documents/{doc_id}')
def delete(doc_id:UUID,request:Request,user=Depends(current_user)):
    with request.app.state.db.exclusive():
        if not request.app.state.ingestion.delete(str(doc_id)): raise HTTPException(404,'Document not found')
    return {'deleted':True}
@router.get('/chat/{thread_id}')
def history(thread_id:UUID,request:Request,user=Depends(current_user)):
    state=request.app.state.graph.get_state(config(user,thread_id)).values
    return [{'role':m.type,'content':m.content} for m in state.get('messages',[]) if m.type in ('human','ai')]
@router.post('/chat')
def chat(body:ChatRequest,request:Request,user=Depends(current_user)):
    with request.app.state.db.exclusive():
        if not request.app.state.guardrails.allows(body.message,'INPUT'): return blocked()
        require_ready(request)
        state=request.app.state.graph.invoke({'messages':[HumanMessage(content=body.message)]},config(user,body.thread_id))
    return {k:state[k] for k in ('answer','citations','trace','attempts')}
@router.post('/chat/stream')
def stream(body:ChatRequest,request:Request,user=Depends(current_user)):
    def event(data): return 'data: '+json.dumps(data)+'\n\n'
    def events():
        with request.app.state.db.exclusive():
            try:
                if not request.app.state.guardrails.allows(body.message,'INPUT'):
                    yield event({'type':'node','node':'input_guardrail'})
                    yield event({'type':'answer',**blocked()}); return
                require_ready(request)
                for update in request.app.state.graph.stream({'messages':[HumanMessage(content=body.message)]},config(user,body.thread_id),stream_mode='updates'):
                    for node,value in update.items():
                        yield event({'type':'node','node':node})
                        if node=='answer': yield event({'type':'answer','answer':value['answer'],'citations':value['citations']})
            except HTTPException as exc: yield event({'type':'error','message':exc.detail})
            except Exception:
                logging.exception('Agent execution failed')
                yield event({'type':'error','message':'Agent execution failed; inspect backend logs.'})
    return StreamingResponse(events(),media_type='text/event-stream',headers={'Cache-Control':'no-cache','X-Accel-Buffering':'no'})
