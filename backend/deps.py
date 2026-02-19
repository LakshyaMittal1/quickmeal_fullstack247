"""
deps.py — the only "auth" in this project.

Every protected route simply reads the X-User-Id header.
No password check. No tokens. No sessions.
The frontend stores the user_id after login and sends it with every request.
"""

from fastapi import Header, HTTPException, Depends
from database import get_db, fetchone


def get_current_user(
    x_user_id: int = Header(..., description="Logged-in user's ID"),
    db=Depends(get_db),
):
    """Read X-User-Id, look up the user in DB, return the user row."""
    _, cursor = db
    user = fetchone(cursor, "SELECT * FROM users WHERE id = %s", (x_user_id,))
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


def require_role(*roles):
    """Role guard — just checks the role column, no passwords."""
    def checker(current_user=Depends(get_current_user)):
        if current_user["role"] not in roles:
            raise HTTPException(
                status_code=403,
                detail=f"Role '{current_user['role']}' cannot access this endpoint."
            )
        return current_user
    return checker
