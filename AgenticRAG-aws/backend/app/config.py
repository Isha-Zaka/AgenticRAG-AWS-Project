from urllib.parse import quote
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra='ignore')
    aws_region: str = 'us-east-1'
    bedrock_model_id: str = 'amazon.nova-lite-v1:0'
    s3_bucket: str
    knowledge_base_id: str
    data_source_id: str
    guardrail_id: str
    guardrail_version: str = '1'
    api_token_secret: str
    database_url: str = ''
    database_host: str = ''
    database_password: str = ''
    database_user: str = 'ragadmin'
    database_name: str = 'rag'
    max_searches: int = 3
    top_k: int = 5

    def db_url(self):
        if self.database_url:
            return self.database_url
        return (f'postgresql://{quote(self.database_user, safe="")}:'
                f'{quote(self.database_password, safe="")}@{self.database_host}:5432/'
                f'{self.database_name}?sslmode=verify-full&sslrootcert=/etc/ssl/certs/rds-global.pem')
