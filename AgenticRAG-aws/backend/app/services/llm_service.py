from langchain_aws import ChatBedrockConverse
from botocore.config import Config

def create_llm(settings):
    return ChatBedrockConverse(model=settings.bedrock_model_id,
        region_name=settings.aws_region, temperature=0,
        config=Config(connect_timeout=10, read_timeout=90, retries={'max_attempts': 2, 'mode': 'standard'}))
