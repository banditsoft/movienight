"""Realtime group Movie Night Picker (nomination poll, ready auto-spin, and history)."""
from collections import defaultdict
from datetime import timedelta
import json
import logging
import secrets
from typing import Any, Dict, List, Optional, Set

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from sqlmodel import Session, delete, desc, select

from app.core.database import get_session
from app.core.security import (
    GroupContext,
    decode_access_token,
    get_current_group_context,
    require_group_admin,
    resolve_user_group_context,
)
from app.models import Group, GroupMember, Movie, PickerNomination, PickerRound, User, utcnow
from app.schemas import (
    ActivityMovieRef,
    PickerHistoryEntry,
    PickerNominateRequest,
    PickerNominationOut,
    PickerParticipantOut,
    PickerReadyRequest,
    PickerRoundOut,
    PickerSettingsResponse,
    PickerSettingsUpdate,
    PickerStateResponse,
)
from app.services.helpers import deleted_user_brief, is_user_online, user_to_brief

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/picker", tags=["Picker"])

DEFAULT_MAX_NOMINATIONS = 1
SPIN_DURATION_MS = 7500


class PickerConnectionManager:
    """In-memory WebSocket connection registry bucketed by group_id."""

    def __init__(self) -> None:
        self.connections: Dict[int, Set[WebSocket]] = defaultdict(set)

    async def connect(self, group_id: int, ws: WebSocket) -> None:
        await ws.accept()
        self.connections[group_id].add(ws)

    def disconnect(self, group_id: int, ws: WebSocket) -> None:
        bucket = self.connections.get(group_id)
        if bucket:
            bucket.discard(ws)
            if not bucket:
                self.connections.pop(group_id, None)

    async def broadcast(self, group_id: int, payload: Dict[str, Any]) -> None:
        bucket = self.connections.get(group_id)
        if not bucket:
            return
        dead: List[WebSocket] = []
        for ws in list(bucket):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            bucket.discard(ws)
        if not bucket:
            self.connections.pop(group_id, None)

    async def close_group(self, group_id: int) -> None:
        bucket = self.connections.pop(group_id, None)
        if not bucket:
            return
        for ws in list(bucket):
            try:
                await ws.close(code=4404)
            except Exception:
                pass


manager = PickerConnectionManager()


def _get_max_nominations(group: Group) -> int:
    try:
        return max(1, min(5, int(group.picker_max_nominations)))
    except (TypeError, ValueError):
        return DEFAULT_MAX_NOMINATIONS


def _set_max_nominations(session: Session, group: Group, value: int) -> int:
    clamped = max(1, min(5, int(value)))
    group.picker_max_nominations = clamped
    group.updated_at = utcnow()
    session.add(group)
    session.commit()
    session.refresh(group)
    return clamped


def _load_participants(rnd: PickerRound) -> List[Dict[str, Any]]:
    try:
        data = json.loads(rnd.participants_json or "[]")
        if isinstance(data, list):
            return [
                {"user_id": int(p["user_id"]), "ready": bool(p.get("ready", False))}
                for p in data
                if isinstance(p, dict) and "user_id" in p
            ]
    except (json.JSONDecodeError, TypeError, ValueError):
        pass
    return []


def _save_participants(rnd: PickerRound, participants: List[Dict[str, Any]]) -> None:
    rnd.participants_json = json.dumps(participants)
    rnd.updated_at = utcnow()


def _count_online_users(session: Session, group_id: int) -> int:
    member_user_ids = list(
        session.exec(
            select(GroupMember.user_id).where(GroupMember.group_id == group_id)
        ).all()
    )
    if not member_user_ids:
        return 0
    users = session.exec(
        select(User).where(
            User.is_active == True,  # noqa: E712
            User.id.in_(member_user_ids),  # type: ignore[attr-defined]
        )
    ).all()
    return sum(1 for u in users if is_user_online(u.last_seen_at))


def _finalize_spinning_round_if_done(session: Session, rnd: Optional[PickerRound]) -> bool:
    """Transition a spinning round to completed once its spin animation window has elapsed."""
    if not rnd or rnd.status != "spinning" or not rnd.spin_started_at:
        return False
    end_at = rnd.spin_started_at + timedelta(milliseconds=rnd.spin_duration_ms)
    if utcnow() >= end_at:
        rnd.status = "completed"
        rnd.completed_at = end_at
        rnd.updated_at = utcnow()
        session.add(rnd)
        session.commit()
        session.refresh(rnd)
        return True
    return False


