from langchain_openai import ChatOpenAI

def create_llm(settings):
    return ChatOpenAI(model=settings.openai_model, api_key=settings.openai_api_key,
                      temperature=0, timeout=45, max_retries=2)
