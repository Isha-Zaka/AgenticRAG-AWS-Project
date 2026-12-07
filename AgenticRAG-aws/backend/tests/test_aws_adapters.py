from types import SimpleNamespace
from unittest.mock import Mock
from app.services.knowledge_base_service import adapt_results
from app.services.guardrail_service import Guardrails
from app.rag.ingestion import IngestionService

def test_result_adapter_deduplicates_identity_across_search_order():
    record={'content':{'text':'Security approval is required.'},'location':{'s3Location':{'uri':'s3://bucket/documents/id/policy.txt'}},'score':0.8}
    a=adapt_results([record])[0]
    b=adapt_results([{},record])[0]
    assert a['chunk']==b['chunk'] and a['doc_id']==b['doc_id']
    assert a['source']=='policy.txt' and a['page']==0

def test_guardrail_intervention_blocks():
    g=Guardrails.__new__(Guardrails);g.id='abc';g.version='1';g.client=Mock()
    g.client.apply_guardrail.return_value={'action':'GUARDRAIL_INTERVENED'}
    assert not g.allows('example','INPUT')
    g.client.apply_guardrail.return_value={'action':'NONE'}
    assert g.allows('example','OUTPUT')

class DB:
    def __init__(self):self.state={'status':'DIRTY','job_id':None}
    def sync_state(self):return self.state.copy()
    def set_sync(self,status,job_id=None):self.state={'status':status,'job_id':job_id}

def test_sync_lifecycle():
    db=DB();kb=Mock();kb.start_sync.return_value='job1'
    service=IngestionService(None,kb,db)
    assert service.start()['status']=='SYNCING'
    kb.job.return_value={'status':'COMPLETE','statistics':{'numberOfDocumentsFailed':0}}
    assert service.status()['status']=='READY'

def test_sync_partial_failure_not_ready():
    db=DB();db.set_sync('SYNCING','job1');kb=Mock()
    kb.job.return_value={'status':'COMPLETE','statistics':{'numberOfDocumentsFailed':1}}
    assert IngestionService(None,kb,db).status()['status']=='FAILED'
