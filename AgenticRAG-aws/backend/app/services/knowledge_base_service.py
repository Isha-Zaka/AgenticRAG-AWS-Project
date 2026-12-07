import hashlib
from urllib.parse import unquote
import boto3

class KnowledgeBase:
    def __init__(self, settings):
        self.id = settings.knowledge_base_id
        self.source = settings.data_source_id
        self.k = settings.top_k
        self.runtime = boto3.client('bedrock-agent-runtime', region_name=settings.aws_region)
        self.control = boto3.client('bedrock-agent', region_name=settings.aws_region)
    def start_sync(self):
        return self.control.start_ingestion_job(knowledgeBaseId=self.id, dataSourceId=self.source)['ingestionJob']['ingestionJobId']
    def job(self, job_id):
        return self.control.get_ingestion_job(knowledgeBaseId=self.id, dataSourceId=self.source, ingestionJobId=job_id)['ingestionJob']
    def retrieve(self, query):
        results = self.runtime.retrieve(knowledgeBaseId=self.id, retrievalQuery={'text':query},
            retrievalConfiguration={'vectorSearchConfiguration':{'numberOfResults':self.k}})['retrievalResults']
        return adapt_results(results)

def adapt_results(results):
    docs=[]
    for item in results:
        text=item.get('content',{}).get('text','')
        uri=item.get('location',{}).get('s3Location',{}).get('uri','')
        if not text or not uri: continue
        source=unquote(uri.rsplit('/',1)[-1])
        meta=item.get('metadata',{})
        try: page=int(meta.get('x-amz-bedrock-kb-document-page-number',0))
        except (ValueError,TypeError): page=0
        # Stable identity across repeated queries, independent of result ordering.
        chunk=int(hashlib.sha256(text.encode()).hexdigest()[:12],16)
        docs.append(dict(doc_id=uri,source=source,page=page,chunk=chunk,text=text,score=item.get('score'),uri=uri))
    return docs
