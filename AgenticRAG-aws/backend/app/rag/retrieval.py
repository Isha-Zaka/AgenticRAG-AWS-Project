class Retriever:
    def __init__(self, vectors, k):
        self.vectors,self.k=vectors,k
    def retrieve(self, query):
        return self.vectors.search(query,self.k)
