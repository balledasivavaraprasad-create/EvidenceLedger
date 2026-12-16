import time
from dataclasses import dataclass, field

from app.core.config import Settings
from app.memory.provider import MemoryProvider, NullMemoryProvider, build_memory_provider
from app.memory.router import MemoryRouteDecision, MemoryRouter, infer_preference_key
from app.memory.security import MemorySecurityGuard
from app.models.memory import (
    MemoryCategory,
    MemoryCreateRequest,
    MemoryRecordDocument,
    MemorySettingsDocument,
    MemorySettingsUpdateRequest,
    MemoryUpdateRequest,
)
from app.repositories.memory import MemoryRepository


@dataclass(slots=True)
class RetrievedMemoryContext:
    """Bounded, sanitized memory context retrieved for a research query."""

    items: list[MemoryRecordDocument] = field(default_factory=list)
    route_decision: MemoryRouteDecision = field(
        default_factory=lambda: MemoryRouteDecision(should_read=False)
    )
    provider_used: str = "disabled"
    latency_ms: float = 0.0
    continuity_requested: bool = False


class MemoryPolicyError(ValueError):
    """Raised when a memory write violates consent, settings, or security policy."""

    def __init__(self, reason_code: str, message: str) -> None:
        super().__init__(message)
        self.reason_code = reason_code


