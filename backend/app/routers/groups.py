"""Movie group (multi-tenant) management and per-group membership endpoints."""
from collections import Counter
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlmodel import Session, delete, select

from app.core.database import get_session
from app.core.security import get_current_user, require_admin
from app.models import (
    Group,
    GroupMember,
    Invite,
    Movie,
    Notification,
    PickerNomination,
    PickerRound,
    Rating,
    Review,
    SkipLog,
    User,
    WatchStatus,
    utcnow,
)
from app.routers.picker import manager as picker_manager
from app.services.images import (
    MAX_LOGO_UPLOAD_BYTES,
    LogoTooLargeError,
    LogoValidationError,
    process_group_logo,
)
from app.schemas import (
    GroupCreate,
    GroupMemberAddRequest,
    GroupMemberRoleUpdateRequest,
    GroupSummary,
    GroupUpdate,
)

router = APIRouter(prefix="/groups", tags=["Groups"])


def _group_counts(session: Session, group_ids: List[int]) -> tuple[Counter, Counter]:
    if not group_ids:
        return Counter(), Counter()
    active_user_ids = set(
        session.exec(select(User.id).where(User.is_active == True)).all()  # noqa: E712
    )
    members = session.exec(
        select(GroupMember).where(GroupMember.group_id.in_(group_ids))  # type: ignore[attr-defined]
    ).all()
    member_counts = Counter(m.group_id for m in members if m.user_id in active_user_ids)
    movie_counts = Counter(
        session.exec(
            select(Movie.group_id).where(Movie.group_id.in_(group_ids))  # type: ignore[attr-defined]
        ).all()
    )
    return member_counts, movie_counts


def serialize_group(
    group: Group,
    user: User,
    membership: Optional[GroupMember],
    member_count: int = 0,
    movie_count: int = 0,
) -> GroupSummary:
    gid = group.id  # type: ignore[assignment]
    is_member = membership is not None
    is_admin = bool(user.is_admin or (membership and membership.is_admin))
    return GroupSummary(
        id=gid,
        name=group.name,
        movie_list_heading=group.movie_list_heading,
        logo_url=group.logo_url,
        logo_bg=group.logo_bg or "none",
        picker_max_nominations=group.picker_max_nominations,
        is_admin=is_admin,
        is_member=is_member,
        member_count=member_count,
        movie_count=movie_count,
        created_at=group.created_at,
    )


def _require_group_or_server_admin(
    session: Session,
    group_id: int,
    user: User,
) -> tuple[Group, Optional[GroupMember]]:
    group = session.get(Group, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Movie group not found")
    membership = session.exec(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user.id,
        )
    ).first()
    if not user.is_admin and (not membership or not membership.is_admin):
        raise HTTPException(status_code=403, detail="Group admin privileges required")
    return group, membership


