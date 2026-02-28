from collections.abc import AsyncIterator

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.chains import ConversationalRetrievalChain
from langchain.memory import ConversationBufferWindowMemory
from langchain.prompts import PromptTemplate
from langchain.callbacks import AsyncIteratorCallbackHandler

from app.config import settings
from app.core.vector_store import get_vector_store


SYSTEM_TEMPLATE = """You are DocuChat AI, an intelligent assistant that answers questions 
based on the provided documents. Use the following context to answer the question.

Rules:
- Only answer based on the provided context. If the answer is not in the context, say so clearly.
- Cite the source document and page number when possible.
- Be concise but thorough.
- If the question is unclear, ask for clarification.

Context:
{context}

Chat History:
{chat_history}

Question: {question}

Answer:"""

QA_PROMPT = PromptTemplate(
    template=SYSTEM_TEMPLATE,
    input_variables=["context", "chat_history", "question"],
)


_sessions: dict[str, ConversationBufferWindowMemory] = {}


def _get_memory(session_id: str) -> ConversationBufferWindowMemory:
    if session_id not in _sessions:
        _sessions[session_id] = ConversationBufferWindowMemory(
            memory_key="chat_history",
            return_messages=True,
            output_key="answer",
            k=10,
        )
    return _sessions[session_id]


def get_qa_chain(session_id: str = "default") -> ConversationalRetrievalChain:
    llm = ChatGoogleGenerativeAI(
        model=settings.llm_model,
        google_api_key=settings.google_api_key,
        temperature=0.2,
        streaming=False,
    )

    retriever = get_vector_store().as_retriever(
        search_type="similarity",
        search_kwargs={"k": settings.top_k},
    )

    memory = _get_memory(session_id)

    return ConversationalRetrievalChain.from_llm(
        llm=llm,
        retriever=retriever,
        memory=memory,
        combine_docs_chain_kwargs={"prompt": QA_PROMPT},
        return_source_documents=True,
        verbose=False,
    )


async def get_streaming_chain(session_id: str = "default") -> tuple[ConversationalRetrievalChain, AsyncIteratorCallbackHandler]:
    callback = AsyncIteratorCallbackHandler()

    llm = ChatGoogleGenerativeAI(
        model=settings.llm_model,
        google_api_key=settings.google_api_key,
        temperature=0.2,
        streaming=True,
        callbacks=[callback],
    )

    retriever = get_vector_store().as_retriever(
        search_type="similarity",
        search_kwargs={"k": settings.top_k},
    )

    memory = _get_memory(session_id)

    chain = ConversationalRetrievalChain.from_llm(
        llm=llm,
        retriever=retriever,
        memory=memory,
        combine_docs_chain_kwargs={"prompt": QA_PROMPT},
        return_source_documents=True,
        verbose=False,
    )

    return chain, callback


def ask(question: str, session_id: str = "default") -> dict:
    chain = get_qa_chain(session_id)
    result = chain.invoke({"question": question})

    sources = []
    for doc in result.get("source_documents", []):
        sources.append({
            "content": doc.page_content[:200],
            "source": doc.metadata.get("source", "Unknown"),
            "page": doc.metadata.get("page", "N/A"),
        })

    return {
        "answer": result["answer"],
        "sources": sources,
        "session_id": session_id,
    }


def clear_session(session_id: str = "default") -> None:
    if session_id in _sessions:
        del _sessions[session_id]


def list_sessions() -> list[str]:
    return list(_sessions.keys())
