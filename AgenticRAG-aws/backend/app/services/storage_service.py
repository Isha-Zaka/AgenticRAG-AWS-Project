from pathlib import Path
from uuid import uuid4
import boto3

class S3Storage:
    def __init__(self, settings):
        self.bucket = settings.s3_bucket
        self.client = boto3.client('s3', region_name=settings.aws_region)
    def save(self, name, data):
        key = f'documents/{uuid4().hex}/{Path(name).name}'
        self.client.put_object(Bucket=self.bucket, Key=key, Body=data)
        return key
    def delete(self, key):
        self.client.delete_object(Bucket=self.bucket, Key=key)
