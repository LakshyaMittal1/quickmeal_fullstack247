from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from database import get_db, fetchone, fetchall, execute
from deps import require_role

router    = APIRouter(prefix="/api/care", tags=["Customer Care"])
care_only = require_role("care")


class ComplaintUpdate(BaseModel):
    status:           str
    resolution_notes: Optional[str] = None


@router.get("/complaints")
def all_complaints(db=Depends(get_db), _=Depends(care_only)):
    _, cursor = db
    return fetchall(cursor, "SELECT * FROM complaints ORDER BY created_at DESC")


@router.put("/complaints/{complaint_id}")
def update_complaint(complaint_id: int, payload: ComplaintUpdate,
                     db=Depends(get_db), _=Depends(care_only)):
    conn, cursor = db
    if not fetchone(cursor, "SELECT id FROM complaints WHERE id = %s", (complaint_id,)):
        raise HTTPException(status_code=404, detail="Complaint not found")

    execute(cursor,
        "UPDATE complaints SET status = %s, resolution_notes = %s WHERE id = %s",
        (payload.status, payload.resolution_notes, complaint_id))
    return fetchone(cursor, "SELECT * FROM complaints WHERE id = %s", (complaint_id,))
