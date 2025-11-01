from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List
import csv
import io
from src.database import get_db
from src.repositories import ChannelRepository, VacancyRepository, VacancyMatchRepository
from src.schemas import Channel as ChannelSchema, Vacancy as VacancySchema, VacancyMatch as VacancyMatchSchema, ChannelCreate, RawMessage
from src.auth import get_current_active_user
from src.ingest_service import IngestService

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/channels/", response_model=ChannelSchema)
def create_channel(
    channel: ChannelCreate,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_active_user)
):
    """Create a new channel"""
    channel_repo = ChannelRepository(db)
    return channel_repo.create(channel)


@router.get("/channels/", response_model=List[ChannelSchema])
def list_channels(
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_active_user)
):
    """List all channels"""
    channel_repo = ChannelRepository(db)
    return channel_repo.list_all()


@router.get("/vacancies/", response_model=List[VacancySchema])
def list_vacancies(
    channel_id: int = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_active_user)
):
    """List vacancies, optionally filtered by channel"""
    vacancy_repo = VacancyRepository(db)
    if channel_id:
        return vacancy_repo.list_by_channel(channel_id)
    return vacancy_repo.list_all()


@router.get("/vacancies/export/csv")
def export_vacancies_csv(
    channel_id: int = None,
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_active_user)
):
    """Export vacancies as CSV"""
    vacancy_repo = VacancyRepository(db)
    
    if channel_id:
        vacancies = vacancy_repo.list_by_channel(channel_id)
    else:
        vacancies = vacancy_repo.list_all()
    
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        "ID", "Channel ID", "External ID", "Title", "Company", 
        "Location", "Salary", "Description", "Processed At"
    ])
    
    # Write data
    for vacancy in vacancies:
        writer.writerow([
            vacancy.id,
            vacancy.channel_id,
            vacancy.external_id,
            vacancy.title,
            vacancy.company or "",
            vacancy.location or "",
            vacancy.salary or "",
            vacancy.description or "",
            vacancy.processed_at.isoformat() if vacancy.processed_at else ""
        ])
    
    output.seek(0)
    
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=vacancies.csv"}
    )


@router.get("/matches/", response_model=List[VacancyMatchSchema])
def list_matches(
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_active_user)
):
    """List all vacancy matches"""
    match_repo = VacancyMatchRepository(db)
    return match_repo.get_unnotified()


@router.post("/ingest/mock-messages")
def ingest_mock_messages(
    messages: List[RawMessage],
    db: Session = Depends(get_db),
    current_user: str = Depends(get_current_active_user)
):
    """Ingest mock raw messages for testing"""
    ingest_service = IngestService(db)
    
    processed_vacancies = ingest_service.process_raw_messages(messages)
    
    return {
        "status": "success",
        "processed_count": len(processed_vacancies),
        "vacancy_ids": [v.id for v in processed_vacancies]
    }


@router.get("/health")
def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}