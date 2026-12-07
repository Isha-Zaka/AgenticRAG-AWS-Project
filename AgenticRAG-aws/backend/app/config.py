from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")
    groq_api_key: str
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    aws_region: str = "us-east-1"
    bedrock_model_id: str = "amazon.nova-lite-v1:0"
    llm_provider: str = "bedrock"
    database_url: str = "postgresql://rag:localrag@localhost:5432/rag"
    qdrant_url: str = "http://localhost:6333"
    document_dir: str = "./data/documents"
    api_token_secret: str
    collection: str = "enterprise_openai_1536"
    max_searches: int = 3
    top_k: int = 5