@router.get("", response_model=List[GroupSummary])
def list_my_groups(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    memberships = session.exec(
        select(GroupMember)
        .where(GroupMember.user_id == current_user.id)
        .order_by(GroupMember.group_id.asc())
    ).all()
    if not memberships:
        return []
    mem_by_gid: Dict[int, GroupMember] = {m.group_id: m for m in memberships}
    group_ids = list(mem_by_gid.keys())
    groups = session.exec(
        select(Group).where(Group.id.in_(group_ids)).order_by(Group.id.asc())  # type: ignore[attr-defined]
    ).all()
    member_counts, movie_counts = _group_counts(session, group_ids)
    return [
        serialize_group(
            g,
            current_user,
            mem_by_gid.get(g.id),  # type: ignore[arg-type]
            member_count=member_counts.get(g.id, 0),  # type: ignore[arg-type]
            movie_count=movie_counts.get(g.id, 0),  # type: ignore[arg-type]
        )
        for g in groups
        if g.id is not None
    ]


@router.get("/all", response_model=List[GroupSummary])
def list_all_groups(
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    """Server Admin only: list every movie group on the server."""
    groups = session.exec(select(Group).order_by(Group.id.asc())).all()
    if not groups:
        return []
    group_ids = [g.id for g in groups if g.id is not None]
    my_memberships = session.exec(
        select(GroupMember).where(GroupMember.user_id == admin.id)
    ).all()
    mem_by_gid: Dict[int, GroupMember] = {m.group_id: m for m in my_memberships}
    member_counts, movie_counts = _group_counts(session, group_ids)
    return [
        serialize_group(
            g,
            admin,
            mem_by_gid.get(g.id),  # type: ignore[arg-type]
            member_count=member_counts.get(g.id, 0),  # type: ignore[arg-type]
            movie_count=movie_counts.get(g.id, 0),  # type: ignore[arg-type]
        )
        for g in groups
        if g.id is not None
    ]


@router.post("", response_model=GroupSummary, status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreate,
    admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    """Server Admin only: create a new movie group."""
    existing = session.exec(select(Group)).all()
    needle = payload.name.strip().lower()
    if any(g.name.strip().lower() == needle for g in existing):
        raise HTTPException(status_code=409, detail="A group with this name already exists")

    now = utcnow()
    heading = (payload.movie_list_heading or "").strip() or "Shared Movie List"
    logo_url = (payload.logo_url or "").strip()
    group = Group(
        name=payload.name.strip(),
        movie_list_heading=heading,
        logo_url=logo_url,
        logo_bg=payload.logo_bg,
        picker_max_nominations=payload.picker_max_nominations,
        created_by_user_id=admin.id,
        created_at=now,
        updated_at=now,
    )
    session.add(group)
    session.commit()
    session.refresh(group)

    gid = group.id  # type: ignore[assignment]
    added_ids: set[int] = set()
    admin_membership: Optional[GroupMember] = None

    if payload.include_self and admin.id is not None:
        admin_membership = GroupMember(
            group_id=gid,
            user_id=admin.id,
            is_admin=True,
            joined_at=now,
        )
        session.add(admin_membership)
        added_ids.add(admin.id)

    for uid in payload.member_ids:
        if uid in added_ids:
            continue
        target = session.get(User, uid)
        if not target:
            continue
        session.add(
            GroupMember(
                group_id=gid,
                user_id=uid,
                is_admin=bool(target.is_admin),
                joined_at=now,
            )
        )
        added_ids.add(uid)

    session.commit()
    if admin_membership:
        session.refresh(admin_membership)

    member_counts, movie_counts = _group_counts(session, [gid])
    return serialize_group(
        group,
        admin,
        admin_membership,
        member_count=member_counts.get(gid, 0),
        movie_count=movie_counts.get(gid, 0),
    )


@router.get("/{group_id}", response_model=GroupSummary)
def get_group(
    group_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    group = session.get(Group, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Movie group not found")
    membership = session.exec(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == current_user.id,
        )
    ).first()
    if not membership and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="You are not a member of this movie group")

    member_counts, movie_counts = _group_counts(session, [group_id])
    return serialize_group(
        group,
        current_user,
        membership,
        member_count=member_counts.get(group_id, 0),
        movie_count=movie_counts.get(group_id, 0),
    )


@router.put("/{group_id}", response_model=GroupSummary)
def update_group(
    group_id: int,
    payload: GroupUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Group Admin or Server Admin: update group name, branding, or picker setting."""
    group, membership = _require_group_or_server_admin(session, group_id, current_user)

    fields = payload.model_fields_set
    if "name" in fields and payload.name is not None:
        cleaned = payload.name.strip()
        if not cleaned:
            raise HTTPException(status_code=422, detail="Group name cannot be empty")
        others = session.exec(select(Group).where(Group.id != group_id)).all()
        if any(g.name.strip().lower() == cleaned.lower() for g in others):
            raise HTTPException(status_code=409, detail="A group with this name already exists")
        group.name = cleaned
    if "movie_list_heading" in fields and payload.movie_list_heading is not None:
        group.movie_list_heading = payload.movie_list_heading.strip() or "Shared Movie List"
    if "logo_url" in fields and payload.logo_url is not None:
        group.logo_url = payload.logo_url.strip()
    if "logo_bg" in fields and payload.logo_bg is not None:
        group.logo_bg = payload.logo_bg
    if "picker_max_nominations" in fields and payload.picker_max_nominations is not None:
        group.picker_max_nominations = max(1, min(5, int(payload.picker_max_nominations)))

    group.updated_at = utcnow()
    session.add(group)
    session.commit()
    session.refresh(group)

    member_counts, movie_counts = _group_counts(session, [group_id])
    return serialize_group(
        group,
        current_user,
        membership,
        member_count=member_counts.get(group_id, 0),
        movie_count=movie_counts.get(group_id, 0),
    )


@router.post("/{group_id}/logo", response_model=GroupSummary)
async def upload_group_logo(
    group_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Group Admin or Server Admin: upload and optimize a custom group logo (PNG/JPG/WebP, max 2 MB)."""
    group, membership = _require_group_or_server_admin(session, group_id, current_user)

    raw = await file.read(MAX_LOGO_UPLOAD_BYTES + 1)
    try:
        data_uri = process_group_logo(raw)
    except LogoTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except LogoValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    group.logo_url = data_uri
    group.updated_at = utcnow()
    session.add(group)
    session.commit()
    session.refresh(group)

    member_counts, movie_counts = _group_counts(session, [group_id])
    return serialize_group(
        group,
        current_user,
        membership,
        member_count=member_counts.get(group_id, 0),
        movie_count=movie_counts.get(group_id, 0),
    )


@router.delete("/{group_id}/logo", response_model=GroupSummary)
def delete_group_logo(
    group_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Group Admin or Server Admin: remove the custom group logo."""
    group, membership = _require_group_or_server_admin(session, group_id, current_user)

    group.logo_url = ""
    group.logo_bg = "none"
    group.updated_at = utcnow()
    session.add(group)
    session.commit()
    session.refresh(group)

    member_counts, movie_counts = _group_counts(session, [group_id])
    return serialize_group(
        group,
        current_user,
        membership,
        member_count=member_counts.get(group_id, 0),
        movie_count=movie_counts.get(group_id, 0),
    )


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(
    group_id: int,
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    """Server Admin only: permanently delete a group and all group-scoped data.

    User accounts and other groups remain completely intact. Allowed even for the
    last remaining group so admins can wipe and recreate a fresh group.
    """
    group = session.get(Group, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Movie group not found")

    movie_ids = list(session.exec(select(Movie.id).where(Movie.group_id == group_id)).all())
    round_ids = list(session.exec(select(PickerRound.id).where(PickerRound.group_id == group_id)).all())

    if round_ids:
        session.exec(
            delete(PickerNomination).where(PickerNomination.round_id.in_(round_ids))  # type: ignore[attr-defined]
        )
    session.exec(delete(PickerRound).where(PickerRound.group_id == group_id))
    session.exec(delete(Notification).where(Notification.group_id == group_id))
    if movie_ids:
        for model in (WatchStatus, Rating, Review, SkipLog, Notification, PickerNomination):
            session.exec(delete(model).where(model.movie_id.in_(movie_ids)))  # type: ignore[attr-defined]
        session.exec(delete(Movie).where(Movie.id.in_(movie_ids)))  # type: ignore[attr-defined]

    session.exec(delete(Invite).where(Invite.group_id == group_id))
    session.exec(delete(GroupMember).where(GroupMember.group_id == group_id))
    session.delete(group)
    session.commit()

    await picker_manager.close_group(group_id)


@router.post("/{group_id}/members", status_code=status.HTTP_201_CREATED)
def add_member_to_group(
    group_id: int,
    payload: GroupMemberAddRequest,
    _admin: User = Depends(require_admin),
    session: Session = Depends(get_session),
):
    """Server Admin only: add an existing server user directly into a group."""
    group = session.get(Group, group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Movie group not found")
    target = session.get(User, payload.user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    existing = session.exec(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == payload.user_id,
        )
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="User is already a member of this group")

    membership = GroupMember(
        group_id=group_id,
        user_id=payload.user_id,
        is_admin=payload.is_admin,
        joined_at=utcnow(),
    )
    session.add(membership)
    session.commit()
    return {"ok": True, "group_id": group_id, "user_id": payload.user_id, "is_admin": payload.is_admin}


@router.put("/{group_id}/members/{user_id}/role")
def update_group_member_role(
    group_id: int,
    user_id: int,
    payload: GroupMemberRoleUpdateRequest,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Group Admin or Server Admin: promote or demote a member's Group Admin role."""
    _require_group_or_server_admin(session, group_id, current_user)
    target_mem = session.exec(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
        )
    ).first()
    if not target_mem:
        raise HTTPException(status_code=404, detail="Member not found in this group")
    if user_id == current_user.id and not payload.is_admin and not current_user.is_admin:
        raise HTTPException(status_code=400, detail="You cannot remove your own group admin role")

    target_mem.is_admin = payload.is_admin
    session.add(target_mem)
    session.commit()
    return {"ok": True, "group_id": group_id, "user_id": user_id, "is_admin": target_mem.is_admin}


@router.delete("/{group_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member_from_group(
    group_id: int,
    user_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    """Group Admin or Server Admin: remove a user from this group without deleting their account."""
    _require_group_or_server_admin(session, group_id, current_user)
    target_mem = session.exec(
        select(GroupMember).where(
            GroupMember.group_id == group_id,
            GroupMember.user_id == user_id,
        )
    ).first()
    if not target_mem:
        raise HTTPException(status_code=404, detail="Member not found in this group")
    if user_id == current_user.id and not current_user.is_admin:
        raise HTTPException(status_code=400, detail="You cannot remove yourself from this group")

    # Non-server Group Admins cannot remove a Server Admin
    target_user = session.get(User, user_id)
    if target_user and target_user.is_admin and not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Only a server admin can remove a server admin from a group")

    session.delete(target_mem)
    session.commit()
