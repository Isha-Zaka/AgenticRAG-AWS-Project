from uuid import uuid4
from qdrant_client import QdrantClient, models

class VectorStore:
    def __init__(self, settings, embeddings):
        self.client = QdrantClient(url=settings.qdrant_url, timeout=30)
        self.collection = settings.collection
        self.embeddings = embeddings
        if not self.client.collection_exists(self.collection):
            self.client.create_collection(self.collection, vectors_config=models.VectorParams(size=1536, distance=models.Distance.COSINE))

    def index(self, doc_id, chunks):
        for start in range(0, len(chunks), 64):
            batch = chunks[start:start+64]
            vectors = self.embeddings.embed_documents([c['text'] for c in batch])
            self.client.upsert(self.collection, points=[models.PointStruct(id=str(uuid4()), vector=v, payload={**c, 'doc_id':doc_id}) for c,v in zip(batch,vectors)], wait=True)

    def search(self, query, k=5):
        result = self.client.query_points(collection_name=self.collection,
            query=self.embeddings.embed_query(query), limit=k, with_payload=True)
        return [{**p.payload, 'score':p.score} for p in result.points]

    def delete(self, doc_id):
        self.client.delete(self.collection, points_selector=models.FilterSelector(filter=models.Filter(must=[models.FieldCondition(key='doc_id', match=models.MatchValue(value=doc_id))])), wait=True)

    def close(self):
        self.client.close()
