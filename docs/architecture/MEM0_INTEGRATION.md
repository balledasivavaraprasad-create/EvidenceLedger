# EvidenceLedger — Mem0 Integration Architecture

## 1. Provider Abstraction & Configuration

`backend/app/memory/provider.py` defines `MemoryProvider` with two implementations:

1. `NullMemoryProvider`: Used when `ENABLE_MEMORY=false`, `ENABLE_MEM0=false`, or `GEMINI_API_KEY` / `PINECONE_API_KEY` is absent.
2. `Mem0MemoryProvider`: Lazily wraps `mem0ai==2.2.1` (`mem0.Memory.from_config`) reusing existing EvidenceLedger credentials and infrastructure with **no OpenAI dependency** and **no extra paid database**:
   - **LLM:** `gemini` (`settings.gemini_model`, e.g., `gemini-3.5-flash-lite`).
   - **Embedder:** `gemini` (`models/gemini-embedding-001`, `embedding_dims=768`).
   - **Vector Store:** `pinecone` (`evidenceledger-dense-v1`), strictly isolated in namespace `mem0-personal-memory` (separate from `public-corpus` and `user-{id}` scientific evidence namespaces).
   - **Telemetry:** `MEM0_TELEMETRY=false` is set prior to initialization.

## 2. Explicit Write Mode (`infer=False`)

`Mem0MemoryProvider.add_memory` always passes `infer=False` when indexing explicit user-consented memory. This prevents silent background LLM fact-extraction calls, keeps write latency predictable, and guarantees that the exact sanitized string approved by `MemorySecurityGuard` is indexed.

## 3. Bounded Execution & Graceful Fallback

Every Mem0 call runs inside `asyncio.wait_for(asyncio.to_thread(...), timeout=settings.memory_provider_timeout_sec)` (default `2.5s`). If Mem0 initialization, Pinecone connectivity, or Gemini embedding fails or times out, `MemoryOrchestrator` logs only the exception type and falls back cleanly to `MemoryRepository.find_relevant_fallback` in MongoDB without failing the research run.
