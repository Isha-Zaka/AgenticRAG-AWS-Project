from langchain_openai import ChatOpenAI
from langchain_aws import ChatBedrockConverse


def create_llm(settings):

    if settings.llm_provider == "bedrock":
        return ChatBedrockConverse(
            model=settings.bedrock_model_id,
            region_name=settings.aws_region,
            temperature=0
        )

    if settings.llm_provider == "openai":
        return ChatOpenAI(
            model=settings.openai_model,
            api_key=settings.openai_api_key,
            temperature=0,
            timeout=45,
            max_retries=2
        )

    raise ValueError("Unsupported LLM provider")