def _get_active_round(session: Session, group_id: int) -> Optional[PickerRound]:
    rnd = session.exec(
        select(PickerRound)
        .where(
            PickerRound.group_id == group_id,
            PickerRound.status.in_(["open", "spinning"]),
        )
        .order_by(desc(PickerRound.created_at))
    ).first()
    if _finalize_spinning_round_if_done(session, rnd):
        return None
    return rnd


def _movie_ref(movie: Movie) -> ActivityMovieRef:
    return ActivityMovieRef(
        id=movie.id,  # type: ignore[arg-type]
        title=movie.title,
        release_year=movie.release_year,
        poster_url=movie.poster_url,
    )


def _serialize_round(session: Session, rnd: PickerRound) -> PickerRoundOut:
    raw_participants = _load_participants(rnd)
    nominations = session.exec(
        select(PickerNomination)
        .where(PickerNomination.round_id == rnd.id)
        .order_by(PickerNomination.created_at, PickerNomination.id)
    ).all()

    user_ids: Set[int] = set()
    if rnd.created_by_user_id is not None:
        user_ids.add(rnd.created_by_user_id)
    user_ids.update(p["user_id"] for p in raw_participants)
    user_ids.update(n.user_id for n in nominations)
    if rnd.winner_nominated_by_user_id is not None:
        user_ids.add(rnd.winner_nominated_by_user_id)

    users_map: Dict[int, User] = {}
    if user_ids:
        for u in session.exec(select(User).where(User.id.in_(list(user_ids)))).all():
            if u.id is not None:
                users_map[u.id] = u

    movie_ids: Set[int] = {n.movie_id for n in nominations}
    if rnd.winner_movie_id is not None:
        movie_ids.add(rnd.winner_movie_id)

    movies_map: Dict[int, Movie] = {}
    if movie_ids:
        for m in session.exec(select(Movie).where(Movie.id.in_(list(movie_ids)))).all():
            if m.id is not None:
                movies_map[m.id] = m

    nom_count_by_user: Dict[int, int] = {}
    nom_outs: List[PickerNominationOut] = []
    for n in nominations:
        u = users_map.get(n.user_id)
        m = movies_map.get(n.movie_id)
        if not u or not m:
            continue
        nom_count_by_user[n.user_id] = nom_count_by_user.get(n.user_id, 0) + 1
        nom_outs.append(
            PickerNominationOut(
                id=n.id,  # type: ignore[arg-type]
                movie=_movie_ref(m),
                user=user_to_brief(u),
                created_at=n.created_at,
            )
        )

    participant_outs: List[PickerParticipantOut] = []
    for p in raw_participants:
        u = users_map.get(p["user_id"])
        if not u:
            continue
        participant_outs.append(
            PickerParticipantOut(
                user=user_to_brief(u),
                ready=p["ready"],
                nomination_count=nom_count_by_user.get(p["user_id"], 0),
            )
        )

    creator = users_map.get(rnd.created_by_user_id) if rnd.created_by_user_id is not None else None
    if not creator and rnd.created_by_user_id is not None:
        creator = session.get(User, rnd.created_by_user_id)
    winner_movie = movies_map.get(rnd.winner_movie_id) if rnd.winner_movie_id else None
    winner_nom_user = users_map.get(rnd.winner_nominated_by_user_id) if rnd.winner_nominated_by_user_id else None

    return PickerRoundOut(
        id=rnd.id,  # type: ignore[arg-type]
        status=rnd.status,
        created_by=user_to_brief(creator) if creator else deleted_user_brief(),
        max_nominations=rnd.max_nominations,
        participants=participant_outs,
        nominations=nom_outs,
        winner_movie=_movie_ref(winner_movie) if winner_movie else None,
        winner_nominated_by=user_to_brief(winner_nom_user) if winner_nom_user else None,
        winner_index=rnd.winner_index,
        spin_started_at=rnd.spin_started_at,
        spin_duration_ms=rnd.spin_duration_ms,
        completed_at=rnd.completed_at,
        created_at=rnd.created_at,
    )


