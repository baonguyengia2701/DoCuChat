import asyncio
import logging

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse

from app.api.schemas import (
    QuestionRequest,
    AnswerResponse,
    UploadResponse,
    StatusResponse,
)
from app.core.document_loader import load_and_split
from app.core.vector_store import add_documents, get_document_count, clear_store
from app.core.chain import ask, get_streaming_chain, clear_session
from app.utils.file_handler import save_upload_file, list_uploaded_files

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["DocuChat"])


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    try:
        file_path = await save_upload_file(file)
        chunks = load_and_split(file_path)
        add_documents(chunks)

        return UploadResponse(
            message="Document uploaded and indexed successfully",
            filename=file.filename,
            chunks_created=len(chunks),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Upload failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")


@router.post("/ask", response_model=AnswerResponse)
async def ask_question(request: QuestionRequest):
    try:
        result = ask(request.question, request.session_id)
        return AnswerResponse(**result)
    except Exception as e:
        logger.error(f"Question failed: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to generate answer: {str(e)}")


@router.post("/ask/stream")
async def ask_question_stream(request: QuestionRequest):
    try:
        chain, callback = await get_streaming_chain(request.session_id)

        async def generate():
            task = asyncio.create_task(
                chain.ainvoke({"question": request.question})
            )
            async for token in callback.aiter():
                yield token
            await task

        return StreamingResponse(generate(), media_type="text/plain")
    except Exception as e:
        logger.error(f"Streaming failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/status", response_model=StatusResponse)
async def get_status():
    try:
        chunk_count = get_document_count()
        file_list = list_uploaded_files()
        return StatusResponse(
            status="ready" if chunk_count > 0 else "no_documents",
            total_documents=len(file_list),
            total_chunks=chunk_count,
        )
    except Exception as e:
        return StatusResponse(status="error", total_documents=0, total_chunks=0)


@router.get("/documents")
async def get_documents():
    return {"documents": list_uploaded_files()}


@router.post("/clear")
async def clear_all():
    try:
        clear_store()
        return {"message": "Vector store cleared successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/session/{session_id}/clear")
async def clear_chat_session(session_id: str):
    clear_session(session_id)
    return {"message": f"Session '{session_id}' cleared"}
