from langchain_openai import OpenAIEmbeddings

def create_embeddings(settings):
    return OpenAIEmbeddings(model=settings.openai_embedding_model,
                            api_key=settings.openai_api_key, dimensions=1536)