def _build_state(session: Session, group: Group) -> PickerStateResponse:
    gid = group.id  # type: ignore[assignment]
    active_rnd = _get_active_round(session, gid)
    completed_rnds = session.exec(
        select(PickerRound)
        .where(
            PickerRound.group_id == gid,
            PickerRound.status == "completed",
            PickerRound.winner_movie_id.is_not(None),  # type: ignore[union-attr]
        )
        .order_by(desc(PickerRound.completed_at), desc(PickerRound.id))
        .limit(50)
    ).all()

    last_completed_out = _serialize_round(session, completed_rnds[0]) if completed_rnds else None

    # Build history list efficiently
    history: List[PickerHistoryEntry] = []
    if completed_rnds:
        movie_ids = {r.winner_movie_id for r in completed_rnds if r.winner_movie_id is not None}
        user_ids = {r.winner_nominated_by_user_id for r in completed_rnds if r.winner_nominated_by_user_id is not None}
        round_ids = [r.id for r in completed_rnds if r.id is not None]

        movies_map = {
            m.id: m
            for m in session.exec(select(Movie).where(Movie.id.in_(list(movie_ids)))).all()
            if m.id is not None
        } if movie_ids else {}
        users_map = {
            u.id: u
            for u in session.exec(select(User).where(User.id.in_(list(user_ids)))).all()
            if u.id is not None
        } if user_ids else {}
        noms_by_round: Dict[int, int] = {}
        if round_ids:
            for n in session.exec(select(PickerNomination).where(PickerNomination.round_id.in_(round_ids))).all():
                noms_by_round[n.round_id] = noms_by_round.get(n.round_id, 0) + 1

        for r in completed_rnds:
            if r.winner_movie_id is None:
                continue
            movie = movies_map.get(r.winner_movie_id)
            if not movie:
                continue
            nom_user = users_map.get(r.winner_nominated_by_user_id) if r.winner_nominated_by_user_id else None
            history.append(
                PickerHistoryEntry(
                    id=r.id,  # type: ignore[arg-type]
                    movie=_movie_ref(movie),
                    nominated_by=user_to_brief(nom_user) if nom_user else None,
                    participant_count=len(_load_participants(r)),
                    nomination_count=noms_by_round.get(r.id, 0),  # type: ignore[arg-type]
                    picked_at=r.completed_at or r.updated_at,
                )
            )

    online_count = _count_online_users(session, gid)
    return PickerStateResponse(
        active_round=_serialize_round(session, active_rnd) if active_rnd else None,
        last_completed_round=last_completed_out,
        history=history,
        max_nominations=_get_max_nominations(group),
        online_count=online_count,
        can_start_poll=online_count >= 2 and active_rnd is None,
        server_time=utcnow(),
    )


async def _broadcast_state(session: Session, group: Group) -> PickerStateResponse:
    state = _build_state(session, group)
    await manager.broadcast(group.id, {"type": "state", "data": state.model_dump(mode="json")})  # type: ignore[arg-type]
    return state


def _maybe_trigger_spin(session: Session, rnd: PickerRound) -> bool:
    """Start synchronized spin if >= 2 participants, >= 2 nominations, and all participants are ready."""
    if rnd.status != "open":
        return False
    participants = _load_participants(rnd)
    if len(participants) < 2 or not all(p["ready"] for p in participants):
        return False

    nominations = session.exec(
        select(PickerNomination)
        .where(PickerNomination.round_id == rnd.id)
        .order_by(PickerNomination.created_at, PickerNomination.id)
    ).all()
    if len(nominations) < 2:
        return False

    winner_idx = secrets.randbelow(len(nominations))
    winner_nom = nominations[winner_idx]
    rnd.status = "spinning"
    rnd.winner_index = winner_idx
    rnd.winner_movie_id = winner_nom.movie_id
    rnd.winner_nominated_by_user_id = winner_nom.user_id
    rnd.spin_started_at = utcnow()
    rnd.spin_duration_ms = SPIN_DURATION_MS
    rnd.updated_at = utcnow()
    session.add(rnd)
    session.commit()
    session.refresh(rnd)
    return True


