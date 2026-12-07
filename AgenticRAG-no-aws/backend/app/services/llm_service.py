from langchain_groq import ChatGroq


def create_llm(settings):
    return ChatGroq(model=settings.openai_model, api_key=settings.GROQ_API_KEY,
                      temperature=0, timeout=45, max_retries=2)
