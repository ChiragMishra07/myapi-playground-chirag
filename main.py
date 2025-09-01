import os
import json
from typing import List, Optional, Dict, Any
from datetime import datetime

from fastapi import FastAPI, Depends, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, field_validator

from sqlalchemy import create_engine, Column, Integer, String, Text, JSON, ForeignKey, Date, text, func
from sqlalchemy.orm import declarative_base, sessionmaker, relationship, Session

# ----------------------
# Config & DB
# ----------------------
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "password")
DB_NAME = os.getenv("DB_NAME", "me_api_db")

DATABASE_URL = f"mysql+mysqlconnector://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_recycle=3600)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

Base = declarative_base()

# ----------------------
# Models (SQLAlchemy)
# ----------------------
class Profile(Base):
    __tablename__ = "profile"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False)
    education = Column(Text)
    skills = Column(Text)  # CSV of skills
    links = Column(JSON)

    projects = relationship("Project", back_populates="profile", cascade="all, delete-orphan")
    work = relationship("Work", back_populates="profile", cascade="all, delete-orphan")

class Project(Base):
    __tablename__ = "projects"
    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("profile.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    links = Column(JSON)
    skills = Column(Text)  # CSV

    profile = relationship("Profile", back_populates="projects")

class Work(Base):
    __tablename__ = "work"
    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("profile.id"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    company = Column(String(255))
    description = Column(Text)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)

    profile = relationship("Profile", back_populates="work")

# ----------------------
# Pydantic Schemas
# ----------------------
def split_csv(s: Optional[str]) -> List[str]:
    if not s:
        return []
    return [part.strip() for part in s.split(",") if part.strip()]

def join_csv(items: Optional[List[str]]) -> str:
    if not items:
        return ""
    return ",".join(sorted({i.strip() for i in items if i.strip()}))

class Links(BaseModel):
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None

class ProjectIn(BaseModel):
    title: str
    description: Optional[str] = None
    links: Optional[Dict[str, Any]] = None
    skills: Optional[List[str]] = None

class ProjectOut(ProjectIn):
    id: int

class WorkIn(BaseModel):
    title: str
    company: Optional[str] = None
    description: Optional[str] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

class WorkOut(WorkIn):
    id: int

class ProfileIn(BaseModel):
    name: str
    email: str
    education: Optional[str] = None
    skills: Optional[List[str]] = None
    links: Optional[Dict[str, Any]] = None
    projects: Optional[List[ProjectIn]] = None
    work: Optional[List[WorkIn]] = None

class ProfileOut(BaseModel):
    id: int
    name: str
    email: str
    education: Optional[str] = None
    skills: List[str] = []
    links: Optional[Dict[str, Any]] = None
    projects: List[ProjectOut] = []
    work: List[WorkOut] = []

# ----------------------
# App init & CORS
# ----------------------
app = FastAPI(title="Me-API Playground", version="1.0.0")

origins = os.getenv("CORS_ORIGINS", "*")
if origins == "*":
    allow_origins = ["*"]
else:
    allow_origins = [o.strip() for o in origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------
# Dependency
# ----------------------
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ----------------------
# Health
# ----------------------
@app.get("/health")
def health():
    return {"status": "ok"}

# ----------------------
# Profile endpoints
# ----------------------
def to_profile_out(p: Profile) -> ProfileOut:
    return ProfileOut(
        id=p.id,
        name=p.name,
        email=p.email,
        education=p.education,
        skills=split_csv(p.skills),
        links=p.links,
        projects=[ProjectOut(id=pr.id, title=pr.title, description=pr.description, links=pr.links, skills=split_csv(pr.skills)) for pr in p.projects],
        work=[WorkOut(id=w.id, title=w.title, company=w.company, description=w.description, start_date=w.start_date, end_date=w.end_date) for w in p.work],
    )

@app.get("/profile", response_model=ProfileOut)
def get_profile(db: Session = Depends(get_db)):
    p = db.query(Profile).order_by(Profile.id.asc()).first()
    if not p:
        raise HTTPException(status_code=404, detail="Profile not found")
    return to_profile_out(p)

@app.post("/profile", response_model=ProfileOut, status_code=status.HTTP_201_CREATED)
def create_profile(data: ProfileIn, db: Session = Depends(get_db)):
    existing = db.query(Profile).first()
    if existing:
        raise HTTPException(status_code=400, detail="Profile already exists; use PUT /profile/{id} to update.")

    p = Profile(
        name=data.name,
        email=data.email,
        education=data.education or "",
        skills=join_csv(data.skills),
        links=data.links or {},
    )
    db.add(p)
    db.flush()

    if data.projects:
        for pr in data.projects:
            db.add(Project(profile_id=p.id, title=pr.title, description=pr.description or "", links=pr.links or {}, skills=join_csv(pr.skills)))

    if data.work:
        for w in data.work:
            db.add(Work(profile_id=p.id, title=w.title, company=w.company or "", description=w.description or "", start_date=w.start_date, end_date=w.end_date))

    db.commit()
    db.refresh(p)
    return to_profile_out(p)

@app.put("/profile/{profile_id}", response_model=ProfileOut)
def update_profile(profile_id: int, data: ProfileIn, db: Session = Depends(get_db)):
    p = db.query(Profile).filter(Profile.id == profile_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Profile not found")

    p.name = data.name or p.name
    p.email = data.email or p.email
    p.education = data.education if data.education is not None else p.education
    p.skills = join_csv(data.skills) if data.skills is not None else p.skills
    p.links = data.links if data.links is not None else p.links
    db.commit()
    db.refresh(p)
    return to_profile_out(p)

# ----------------------
# Collections: projects, work
# ----------------------
@app.get("/projects", response_model=List[ProjectOut])
def list_projects(skill: Optional[str] = Query(default=None, description="Filter by skill (case-insensitive)"),
                  db: Session = Depends(get_db)):
    q = db.query(Project)
    if skill:
        like = f"%{skill.lower()}%"
        q = q.filter(func.lower(Project.skills).like(like))
    projects = q.order_by(Project.id.asc()).all()
    return [ProjectOut(id=p.id, title=p.title, description=p.description, links=p.links, skills=split_csv(p.skills)) for p in projects]

@app.get("/work", response_model=List[WorkOut])
def list_work(db: Session = Depends(get_db)):
    items = db.query(Work).order_by(Work.id.asc()).all()
    return [WorkOut(id=w.id, title=w.title, company=w.company, description=w.description, start_date=w.start_date, end_date=w.end_date) for w in items]

@app.get("/links")
def get_links(db: Session = Depends(get_db)):
    p = db.query(Profile).first()
    if not p:
        raise HTTPException(status_code=404, detail="Profile not found")
    return p.links or {}

# ----------------------
# Skills - top (simple count from profile.skills + projects.skills)
# ----------------------
@app.get("/skills/top")
def skills_top(limit: int = 10, db: Session = Depends(get_db)):
    p = db.query(Profile).first()
    if not p:
        return []
    counts = {}
    for s in split_csv(p.skills):
        counts[s] = counts.get(s, 0) + 1
    for pr in db.query(Project).all():
        for s in split_csv(pr.skills):
            counts[s] = counts.get(s, 0) + 1
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
    return [{"skill": k, "count": v} for k, v in top]

# ----------------------
# Search
# ----------------------
@app.get("/search")
def search(q: str, db: Session = Depends(get_db)):
    q_like = f"%{q.lower()}%"
    projects = db.query(Project).filter(
        func.lower(Project.title).like(q_like) | func.lower(Project.description).like(q_like) | func.lower(Project.skills).like(q_like)
    ).all()

    work = db.query(Work).filter(
        func.lower(Work.title).like(q_like) | func.lower(Work.company).like(q_like) | func.lower(Work.description).like(q_like)
    ).all()

    prof = db.query(Profile).first()
    profile_hit = False
    if prof:
        profile_text = " ".join([prof.name, prof.email, prof.education or "", prof.skills or "", json.dumps(prof.links or {})]).lower()
        if q.lower() in profile_text:
            profile_hit = True

    return {
        "query": q,
        "profile": to_profile_out(prof) if profile_hit and prof else None,
        "projects": [{
            "id": p.id, "title": p.title, "description": p.description, "skills": split_csv(p.skills), "links": p.links
        } for p in projects],
        "work": [{
            "id": w.id, "title": w.title, "company": w.company, "description": w.description
        } for w in work],
    }

# ----------------------
# Serve frontend
# ----------------------
FRONTEND_DIR = os.getenv("FRONTEND_DIR", os.path.abspath(os.path.join(os.path.dirname(__file__), "../../frontend")))
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
