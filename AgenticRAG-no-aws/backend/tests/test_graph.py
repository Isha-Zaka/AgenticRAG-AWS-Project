from types import SimpleNamespace
from langgraph.checkpoint.memory import MemorySaver
from langchain_core.messages import HumanMessage, AIMessage
from app.agent.graph import build_graph
from app.agent.nodes import Grade, GroundedAnswer

class FakeModel:
    def __init__(self, grades): self.grades=iter(grades)
    def invoke(self,messages): return AIMessage(content='deployment approvals')
    def with_structured_output(self,schema):
        return SimpleNamespace(invoke=lambda messages: Grade(sufficient=next(self.grades)) if schema is Grade else GroundedAnswer(text='Security approval [1]',citation_ids=[1]))
class FakeRetriever:
    def retrieve(self,q): return [{'doc_id':'one','chunk':1,'source':'policy.txt','page':0,'text':'Security approval required','score':0.9}]
def run(grades):
    g=build_graph(FakeModel(grades),FakeRetriever(),MemorySaver())
    return g.invoke({'messages':[HumanMessage(content='What approvals?')]},{'configurable':{'thread_id':'test'}})
def test_retry_then_answer():
    state=run([False,True]);assert state['attempts']==2;assert 'rewrite' in state['trace'];assert state['citations'][0]['source']=='policy.txt'
def test_bounded_failure():
    state=run([False,False,False]);assert state['attempts']==3;assert not state['citations'];assert 'sufficient evidence' in state['answer']
