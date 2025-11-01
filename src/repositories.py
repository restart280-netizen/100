from sqlalchemy.orm import Session
from sqlalchemy import func
from src.models import Channel, Vacancy, VacancyMatch, IngestCheckpoint
from src.schemas import ChannelCreate, VacancyCreate, VacancyMatchCreate, IngestCheckpointBase
from typing import List, Optional


class ChannelRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, channel: ChannelCreate) -> Channel:
        db_channel = Channel(**channel.dict())
        self.db.add(db_channel)
        self.db.commit()
        self.db.refresh(db_channel)
        return db_channel
    
    def get_by_name(self, name: str) -> Optional[Channel]:
        return self.db.query(Channel).filter(Channel.name == name).first()
    
    def get_by_id(self, channel_id: int) -> Optional[Channel]:
        return self.db.query(Channel).filter(Channel.id == channel_id).first()
    
    def list_all(self) -> List[Channel]:
        return self.db.query(Channel).all()


class VacancyRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, vacancy: VacancyCreate) -> Vacancy:
        db_vacancy = Vacancy(**vacancy.dict())
        self.db.add(db_vacancy)
        self.db.commit()
        self.db.refresh(db_vacancy)
        return db_vacancy
    
    def get_by_external_id(self, external_id: str, channel_id: int) -> Optional[Vacancy]:
        return (
            self.db.query(Vacancy)
            .filter(Vacancy.external_id == external_id, Vacancy.channel_id == channel_id)
            .first()
        )
    
    def list_by_channel(self, channel_id: int) -> List[Vacancy]:
        return self.db.query(Vacancy).filter(Vacancy.channel_id == channel_id).all()
    
    def list_all(self) -> List[Vacancy]:
        return self.db.query(Vacancy).all()


class VacancyMatchRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, match: VacancyMatchCreate) -> VacancyMatch:
        db_match = VacancyMatch(**match.dict())
        self.db.add(db_match)
        self.db.commit()
        self.db.refresh(db_match)
        return db_match
    
    def mark_notified(self, match_id: int) -> VacancyMatch:
        match = self.db.query(VacancyMatch).filter(VacancyMatch.id == match_id).first()
        if match:
            match.notification_sent = True
            match.notified_at = func.now()
            self.db.commit()
            self.db.refresh(match)
        return match
    
    def get_unnotified(self) -> List[VacancyMatch]:
        return (
            self.db.query(VacancyMatch)
            .filter(VacancyMatch.notification_sent == False)
            .all()
        )


class IngestCheckpointRepository:
    def __init__(self, db: Session):
        self.db = db
    
    def upsert(self, checkpoint: IngestCheckpointBase) -> IngestCheckpoint:
        existing = (
            self.db.query(IngestCheckpoint)
            .filter(IngestCheckpoint.channel_id == checkpoint.channel_id)
            .first()
        )
        
        if existing:
            existing.last_processed_id = checkpoint.last_processed_id
            existing.checkpoint_data = checkpoint.checkpoint_data
            self.db.commit()
            self.db.refresh(existing)
            return existing
        else:
            db_checkpoint = IngestCheckpoint(**checkpoint.dict())
            self.db.add(db_checkpoint)
            self.db.commit()
            self.db.refresh(db_checkpoint)
            return db_checkpoint
    
    def get_by_channel(self, channel_id: int) -> Optional[IngestCheckpoint]:
        return (
            self.db.query(IngestCheckpoint)
            .filter(IngestCheckpoint.channel_id == channel_id)
            .first()
        )