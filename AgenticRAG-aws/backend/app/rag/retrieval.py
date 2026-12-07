class Retriever:
    def __init__(self, kb): self.kb=kb
    def retrieve(self, query): return self.kb.retrieve(query)
