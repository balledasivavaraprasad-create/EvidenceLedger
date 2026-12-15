from fastapi import APIRouter, HTTPException, Query, Response, status

from app.api.deps import CurrentUserDep, MemoryOrchDep
from app.memory.orchestrator import MemoryPolicyError
from app.models.memory import (
    MemoryCategory,
    MemoryCreateRequest,
    MemoryListResponse,
    MemoryRecordDocument,
    MemoryRecordPublic,
    MemorySearchResponse,
    MemorySettingsDocument,
    MemorySettingsPublic,
    MemorySettingsUpdateRequest,
    MemoryUpdateRequest,
)

router = APIRouter(prefix="/memories", tags=["memories"])


def _to_public(doc: MemoryRecordDocument) -> MemoryRecordPublic:
    return MemoryRecordPublic(
        memory_id=doc.memory_id,
        category=doc.category,
        key=doc.key,
        content=doc.sanitized_content,
        source_run_id=doc.source_run_id,
        project_id=doc.project_id,
        consent_source=doc.consent_source,
        status=doc.status,
        superseded_by=doc.superseded_by,
        pii_redacted=doc.pii_redacted,
        redaction_count=doc.redaction_count,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
        expires_at=doc.expires_at,
    )


def _settings_to_public(doc: MemorySettingsDocument) -> MemorySettingsPublic:
    return MemorySettingsPublic(
        memory_enabled=doc.memory_enabled,
        allow_research_continuity=doc.allow_research_continuity,
        allow_preference_memory=doc.allow_preference_memory,
        allow_saved_notes=doc.allow_saved_notes,
        retention_days=doc.retention_days,
        updated_at=doc.updated_at,
    )


@router.get("", response_model=MemoryListResponse)
async def list_memories(
    current_user: CurrentUserDep,
    orch: MemoryOrchDep,
    category: MemoryCategory | None = None,
    include_superseded: bool = False,
    limit: int = Query(default=50, ge=1, le=200),
) -> MemoryListResponse:
    """List personal memories and active governance settings for the signed-in researcher."""
    items = await orch.list_memories(
        owner_user_id=current_user.id,
        category=category,
        include_superseded=include_superseded,
        limit=limit,
    )
    settings_doc = await orch.get_settings(current_user.id)
    public_items = [_to_public(item) for item in items]
    return MemoryListResponse(
        items=public_items,
        total=len(public_items),
        settings=_settings_to_public(settings_doc),
        mem0_active=orch.mem0_active,
    )


@router.post("", response_model=MemoryRecordPublic, status_code=status.HTTP_201_CREATED)
async def create_memory(
    payload: MemoryCreateRequest,
    current_user: CurrentUserDep,
    orch: MemoryOrchDep,
) -> MemoryRecordPublic:
    """Explicitly save a personal preference, research continuity note, or saved note."""
    try:
        created = await orch.save_explicit_memory(
            owner_user_id=current_user.id,
            request=payload,
        )
    except MemoryPolicyError as exc:
        code = (
            status.HTTP_403_FORBIDDEN
            if exc.reason_code in {"consent_required", "memory_disabled_by_user"}
            else status.HTTP_400_BAD_REQUEST
        )
        raise HTTPException(status_code=code, detail=str(exc)) from exc
    return _to_public(created)


@router.get("/settings", response_model=MemorySettingsPublic)
async def get_memory_settings(
    current_user: CurrentUserDep,
    orch: MemoryOrchDep,
) -> MemorySettingsPublic:
    """Fetch per-user memory consent, category toggles, and retention TTL."""
    doc = await orch.get_settings(current_user.id)
    return _settings_to_public(doc)


@router.patch("/settings", response_model=MemorySettingsPublic)
async def update_memory_settings(
    payload: MemorySettingsUpdateRequest,
    current_user: CurrentUserDep,
    orch: MemoryOrchDep,
) -> MemorySettingsPublic:
    """Update per-user memory consent, category toggles, and retention TTL."""
    doc = await orch.update_settings(current_user.id, payload)
    return _settings_to_public(doc)


@router.get("/search", response_model=MemorySearchResponse)
async def search_memories(
    current_user: CurrentUserDep,
    orch: MemoryOrchDep,
    q: str = Query(min_length=1, max_length=500),
    project_id: str | None = None,
    limit: int = Query(default=5, ge=1, le=20),
) -> MemorySearchResponse:
    """Search user-owned memories using the governed router and Mem0/MongoDB retrieval."""
    res = await orch.retrieve_for_query(
        owner_user_id=current_user.id,
        query=q,
        project_id=project_id,
        max_items=limit,
    )
    return MemorySearchResponse(
        query=q,
        items=[_to_public(item) for item in res.items],
        provider=res.provider_used,
        latency_ms=res.latency_ms,
    )


@router.patch("/{memory_id}", response_model=MemoryRecordPublic)
async def update_memory(
    memory_id: str,
    payload: MemoryUpdateRequest,
    current_user: CurrentUserDep,
    orch: MemoryOrchDep,
) -> MemoryRecordPublic:
    """Edit an active personal memory owned by the signed-in researcher."""
    try:
        updated = await orch.update_memory(
            owner_user_id=current_user.id,
            memory_id=memory_id,
            request=payload,
        )
    except MemoryPolicyError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found")
    return _to_public(updated)


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_memory(
    memory_id: str,
    current_user: CurrentUserDep,
    orch: MemoryOrchDep,
) -> Response:
    """Delete a single personal memory from MongoDB and Mem0."""
    deleted = await orch.delete_memory(owner_user_id=current_user.id, memory_id=memory_id)
    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Memory not found")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("", status_code=status.HTTP_200_OK)
async def clear_memories(
    current_user: CurrentUserDep,
    orch: MemoryOrchDep,
) -> dict[str, int]:
    """Delete all personal memories for the signed-in researcher across MongoDB and Mem0."""
    count = await orch.clear_all_memories(owner_user_id=current_user.id)
    return {"deleted_count": count}
