from pydantic import BaseModel
from langchain_core.messages import AIMessage, SystemMessage, HumanMessage
from app.agent import prompts

class Grade(BaseModel):
    sufficient: bool

class GroundedAnswer(BaseModel):
    text: str
    citation_ids: list[int]

def evidence(docs):
    return '\n\n'.join(f"[{i}] {d['source']} page {d['page']} chunk {d['chunk']}\n{d['text']}" for i,d in enumerate(docs,1))

class Nodes:
    def __init__(self,llm,retriever):
        self.llm,self.retriever=llm,retriever
    def analyze(self,s):
        query=self.llm.invoke([SystemMessage(content=prompts.ANALYZE),*s['messages'][-9:]]).content
        return {'question':s['messages'][-1].content,'query':str(query),'attempts':0,'documents':[],'sufficient':False,'citations':[],'answer':'','trace':['analyze']}
    def retrieve(self,s):
        docs=self.retriever.retrieve(s['query'])
        # Accumulate unique chunks across bounded searches.
        merged={(d['doc_id'],d['chunk']):d for d in [*s['documents'],*docs]}
        return {'documents':list(merged.values()),'attempts':s['attempts']+1,'trace':s['trace']+['retrieve']}
    def grade(self,s):
        ok=False
        if s['documents']:
            result=self.llm.with_structured_output(Grade).invoke([SystemMessage(content=prompts.GRADE),HumanMessage(content=f"Question: {s['question']}\nEvidence:\n{evidence(s['documents'])}")])
            ok=result.sufficient
        return {'sufficient':ok,'trace':s['trace']+['grade']}
    def rewrite(self,s):
        q=self.llm.invoke([SystemMessage(content=prompts.REWRITE),HumanMessage(content=f"Question: {s['question']}\nPrevious query: {s['query']}\nEvidence:\n{evidence(s['documents'])}")]).content
        return {'query':str(q),'trace':s['trace']+['rewrite']}
    def answer(self,s):
        if not s['sufficient']:
            text='I could not find sufficient evidence in the available company documents.'
            citations=[]
        else:
            result=self.llm.with_structured_output(GroundedAnswer).invoke([SystemMessage(content=prompts.ANSWER),HumanMessage(content=f"Question: {s['question']}\nStandalone query: {s['query']}\nEvidence:\n{evidence(s['documents'])}")])
            ids=sorted(set(i for i in result.citation_ids if 1<=i<=len(s['documents'])))
            text=result.text if ids else 'I could not produce an answer with valid source references.'
            citations=[{'id':i,**s['documents'][i-1]} for i in ids]
        return {'answer':text,'citations':citations,'messages':[AIMessage(content=text)],'trace':s['trace']+['answer']}