@router.get("/state", response_model=PickerStateResponse)
def get_picker_state(
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    return _build_state(session, ctx.group)


@router.get("/settings", response_model=PickerSettingsResponse)
def get_picker_settings(
    ctx: GroupContext = Depends(get_current_group_context),
):
    return PickerSettingsResponse(max_nominations=_get_max_nominations(ctx.group))


@router.put("/settings", response_model=PickerSettingsResponse)
async def update_picker_settings(
    payload: PickerSettingsUpdate,
    ctx: GroupContext = Depends(require_group_admin),
    session: Session = Depends(get_session),
):
    val = _set_max_nominations(session, ctx.group, payload.max_nominations)
    await _broadcast_state(session, ctx.group)
    return PickerSettingsResponse(max_nominations=val)


@router.post("/start", response_model=PickerStateResponse, status_code=status.HTTP_201_CREATED)
async def start_poll(
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    if _get_active_round(session, ctx.group_id) is not None:
        raise HTTPException(status_code=409, detail="A group poll is already active")

    online_count = _count_online_users(session, ctx.group_id)
    if online_count < 2:
        raise HTTPException(
            status_code=400,
            detail="At least 2 members must be online to start a new group poll",
        )

    rnd = PickerRound(
        group_id=ctx.group_id,
        status="open",
        created_by_user_id=ctx.user.id,  # type: ignore[arg-type]
        max_nominations=_get_max_nominations(ctx.group),
        participants_json=json.dumps([{"user_id": ctx.user.id, "ready": False}]),
        spin_duration_ms=SPIN_DURATION_MS,
        created_at=utcnow(),
        updated_at=utcnow(),
    )
    session.add(rnd)
    session.commit()
    session.refresh(rnd)
    return await _broadcast_state(session, ctx.group)


@router.post("/join", response_model=PickerStateResponse)
async def join_poll(
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    rnd = _get_active_round(session, ctx.group_id)
    if not rnd or rnd.status != "open":
        raise HTTPException(status_code=400, detail="No open group poll to join")

    participants = _load_participants(rnd)
    if not any(p["user_id"] == ctx.user.id for p in participants):
        participants.append({"user_id": ctx.user.id, "ready": False})
        _save_participants(rnd, participants)
        session.add(rnd)
        session.commit()
        session.refresh(rnd)
    return await _broadcast_state(session, ctx.group)


@router.post("/leave", response_model=PickerStateResponse)
async def leave_poll(
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    rnd = _get_active_round(session, ctx.group_id)
    if not rnd or rnd.status != "open":
        raise HTTPException(status_code=400, detail="No open group poll to leave")

    participants = [p for p in _load_participants(rnd) if p["user_id"] != ctx.user.id]
    session.exec(
        delete(PickerNomination).where(
            PickerNomination.round_id == rnd.id,
            PickerNomination.user_id == ctx.user.id,
        )
    )

    if not participants:
        # Cancel empty open poll without touching the last completed group result
        session.delete(rnd)
        session.commit()
    else:
        _save_participants(rnd, participants)
        session.add(rnd)
        session.commit()
        session.refresh(rnd)
        _maybe_trigger_spin(session, rnd)

    return await _broadcast_state(session, ctx.group)


@router.post("/nominate", response_model=PickerStateResponse)
async def nominate_movie(
    payload: PickerNominateRequest,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    rnd = _get_active_round(session, ctx.group_id)
    if not rnd or rnd.status != "open":
        raise HTTPException(status_code=400, detail="No open group poll accepting nominations")

    participants = _load_participants(rnd)
    if not any(p["user_id"] == ctx.user.id for p in participants):
        raise HTTPException(status_code=403, detail="Join the poll before nominating a movie")

    movie = session.get(Movie, payload.movie_id)
    if not movie or movie.group_id != ctx.group_id:
        raise HTTPException(status_code=404, detail="Movie not found")

    existing_noms = session.exec(
        select(PickerNomination).where(
            PickerNomination.round_id == rnd.id,
            PickerNomination.user_id == ctx.user.id,
        )
    ).all()
    if any(n.movie_id == payload.movie_id for n in existing_noms):
        raise HTTPException(status_code=409, detail="You have already nominated this movie")
    if len(existing_noms) >= rnd.max_nominations:
        raise HTTPException(
            status_code=400,
            detail=f"You can nominate up to {rnd.max_nominations} movie(s) in this poll",
        )

    nom = PickerNomination(
        round_id=rnd.id,  # type: ignore[arg-type]
        user_id=ctx.user.id,  # type: ignore[arg-type]
        movie_id=payload.movie_id,
        created_at=utcnow(),
    )
    session.add(nom)
    rnd.updated_at = utcnow()
    session.add(rnd)
    session.commit()
    return await _broadcast_state(session, ctx.group)


@router.delete("/nominations/{nomination_id}", response_model=PickerStateResponse)
async def remove_nomination(
    nomination_id: int,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    rnd = _get_active_round(session, ctx.group_id)
    if not rnd or rnd.status != "open":
        raise HTTPException(status_code=400, detail="No open group poll")

    nom = session.get(PickerNomination, nomination_id)
    if not nom or nom.round_id != rnd.id:
        raise HTTPException(status_code=404, detail="Nomination not found")
    if nom.user_id != ctx.user.id:
        raise HTTPException(status_code=403, detail="You can only remove your own nomination")

    session.delete(nom)
    session.flush()

    remaining_count = len(
        session.exec(
            select(PickerNomination).where(
                PickerNomination.round_id == rnd.id,
                PickerNomination.user_id == ctx.user.id,
            )
        ).all()
    )
    if remaining_count == 0:
        participants = _load_participants(rnd)
        for p in participants:
            if p["user_id"] == ctx.user.id:
                p["ready"] = False
        _save_participants(rnd, participants)
        session.add(rnd)

    session.commit()
    return await _broadcast_state(session, ctx.group)


@router.post("/ready", response_model=PickerStateResponse)
async def set_ready(
    payload: PickerReadyRequest,
    ctx: GroupContext = Depends(get_current_group_context),
    session: Session = Depends(get_session),
):
    rnd = _get_active_round(session, ctx.group_id)
    if not rnd or rnd.status != "open":
        raise HTTPException(status_code=400, detail="No open group poll")

    participants = _load_participants(rnd)
    target = next((p for p in participants if p["user_id"] == ctx.user.id), None)
    if not target:
        raise HTTPException(status_code=403, detail="Join the poll before setting ready status")

    if payload.ready:
        my_noms = session.exec(
            select(PickerNomination).where(
                PickerNomination.round_id == rnd.id,
                PickerNomination.user_id == ctx.user.id,
            )
        ).all()
        if len(my_noms) < 1:
            raise HTTPException(
                status_code=400,
                detail="Nominate at least 1 movie before marking yourself ready",
            )

    target["ready"] = payload.ready
    _save_participants(rnd, participants)
    session.add(rnd)
    session.commit()
    session.refresh(rnd)

    _maybe_trigger_spin(session, rnd)
    return await _broadcast_state(session, ctx.group)


@router.delete("/history/{round_id}", response_model=PickerStateResponse)
async def delete_history_entry(
    round_id: int,
    ctx: GroupContext = Depends(require_group_admin),
    session: Session = Depends(get_session),
):
    rnd = session.get(PickerRound, round_id)
    if not rnd or rnd.group_id != ctx.group_id or rnd.status != "completed":
        raise HTTPException(status_code=404, detail="History entry not found")

    session.exec(delete(PickerNomination).where(PickerNomination.round_id == round_id))
    session.delete(rnd)
    session.commit()
    return await _broadcast_state(session, ctx.group)


@router.delete("/history", response_model=PickerStateResponse)
async def clear_history(
    ctx: GroupContext = Depends(require_group_admin),
    session: Session = Depends(get_session),
):
    completed_ids = [
        r.id
        for r in session.exec(
            select(PickerRound).where(
                PickerRound.group_id == ctx.group_id,
                PickerRound.status == "completed",
            )
        ).all()
        if r.id is not None
    ]
    if completed_ids:
        session.exec(delete(PickerNomination).where(PickerNomination.round_id.in_(completed_ids)))
        session.exec(delete(PickerRound).where(PickerRound.id.in_(completed_ids)))
        session.commit()
    return await _broadcast_state(session, ctx.group)


@router.websocket("/ws")
async def picker_websocket(
    websocket: WebSocket,
    token: str = Query(...),
    group_id: Optional[int] = Query(default=None),
    session: Session = Depends(get_session),
):
    user_id = decode_access_token(token)
    if user_id is None:
        await websocket.close(code=4401)
        return
    user = session.get(User, user_id)
    if not user or not user.is_active:
        await websocket.close(code=4403)
        return

    try:
        ctx = resolve_user_group_context(session, user, group_id)
    except HTTPException as exc:
        await websocket.close(code=4404 if exc.status_code == 404 else 4403)
        return

    gid = ctx.group_id
    await manager.connect(gid, websocket)
    try:
        initial = _build_state(session, ctx.group)
        session.close()
        await websocket.send_json({"type": "state", "data": initial.model_dump(mode="json")})
        while True:
            msg = await websocket.receive_text()
            if msg == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.debug("Picker websocket closed: %s", exc)
    finally:
        manager.disconnect(gid, websocket)
