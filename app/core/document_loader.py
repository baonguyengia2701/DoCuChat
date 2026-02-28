from pathlib import Path
from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document
import docx2txt

from app.config import settings


SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".docx", ".doc"}


def load_document(file_path: str) -> list[Document]:
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext == ".pdf":
        loader = PyPDFLoader(str(path))
        return loader.load()
    elif ext == ".txt":
        loader = TextLoader(str(path), encoding="utf-8")
        return loader.load()
    elif ext in (".docx", ".doc"):
        text = docx2txt.process(str(path))
        return [Document(page_content=text, metadata={"source": str(path)})]
    else:
        raise ValueError(f"Unsupported file type: {ext}. Supported: {SUPPORTED_EXTENSIONS}")


def split_documents(
    documents: list[Document],
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size or settings.chunk_size,
        chunk_overlap=chunk_overlap or settings.chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_documents(documents)


def load_and_split(file_path: str) -> list[Document]:
    docs = load_document(file_path)
    return split_documents(docs)
