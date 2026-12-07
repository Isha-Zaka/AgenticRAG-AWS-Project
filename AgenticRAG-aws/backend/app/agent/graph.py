from langgraph.graph import StateGraph, START, END
from app.agent.state import AgentState
from app.agent.nodes import Nodes

def build_graph(llm,retriever,checkpointer,max_searches=3,guardrails=None):
    nodes=Nodes(llm,retriever,guardrails)
    g=StateGraph(AgentState)
    for name in ('analyze','retrieve','grade','rewrite','answer'):
        g.add_node(name,getattr(nodes,name))
    g.add_edge(START,'analyze')
    g.add_edge('analyze','retrieve')
    g.add_edge('retrieve','grade')
    def route(s):
        return 'answer' if s['sufficient'] or s['attempts']>=max_searches else 'rewrite'
    g.add_conditional_edges('grade',route,{'answer':'answer','rewrite':'rewrite'})
    g.add_edge('rewrite','retrieve')
    g.add_edge('answer',END)
    return g.compile(checkpointer=checkpointer)
