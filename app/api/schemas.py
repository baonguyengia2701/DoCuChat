from pydantic import BaseModel, Field


class QuestionRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="The question to ask")
    session_id: str = Field(default="default", description="Session ID for conversation memory")


class SourceInfo(BaseModel):
    content: str
    source: str
    page: str | int


class AnswerResponse(BaseModel):
    answer: str
    sources: list[SourceInfo]
    session_id: str


class UploadResponse(BaseModel):
    message: str
    filename: str
    chunks_created: int


class StatusResponse(BaseModel):
    status: str
    total_documents: int
    total_chunks: int


class ErrorResponse(BaseModel):
    detail: str