class MemoryOrchestrator:
    """Coordinates governed memory reads, explicit writes, Mem0 sync, and cascade deletion."""

    def __init__(
        self,
        *,
        repo: MemoryRepository,
        settings: Settings,
        provider: MemoryProvider | None = None,
        router: MemoryRouter | None = None,
        security: MemorySecurityGuard | None = None,
    ) -> None:
        self._repo = repo
        self._settings = settings
        self._provider = provider or build_memory_provider(settings)
        self._router = router or MemoryRouter()
        self._security = security or MemorySecurityGuard()

    @property
    def mem0_active(self) -> bool:
        return self._provider.is_enabled

    async def get_settings(self, owner_user_id: str) -> MemorySettingsDocument:
        return await self._repo.get_settings(
            owner_user_id, default_ttl_days=self._settings.memory_default_ttl_days
        )

    async def update_settings(
        self, owner_user_id: str, req: MemorySettingsUpdateRequest
    ) -> MemorySettingsDocument:
        return await self._repo.upsert_settings(
            owner_user_id,
            memory_enabled=req.memory_enabled,
            allow_research_continuity=req.allow_research_continuity,
            allow_preference_memory=req.allow_preference_memory,
            allow_saved_notes=req.allow_saved_notes,
            retention_days=req.retention_days,
            default_ttl_days=self._settings.memory_default_ttl_days,
        )

    @staticmethod
    def _allowed_categories(
        user_settings: MemorySettingsDocument, requested: list[MemoryCategory]
    ) -> list[MemoryCategory]:
        allowed: list[MemoryCategory] = []
        for cat in requested:
            if cat == "personal_preferences" and user_settings.allow_preference_memory:
                allowed.append(cat)
            elif cat == "research_history" and user_settings.allow_research_continuity:
                allowed.append(cat)
            elif cat == "saved_notes" and user_settings.allow_saved_notes:
                allowed.append(cat)
        return allowed

    async def retrieve_for_query(
        self,
        *,
        owner_user_id: str,
        query: str,
        project_id: str | None = None,
        max_items: int | None = None,
    ) -> RetrievedMemoryContext:
        """Retrieve bounded, sanitized, user-authorized memory only when routing requires it."""
        t0 = time.perf_counter()
        if not self._settings.enable_memory:
            return RetrievedMemoryContext(
                provider_used="disabled",
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            )

        decision = self._router.route(query, has_project_context=bool(project_id))
        if not decision.should_read:
            return RetrievedMemoryContext(
                route_decision=decision,
                provider_used="skipped_by_router",
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            )

        user_settings = await self.get_settings(owner_user_id)
        if not user_settings.memory_enabled:
            return RetrievedMemoryContext(
                route_decision=decision,
                provider_used="disabled_by_user",
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            )

        allowed_cats = self._allowed_categories(user_settings, decision.categories)
        if not allowed_cats:
            return RetrievedMemoryContext(
                route_decision=decision,
                provider_used="categories_disabled",
                latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            )

        limit = max_items or self._settings.memory_max_retrieved_items
        records: list[MemoryRecordDocument] = []
        provider_used = "mongodb_fallback"

        if self._provider.is_enabled and not isinstance(self._provider, NullMemoryProvider):
            hits = await self._provider.search_memories(
                user_id=owner_user_id,
                query=query,
                limit=limit,
                categories=list(allowed_cats),
            )
            if hits:
                seen_ids: set[str] = set()
                for hit in hits:
                    if not hit.memory_id or hit.memory_id in seen_ids:
                        continue
                    doc = await self._repo.get_memory(owner_user_id, hit.memory_id)
                    if doc is None or doc.status != "active" or doc.category not in allowed_cats:
                        continue
                    seen_ids.add(doc.memory_id)
                    records.append(doc)
                    if len(records) >= limit:
                        break
                if records:
                    provider_used = "mem0"

        if not records:
            records = await self._repo.find_relevant_fallback(
                owner_user_id,
                query=query,
                categories=allowed_cats,
                limit=limit,
            )

        sanitized_records = [
            doc.model_copy(
                update={
                    "sanitized_content": self._security.sanitize_for_prompt(doc.sanitized_content)
                }
            )
            for doc in records[:limit]
        ]
        return RetrievedMemoryContext(
            items=sanitized_records,
            route_decision=decision,
            provider_used=provider_used,
            latency_ms=round((time.perf_counter() - t0) * 1000, 2),
            continuity_requested=decision.continuity_requested,
        )

    async def save_explicit_memory(
        self,
        *,
        owner_user_id: str,
        request: MemoryCreateRequest,
    ) -> MemoryRecordDocument:
        """Persist explicit user-approved memory after security & PII sanitization."""
        if not self._settings.enable_memory:
            raise MemoryPolicyError("memory_disabled", "Memory subsystem is disabled.")
        if not request.confirm_consent:
            raise MemoryPolicyError(
                "consent_required", "Explicit user consent is required to store personal memory."
            )

        user_settings = await self.get_settings(owner_user_id)
        if not user_settings.memory_enabled:
            raise MemoryPolicyError(
                "memory_disabled_by_user", "User has disabled personal memory storage."
            )
        if not self._allowed_categories(user_settings, [request.category]):
            raise MemoryPolicyError(
                "category_disabled",
                f"User settings disallow storing '{request.category}' memory.",
            )

        sec = self._security.validate_and_sanitize_write(request.content)
        if not sec.allowed:
            raise MemoryPolicyError(sec.reason_code, sec.blocked_reason or "Memory rejected.")

        inferred_key = request.key
        if not inferred_key and request.category == "personal_preferences":
            inferred_key = infer_preference_key(sec.sanitized_content)

        doc = MemoryRecordDocument(
            owner_user_id=owner_user_id,
            category=request.category,
            key=inferred_key,
            content=sec.sanitized_content,
            sanitized_content=sec.sanitized_content,
            source_run_id=request.source_run_id,
            project_id=request.project_id,
            consent_source=request.consent_source,
            pii_redacted=sec.pii_redacted,
            redaction_count=sec.redaction_count,
        )
        created, superseded_mem0_ids = await self._repo.create_memory(
            doc, retention_days=user_settings.retention_days
        )
        for old_mem0_id in superseded_mem0_ids:
            await self._provider.delete_memory(mem0_id=old_mem0_id)

        if self._provider.is_enabled:
            mem0_id = await self._provider.add_memory(
                user_id=owner_user_id,
                content=created.sanitized_content,
                memory_id=created.memory_id,
                category=created.category,
                metadata={
                    "key": created.key or "",
                    "source_run_id": created.source_run_id or "",
                    "project_id": created.project_id or "",
                },
            )
            if mem0_id:
                await self._repo.set_mem0_id(owner_user_id, created.memory_id, mem0_id)
                created = created.model_copy(update={"mem0_id": mem0_id})

        return created

    async def list_memories(
        self,
        *,
        owner_user_id: str,
        category: MemoryCategory | None = None,
        include_superseded: bool = False,
        limit: int = 50,
    ) -> list[MemoryRecordDocument]:
        return await self._repo.list_memories(
            owner_user_id,
            category=category,
            include_superseded=include_superseded,
            limit=limit,
        )

    async def update_memory(
        self,
        *,
        owner_user_id: str,
        memory_id: str,
        request: MemoryUpdateRequest,
    ) -> MemoryRecordDocument | None:
        sec = self._security.validate_and_sanitize_write(request.content)
        if not sec.allowed:
            raise MemoryPolicyError(sec.reason_code, sec.blocked_reason or "Memory rejected.")
        updated = await self._repo.update_memory(
            owner_user_id,
            memory_id,
            content=sec.sanitized_content,
            sanitized_content=sec.sanitized_content,
            key=request.key,
            pii_redacted=sec.pii_redacted,
            redaction_count=sec.redaction_count,
        )
        if updated is not None and updated.mem0_id and self._provider.is_enabled:
            await self._provider.update_memory(
                mem0_id=updated.mem0_id, content=updated.sanitized_content
            )
        return updated

    async def delete_memory(self, *, owner_user_id: str, memory_id: str) -> bool:
        deleted = await self._repo.delete_memory(owner_user_id, memory_id)
        if deleted is None:
            return False
        if deleted.mem0_id and self._provider.is_enabled:
            await self._provider.delete_memory(mem0_id=deleted.mem0_id)
        return True

    async def clear_all_memories(self, *, owner_user_id: str) -> int:
        deleted_docs = await self._repo.clear_all_memories(owner_user_id)
        if self._provider.is_enabled:
            await self._provider.delete_all_user_memories(user_id=owner_user_id)
        return len(deleted_docs)
