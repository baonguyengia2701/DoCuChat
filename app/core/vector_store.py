from langchain_community.vectorstores import Chroma
from langchain.schema import Document

from app.config import settings
from app.core.embeddings import get_embedding_model


_vector_store: Chroma | None = None


def get_vector_store() -> Chroma:
    global _vector_store
    if _vector_store is None:
        _vector_store = Chroma(
            persist_directory=str(settings.chroma_path),
            embedding_function=get_embedding_model(),
            collection_name="docuchat",
        )
    return _vector_store


def add_documents(documents: list[Document], collection_name: str | None = None) -> None:
    store = get_vector_store()
    store.add_documents(documents)


def similarity_search(query: str, k: int | None = None) -> list[Document]:
    store = get_vector_store()
    return store.similarity_search(query, k=k or settings.top_k)


def similarity_search_with_scores(
    query: str, k: int | None = None
) -> list[tuple[Document, float]]:
    store = get_vector_store()
    return store.similarity_search_with_score(query, k=k or settings.top_k)


def get_document_count() -> int:
    store = get_vector_store()
    return store._collection.count()


def clear_store() -> None:
    global _vector_store
    store = get_vector_store()
    store.delete_collection()
    _vector_store = None
