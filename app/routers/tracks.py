from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Track
from app.schemas import TrackRead

router = APIRouter(prefix="/tracks", tags=["tracks"])


@router.get("", response_model=list[TrackRead])
def list_tracks(db: Session = Depends(get_db)) -> list[Track]:
    return db.query(Track).order_by(Track.track_id.asc()).all()


@router.get("/{track_id}", response_model=TrackRead)
def get_track(track_id: int, db: Session = Depends(get_db)) -> Track:
    track = db.query(Track).filter(Track.track_id == track_id).first()
    if track is None:
        raise HTTPException(status_code=404, detail="Track not found")
    return track
