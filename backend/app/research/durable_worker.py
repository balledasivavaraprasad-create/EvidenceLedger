import asyncio
import contextlib
import logging
import os
import socket
import uuid
from typing import Any

from app.core.config import Settings
from app.core.db import MongoDatabaseType
from app.core.telemetry import TelemetryManager
from app.literature.adapters.provider_registry import LiteratureProviderRegistry
from app.models.workspace import ResearchRunDocument
from app.repositories.workspaces import WorkspaceRepository
from app.research.orchestrator import UnifiedResearchOrchestrator

_LOGGER = logging.getLogger(__name__)


class DurableResearchWorker:
    """MongoDB-backed durable worker with atomic leases, heartbeats, and restart recovery."""

    def __init__(
        self,
        *,
        db: MongoDatabaseType,
        settings: Settings,
        registry: LiteratureProviderRegistry,
        http_client: Any,
        telemetry: TelemetryManager | None = None,
        max_concurrency: int = 2,
        lease_sec: float = 30.0,
        heartbeat_interval_sec: float = 8.0,
        poll_interval_sec: float = 2.0,
    ) -> None:
        self._db = db
        self._settings = settings
        self._registry = registry
        self._http = http_client
        self._telemetry = telemetry
        self._repo = WorkspaceRepository(db)
        self._worker_id = f"{socket.gethostname()}-{os.getpid()}-{uuid.uuid4().hex[:8]}"
        self._semaphore = asyncio.Semaphore(max_concurrency)
        self._lease_sec = lease_sec
        self._heartbeat_interval_sec = heartbeat_interval_sec
        self._poll_interval_sec = poll_interval_sec
        self._wake_event = asyncio.Event()
        self._stop_event = asyncio.Event()
        self._loop_task: asyncio.Task[None] | None = None
        self._active_tasks: set[asyncio.Task[None]] = set()

    @property
    def worker_id(self) -> str:
        return self._worker_id

    def notify(self) -> None:
        """Wake worker immediately when a new research run is queued."""
        self._wake_event.set()

    async def start(self) -> None:
        """Reclaim any stale interrupted runs and launch the supervised worker loop."""
        reclaimed = await self._repo.reclaim_stale_runs(max_attempts=3)
        if reclaimed:
            _LOGGER.info("Reclaimed %d stale research run(s) on worker startup", reclaimed)
        self._stop_event.clear()
        self._loop_task = asyncio.create_task(self._run_loop())

    async def stop(self) -> None:
        """Gracefully stop polling and wait briefly for active tasks on shutdown."""
        self._stop_event.set()
        self._wake_event.set()
        if self._loop_task is not None:
            self._loop_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._loop_task
        for task in list(self._active_tasks):
            task.cancel()
        if self._active_tasks:
            await asyncio.gather(*self._active_tasks, return_exceptions=True)

    async def _heartbeat_loop(self, run_id: str, stop_hb: asyncio.Event) -> None:
        while not stop_hb.is_set():
            try:
                await asyncio.wait_for(stop_hb.wait(), timeout=self._heartbeat_interval_sec)
            except TimeoutError:
                try:
                    alive = await self._repo.renew_lease(
                        run_id, worker_id=self._worker_id, lease_sec=self._lease_sec
                    )
                    if not alive:
                        break
                except Exception as exc:
                    _LOGGER.warning("Lease heartbeat error run=%s: %s", run_id, type(exc).__name__)

    async def _execute_claimed_run(self, run: ResearchRunDocument) -> None:
        stop_hb = asyncio.Event()
        hb_task = asyncio.create_task(self._heartbeat_loop(run.id, stop_hb))
        try:
            orchestrator = UnifiedResearchOrchestrator(
                db=self._db,
                settings=self._settings,
                registry=self._registry,
                http_client=self._http,
                telemetry=self._telemetry,
            )
            await orchestrator.execute_run(run, user_pico=run.pico)
        except asyncio.CancelledError:
            _LOGGER.info(
                "Worker cancelled active execution run=%s (lease will expire/reclaim)",
                run.id,
            )
            raise
        except Exception as exc:
            _LOGGER.exception("Durable worker run=%s error: %s", run.id, type(exc).__name__)
        finally:
            stop_hb.set()
            hb_task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await hb_task
            await self._repo.release_lease(run.id, worker_id=self._worker_id)
            self._semaphore.release()

    async def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            await self._semaphore.acquire()
            if self._stop_event.is_set():
                self._semaphore.release()
                break
            try:
                claimed = await self._repo.claim_next_run(
                    worker_id=self._worker_id,
                    lease_sec=self._lease_sec,
                    max_attempts=3,
                )
            except Exception as exc:
                self._semaphore.release()
                _LOGGER.warning("Claim poll error: %s", type(exc).__name__)
                await asyncio.sleep(self._poll_interval_sec)
                continue

            if claimed is None:
                self._semaphore.release()
                self._wake_event.clear()
                try:
                    await asyncio.wait_for(self._wake_event.wait(), timeout=self._poll_interval_sec)
                except TimeoutError:
                    pass
                continue

            task = asyncio.create_task(self._execute_claimed_run(claimed))
            self._active_tasks.add(task)
            task.add_done_callback(self._active_tasks.discard)
