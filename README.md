# Accounting AI – Modular Python Service

This service uses a modular, clean-architecture layout with **no tenant concept and no Docker files**. It focuses on:
- Understanding natural-language questions (including ambiguous multi-turn clarifications).
- Extracting structured queries (intent, metrics, period, filters) preserved across turns.
- Retrieving reference knowledge and similar prior questions with multilingual embeddings and ChromaDB (SQLite-backed).
- Caching authoritative API data and generated answers in Redis using deterministic structured-query keys.
- Switching cleanly between AI providers (**Gemini** and **Claude**).

## Architecture Overview

```text
app/
├── main.py                         # FastAPI factory, lifespan, middleware, static frontend
├── core/                           # Centralized config, secret-redacting logging, exceptions, DI container
├── infrastructure/
│   ├── http/                       # SharedHTTPClient (pooling, auth headers, timeout, SSL, retry, logging)
│   ├── cache/                      # RedisClientManager, deterministic keys, CacheService (+ fallback)
│   └── vector_store/               # SentenceTransformer EmbeddingService + ChromaVectorStore (storage/chroma/chroma.sqlite3)
├── systems/
│   ├── base/                       # BaseSystemClient (injected SharedHTTPClient), shared schemas & exceptions
│   ├── accounting/                 # client.py, endpoints.py, schemas.py, exceptions.py
│   ├── inventory/                  # client.py, endpoints.py, schemas.py, exceptions.py
│   ├── orders/                     # client.py, endpoints.py, schemas.py, exceptions.py
│   └── ai_context/                 # client.py, endpoints.py, schemas.py, exceptions.py
├── services/                       # Domain business services + ToolRegistry (no direct HTTP routing)
├── ai/
│   ├── schemas.py                  # AskRequest, IngestRequest, PeriodRange, ConversationState
│   ├── json_parser.py              # Leaf JSON extraction/repair helper
│   ├── providers/                  # AIProvider protocol, GeminiProvider, ClaudeProvider, AIProviderFactory
│   ├── prompts/                    # Provider-neutral understand & answer prompt templates
│   ├── rag/                        # Async-safe KnowledgeService wrapping ChromaVectorStore
│   └── workflows/                  # Normalizers, ConversationManager, QuestionWorkflow
└── api/
    ├── router.py                   # Mounts /api/v1/* + legacy /api/data/* & root compatibility routes
    └── v1/                         # health_routes, ai_routes, accounting_routes, inventory_routes, orders_routes
```

### Dependency Flow
`api/v1/*` → `services/*` & `ai/workflows/*` → `systems/*` → `infrastructure/http/*`

AI workflows access business data through `ToolRegistry` and domain services (`AccountingService`, `SystemOverviewService`, etc.) instead of calling external APIs directly.

## Run
1. Copy `.env.example` to `.env`.
2. Configure `AI_PROVIDER` (`gemini` or `claude`), the corresponding API key (`GEMINI_API_KEY` or `ANTHROPIC_API_KEY`), and `DOTNET_API_BASE_URL`.
3. Install Redis and Python 3.11+.
4. `pip install -r requirements.txt`
5. `uvicorn app.main:app --reload --port 8000`

## API Endpoints
### Versioned Primary Routes (`/api/v1`)
- `GET /api/v1/health`
- `POST /api/v1/cache/invalidate`
- `POST /api/v1/ask`
- `POST /api/v1/knowledge/ingest`
- `GET /api/v1/accounting` & `/api/v1/accounting/*` (14 endpoints + bundle)
- `GET /api/v1/inventory` & `/api/v1/inventory/*` (11 endpoints + bundle)
- `GET /api/v1/orders` & `/api/v1/orders/*` (10 endpoints + bundle)
- `GET /api/v1/ai/{health,data-summary,accounting-context,inventory-context,orders-context}`

Legacy root (`/health`, `/ask`, `/knowledge/ingest`, `/cache/invalidate`) and `/api/data/*` routes remain mounted for backward compatibility with `frontend/app.js` and existing clients.

## Adding a New External System (e.g. `hr` or `fleet`)
No existing system client needs to be modified:
1. Create `app/systems/<name>/` containing `endpoints.py`, `schemas.py`, `client.py` (inheriting `BaseSystemClient`), and `exceptions.py`.
2. Add any new host/token env vars to `app/core/config.py` and `.env.example`.
3. Create `app/services/<name>_service.py` wrapping the new system client.
4. Wire the client and service in `app/core/AppContainer.py`.
5. Add `app/api/v1/<name>_routes.py` and register it in `app/api/v1/router.py`.
6. Optionally expose read tools in `app/services/tool_registry.py` for AI workflows.

## Tests
```powershell
python -m unittest tests.test_conversation_and_cache tests.test_architecture -v
```
