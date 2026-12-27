"""Candidate API routes - Controller layer"""
import httpx
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from pydantic import BaseModel, Field
from qdrant_client.http.exceptions import ApiException
from app.services.candidate import resume_ai, search
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import Candidate, CandidateCreate, CandidateUpdate
from app.services.candidate.service import CandidateService

router = APIRouter(prefix="/candidates", tags=["candidates"])


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=400, pattern=r"\S")


@router.post("/resume-preview")
async def resume_preview(file: UploadFile):
    name = (file.filename or "").lower()
    if not name.endswith((".pdf", ".docx")):
        raise HTTPException(415, "Выберите PDF или DOCX.")
    data = await file.read(10 * 1024**2 + 1)
    if not data or len(data) > 10 * 1024**2:
        raise HTTPException(413, "Файл пуст или слишком большой.")
    try:
        return await resume_ai.preview("resume." + name.rsplit(".", 1)[1], data)
    except (httpx.HTTPError, KeyError, ValueError) as exc:
        raise HTTPException(503, "Не удалось прочитать резюме. Доступен ручной ввод.") from exc


@router.post("/semantic-search")
async def semantic_search(payload: SearchRequest, db: Session = Depends(get_db)):
    candidates = CandidateService.list_candidates(db)
    try:
        return await search.search(candidates, payload.query.strip())
    except (ApiException, httpx.HTTPError, ValueError, KeyError) as exc:
        raise HTTPException(503, "Поиск по смыслу недоступен. Попробуйте обычный поиск.") from exc


@router.post("", response_model=Candidate)
def create_candidate(payload: CandidateCreate, db: Session = Depends(get_db)):
    """Создать кандидата"""
    return CandidateService.create_candidate(db, payload)


@router.get("", response_model=list[Candidate])
def list_candidates(db: Session = Depends(get_db)):
    """Получить всех кандидатов"""
    return CandidateService.list_candidates(db)


@router.get("/{candidate_id}", response_model=Candidate)
def get_candidate(candidate_id: int, db: Session = Depends(get_db)):
    """Получить кандидата по ID"""
    return CandidateService.get_candidate(db, candidate_id)


@router.put("/{candidate_id}", response_model=Candidate)
def update_candidate(candidate_id: int, payload: CandidateUpdate, db: Session = Depends(get_db)):
    """Обновить кандидата"""
    return CandidateService.update_candidate(db, candidate_id, payload)


@router.delete("/{candidate_id}")
def delete_candidate(candidate_id: int, db: Session = Depends(get_db)):
    """Удалить кандидата"""
    return CandidateService.delete_candidate(db, candidate_id)


@router.patch("/{candidate_id}/status", response_model=Candidate)
def set_candidate_status(candidate_id: int, status: str, db: Session = Depends(get_db)):
    """Установить статус кандидата (active, reserve, hired)"""
    return CandidateService.set_candidate_status(db, candidate_id, status)
