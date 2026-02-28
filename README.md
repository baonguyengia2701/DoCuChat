# DocuChat AI — Intelligent Document Q&A System

An end-to-end **RAG (Retrieval-Augmented Generation)** application that lets users upload documents (PDF, DOCX, TXT) and ask natural language questions with cited, context-aware answers.

Built with **LangChain**, **Google Gemini**, **HuggingFace Embeddings**, **ChromaDB**, **FastAPI**, and **Streamlit**.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-green?logo=fastapi)
![LangChain](https://img.shields.io/badge/LangChain-0.3+-orange)
![Docker](https://img.shields.io/badge/Docker-Ready-blue?logo=docker)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────┐
│                        Streamlit UI (:8501)                      │
│                    Upload files / Chat interface                 │
└────────────────────────────┬─────────────────────────────────────┘
                             │ HTTP (REST API)
┌────────────────────────────▼─────────────────────────────────────┐
│                      FastAPI Backend (:8000)                      │
│                /api/v1/upload  /api/v1/ask  /api/v1/ask/stream   │
└──┬──────────────────┬──────────────────┬─────────────────────────┘
   │                  │                  │
   ▼                  ▼                  ▼
┌────────┐    ┌──────────────┐    ┌─────────────┐
│Document│    │  HuggingFace │    │Google Gemini │
│ Loader │    │  Embeddings  │    │  (2.0-flash) │
│(LangCh)│    │(sentence-tr) │    │              │
└───┬────┘    └──────┬───────┘    └──────┬───────┘
    │                │                   │
    ▼                ▼                   │
┌────────┐    ┌──────────────┐           │
│  Text  │    │   ChromaDB   │◄──────────┘
│Splitter│───►│ Vector Store │  similarity search
└────────┘    └──────────────┘  + LLM generation
```

### RAG Pipeline Flow

1. **Document Ingestion** — Upload PDF/DOCX/TXT files via the UI or API
2. **Chunking** — Documents are split into overlapping chunks using `RecursiveCharacterTextSplitter`
3. **Embedding** — Each chunk is embedded using HuggingFace `sentence-transformers/all-MiniLM-L6-v2`
4. **Indexing** — Embeddings are stored in ChromaDB with metadata (source file, page number)
5. **Retrieval** — User query is embedded and top-K similar chunks are retrieved
6. **Generation** — Retrieved chunks + conversation history are sent to Google Gemini for answer generation
7. **Citation** — Answer is returned with source references (file name + page number)

---

## Features

- **Multi-document support** — Upload and query across multiple documents simultaneously
- **Source citation** — Every answer includes references to the exact source and page
- **Conversation memory** — Maintains chat context within a session (up to 10 turns)
- **Streaming responses** — Real-time token-by-token answer generation via SSE
- **REST API** — Fully documented FastAPI endpoints with Swagger UI
- **Session management** — Multiple independent chat sessions
- **Docker ready** — One-command deployment with Docker Compose

---

## Tech Stack

| Component        | Technology                                    |
|------------------|-----------------------------------------------|
| Language         | Python 3.11+                                  |
| LLM              | Google Gemini 2.0 Flash (via LangChain)      |
| Embeddings       | HuggingFace sentence-transformers             |
| Vector Store     | ChromaDB                                      |
| Orchestration    | LangChain                                     |
| Backend API      | FastAPI + Uvicorn                              |
| Frontend         | Streamlit                                      |
| Containerization | Docker + Docker Compose                        |

---

## Project Structure

```
docuchat-ai/
├── app/
│   ├── api/
│   │   ├── main.py              # FastAPI application entry point
│   │   ├── routes.py            # API endpoint definitions
│   │   └── schemas.py           # Pydantic request/response models
│   ├── core/
│   │   ├── chain.py             # LangChain QA chain with memory
│   │   ├── document_loader.py   # Document loading and chunking
│   │   ├── embeddings.py        # HuggingFace embedding model
│   │   └── vector_store.py      # ChromaDB vector store operations
│   ├── ui/
│   │   └── streamlit_app.py     # Streamlit chat interface
│   ├── utils/
│   │   └── file_handler.py      # File upload/management utilities
│   └── config.py                # Application settings (Pydantic)
├── data/
│   └── uploads/                 # Uploaded documents storage
├── tests/
├── .env.example                 # Environment variable template
├── .gitignore
├── docker-compose.yml
├── Dockerfile
├── README.md
└── requirements.txt
```

---

## Getting Started

### Prerequisites

- Python 3.11 or higher
- A Google AI API key ([get one here](https://aistudio.google.com/apikey))
- (Optional) Docker & Docker Compose

### 1. Clone the Repository

```bash
git clone https://github.com/yourusername/docuchat-ai.git
cd docuchat-ai
```

### 2. Set Up Environment

```bash
# Create and activate virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Configure Environment Variables

```bash
# Copy the example and fill in your API key
cp .env.example .env
```

Edit `.env` and set your Google API key:

```
GOOGLE_API_KEY=your-actual-google-api-key-here
```

### 4. Run the Application

**Start the FastAPI backend:**

```bash
uvicorn app.api.main:app --reload --port 8000
```

**Start the Streamlit frontend** (in a separate terminal):

```bash
streamlit run app/ui/streamlit_app.py --server.port 8501
```

**Access the application:**

| Service         | URL                          |
|-----------------|------------------------------|
| Streamlit UI    | http://localhost:8501         |
| API Docs        | http://localhost:8000/docs    |
| ReDoc           | http://localhost:8000/redoc   |
| Health Check    | http://localhost:8000/health  |

---

## Docker Deployment

```bash
# Copy environment file
cp .env.example .env
# Edit .env with your API key

# Build and start all services
docker compose up --build

# Run in background
docker compose up --build -d
```

---

## API Reference

### Upload Document

```bash
POST /api/v1/upload

curl -X POST http://localhost:8000/api/v1/upload \
  -F "file=@document.pdf"
```

**Response:**

```json
{
  "message": "Document uploaded and indexed successfully",
  "filename": "document.pdf",
  "chunks_created": 42
}
```

### Ask a Question

```bash
POST /api/v1/ask

curl -X POST http://localhost:8000/api/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the main topic?", "session_id": "user1"}'
```

**Response:**

```json
{
  "answer": "The main topic of the document is...",
  "sources": [
    {
      "content": "Relevant excerpt from the document...",
      "source": "document.pdf",
      "page": 3
    }
  ],
  "session_id": "user1"
}
```

### Streaming Response

```bash
POST /api/v1/ask/stream

curl -X POST http://localhost:8000/api/v1/ask/stream \
  -H "Content-Type: application/json" \
  -d '{"question": "Summarize the document", "session_id": "user1"}'
```

### System Status

```bash
GET /api/v1/status

curl http://localhost:8000/api/v1/status
```

### List Documents

```bash
GET /api/v1/documents
```

### Clear Vector Store

```bash
POST /api/v1/clear
```

### Clear Chat Session

```bash
POST /api/v1/session/{session_id}/clear
```

---

## Configuration

All settings can be configured via environment variables or the `.env` file:

| Variable            | Default                                    | Description                          |
|---------------------|--------------------------------------------|--------------------------------------|
| `GOOGLE_API_KEY`    | —                                          | Your Google AI API key (required)    |
| `EMBEDDING_MODEL`   | `sentence-transformers/all-MiniLM-L6-v2`   | HuggingFace embedding model          |
| `LLM_MODEL`         | `gemini-2.0-flash`                         | Google Gemini chat model             |
| `CHROMA_PERSIST_DIR`| `./data/chroma_db`                         | ChromaDB storage directory           |
| `UPLOAD_DIR`        | `./data/uploads`                           | Uploaded files directory             |
| `CHUNK_SIZE`        | `1000`                                     | Text chunk size (characters)         |
| `CHUNK_OVERLAP`     | `200`                                      | Overlap between chunks               |
| `TOP_K`             | `5`                                        | Number of chunks to retrieve         |

---

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --cov=app --cov-report=html
```

---

## Key Concepts Demonstrated

This project showcases practical understanding of:

- **RAG (Retrieval-Augmented Generation)** — Grounding LLM responses in factual document content
- **Vector Embeddings** — Converting text to dense vector representations for semantic search
- **Semantic Search** — Finding relevant information based on meaning, not just keywords
- **LLM Integration** — Working with Google Gemini API through LangChain abstractions
- **Prompt Engineering** — Designing effective prompts with context injection
- **Conversation Memory** — Maintaining multi-turn dialogue context
- **API Design** — RESTful API design with proper schemas, validation, and documentation
- **Streaming** — Real-time response generation using async iterators

---

## Roadmap

- [ ] Add support for more file types (Markdown, HTML, CSV)
- [ ] Implement LangGraph for multi-step reasoning
- [ ] Add user authentication (JWT)
- [ ] Deploy to AWS EC2 with CI/CD pipeline
- [ ] Add evaluation metrics (RAGAS)
- [ ] Support multiple embedding models (switchable)
- [ ] Add persistent chat history (SQLite/PostgreSQL)

---

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

## Acknowledgments

- [LangChain](https://github.com/langchain-ai/langchain) — LLM application framework
- [Google Gemini](https://ai.google.dev/) — Large Language Model
- [HuggingFace](https://huggingface.co/) — Embedding models
- [ChromaDB](https://github.com/chroma-core/chroma) — Vector database
- [FastAPI](https://fastapi.tiangolo.com/) — Modern Python web framework
- [Streamlit](https://streamlit.io/) — Rapid UI prototyping
