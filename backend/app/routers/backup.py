"""Admin backup and restore endpoints."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import Response
from sqlmodel import Session

from app.core.database import get_session
from app.core.security import GroupContext, require_admin, require_group_admin
from app.models import User
from app.services.backup import (
    MAX_BACKUP_BYTES,
    BackupValidationError,
    export_backup_bytes,
    export_movies_bytes,
    import_movies,
    parse_backup_bytes,
    restore_backup,
)

router = APIRouter(prefix="/admin/backup", tags=["Admin Backup"])


@router.get("/export")
def download_backup(
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    data = export_backup_bytes(session)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"movienight-backup-{stamp}.json"
    return Response(
        content=data,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.post("/import")
async def import_backup(
    file: UploadFile = File(...),
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    raw = await file.read(MAX_BACKUP_BYTES + 1)
    if len(raw) > MAX_BACKUP_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Backup file exceeds the 25 MB limit.",
        )

    try:
        payload = parse_backup_bytes(raw)
        result = restore_backup(session, payload)
    except BackupValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {
        "message": "Backup restored successfully. Please sign in again if your session changes.",
        **result,
    }


@router.get("/movies/export")
def download_movies_export(
    ctx: GroupContext = Depends(require_group_admin),
    session: Session = Depends(get_session),
):
    data = export_movies_bytes(session, ctx.group_id)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    filename = f"movienight-movies-{stamp}.json"
    return Response(
        content=data,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.post("/movies/import")
async def import_movies_list(
    file: UploadFile = File(...),
    ctx: GroupContext = Depends(require_group_admin),
    session: Session = Depends(get_session),
):
    raw = await file.read(MAX_BACKUP_BYTES + 1)
    if len(raw) > MAX_BACKUP_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Movie list file exceeds the 25 MB limit.",
        )

    try:
        payload = parse_backup_bytes(raw)
        result = import_movies(session, payload, ctx.user, ctx.group_id)
    except BackupValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    imported = result["imported_count"]
    skipped = result["skipped_count"]
    return {
        "message": f"Imported {imported} movie(s). Skipped {skipped} duplicate(s).",
        **result,
    }
