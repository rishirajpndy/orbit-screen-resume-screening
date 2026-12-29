from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field

from app.models.job import JobStatus
from app.schemas.common import ORMModel


class JobBase(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    department: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=5)
    mandatory_requirements: List[str] = Field(default_factory=list)
    preferred_qualifications: List[str] = Field(default_factory=list)
    automatic_disqualifiers: List[str] = Field(default_factory=list)
    status: JobStatus = JobStatus.OPEN


class JobCreate(JobBase):
    pass


class JobUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=255)
    department: Optional[str] = Field(default=None, min_length=1, max_length=120)
    description: Optional[str] = Field(default=None, min_length=5)
    mandatory_requirements: Optional[List[str]] = None
    preferred_qualifications: Optional[List[str]] = None
    automatic_disqualifiers: Optional[List[str]] = None
    status: Optional[JobStatus] = None


class JobOut(ORMModel):
    id: str
    title: str
    department: str
    description: str
    mandatory_requirements: List[str]
    preferred_qualifications: List[str]
    automatic_disqualifiers: List[str]
    status: JobStatus
    created_by_id: Optional[str] = None
    candidate_count: int = 0
    created_at: datetime
    updated_at: datetime
