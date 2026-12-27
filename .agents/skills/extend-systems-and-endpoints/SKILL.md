---
name: extend-systems-and-endpoints
description: >-
  Guides modifying existing API endpoints, adding new endpoints to an existing
  system, adding a new external system module (e.g., hr, fleet, crm), or adding
  new infrastructure adapters under app/infrastructure/ (strictly outside
  app/core/) without modifying core logic, existing system clients, or
  duplicating HTTP/cache/AI infrastructure. Use whenever the user asks to add,
  update, or integrate an endpoint, external system, or infrastructure component.
---

# Extending Systems, Endpoints & Infrastructure

Follow this runbook to modify endpoints, add endpoints, plug in new external
systems, or add infrastructure adapters while keeping `app/core/`, existing
`app/systems/*`, `app/infrastructure/*`, `app/ai/*`, and `app/main.py` isolated.

For ready-to-copy module skeletons, read
[templates.md](./references/templates.md).

You can also scaffold or update systems and endpoints directly via the CLI tool:
- Windows CMD: `.agents\skills\extend-systems-and-endpoints\scripts\extend.cmd`
- Python: [extend.py](./scripts/extend.py)

```powershell
# Add a new external system (Workflow C)
.agents\skills\extend-systems-and-endpoints\scripts\extend.cmd add-system hr --pascal-name HR

# Remove an external system slice and unwire DI/routes
.agents\skills\extend-systems-and-endpoints\scripts\extend.cmd remove-system hr

# Add a new endpoint to an existing system (Workflow B)
.agents\skills\extend-systems-and-endpoints\scripts\extend.cmd add-endpoint accounting cash_flow --path /cash-flow

# Inspect or update an existing endpoint slice (Workflow A)
.agents\skills\extend-systems-and-endpoints\scripts\extend.cmd modify-endpoint accounting income_statement --new-path /income-statement-v2 --dry-run
```

## 1. Strict Core-Protection Rules

- **Never modify** these when changing/adding endpoints or systems:
  - `app/main.py`
  - `app/core/logging.py` and `app/core/exceptions.py`
  - `app/infrastructure/http/*` (`SharedHTTPClient` already handles base URL,
    SSL, pooling, bearer auth, retries, timeout, and logging)
  - `app/infrastructure/cache/*` and `app/infrastructure/vector_store/*`
  - `app/systems/base/*`
  - Unrelated system packages (e.g., do not touch `accounting/` when adding `hr/`)
  - `app/ai/providers/*`, `app/ai/prompts/*`, `app/ai/rag/*`, `app/ai/workflows/*`
- **Keep `app/infrastructure/` strictly outside `app/core/`**:
  - `app/core/` is **only** for app-level configuration (`config.py`), logging
    (`logging.py`), base exceptions (`exceptions.py`), and thin FastAPI DI
    accessors (`AppContainer.py`).
  - **Never** create, move, or implement infrastructure code (HTTP clients,
    Redis, SQLite/DB drivers, vector stores, queues, storage, SDK wrappers, or
    connection pools) inside `app/core/`.
  - All infrastructure lives strictly in top-level `app/infrastructure/<capability>/`
    and must stay completely separate from `app/core/`.
  - Never create `httpx.AsyncClient` directly outside `app/infrastructure/http/client.py`.
  - Never add HTTP calls, SQL/Redis clients, or business logic inside route files.
  - Never mix endpoints or schemas from two systems in the same module.
- **Never leave empty placeholder files or classes.**

### Allowed Minimal Registration Points (Only When Required)

| Task | Files Touched Outside the Feature Slice |
| --- | --- |
| Modify existing endpoint | **None** |
| Add endpoint to existing system | **None** (optional `app/services/tool_registry.py` only if AI should call it) |
| Add new external system | Only `app/core/AppContainer.py` (thin DI registration) and `app/api/v1/router.py` (mount router). Touch `app/core/config.py` + `.env.example` **only** if it has a new base URL or token. |
| Add new infrastructure | New standalone package strictly under **`app/infrastructure/<capability>/`** (never inside `app/core/`). Optional env var names in `app/core/config.py` + `.env.example` and a thin `Depends()` getter / lifecycle hook in `app/core/AppContainer.py` — no infrastructure logic in `app/core/`. |

---

## 2. Workflow A: Modify an Existing Endpoint

Change **only** the owning system slice:

1. **Path / URL change**: Update the constant in `app/systems/<system>/endpoints.py`.
2. **Request / query / path param change**: Update:
   - `app/systems/<system>/client.py` (pass params through `self._get(...)` / `self._post(...)`)
   - `app/services/<system>_service.py` (keep method signature aligned)
   - `app/api/v1/<system>_routes.py` (update FastAPI `Query` / path validation)
3. **Response contract change**: Update the matching Pydantic model in
   `app/systems/<system>/schemas.py` (keep inheriting `DotNetModel` for upstream compatibility).
4. **AI tool impact**: If the endpoint is exposed in `app/services/tool_registry.py`,
   update its parameter description or handler mapping there.
5. **Backward compatibility**: Remember `app/api/router.py` also mounts the same
   v1 routers under `/api/data/<system>` — verify existing query aliases remain intact
   if `frontend/` or existing callers rely on them.
6. Update/add tests in `tests/`.

---

## 3. Workflow B: Add a New Endpoint to an Existing System

Work strictly inside one system (e.g., `accounting`, `inventory`, `orders`, `ai_context`):

1. **`app/systems/<system>/endpoints.py`**: Add an uppercase path constant built
   from `BASE` (use `{param}` placeholders for path IDs).
2. **`app/systems/<system>/schemas.py`**: Add the response/request Pydantic model
   inheriting from `DotNetModel` (reuse `PaginatedResponse` for paginated lists).
3. **`app/systems/<system>/client.py`**: Add an `async` method calling `self._get(...)`
   or `self._post(...)` with optional `access_token: str | None = None`.
4. **`app/services/<system>_service.py`**: Add a domain method calling the client
   and validating output via `validate_dict` / `validate_list`.
5. **`app/api/v1/<system>_routes.py`**: Add the route handler using `Depends(get_<system>_service)`.
   - **Important**: Place static sub-paths (e.g., `/summary`, `/list`) **before**
     dynamic path params (e.g., `/{item_id}`).
   - Keep the route thin: validation, service call, return result.
6. *(Optional)* **`app/services/tool_registry.py`**: Register a tool entry and
   service dispatch lambda only if the AI assistant should call this endpoint.
7. Add a unit test verifying the client calls the new endpoint constant and the
   route returns HTTP 200 with a mocked service.

---

## 4. Workflow C: Add a New External System (e.g., `hr`, `fleet`, `crm`)

Existing system clients must remain completely untouched.

1. Create `app/systems/<name>/` using the templates in
   [templates.md](./references/templates.md):
   - `__init__.py` — export client, endpoints, and exception
   - `endpoints.py` — centralized path constants only
   - `schemas.py` — Pydantic models inheriting `DotNetModel`
   - `exceptions.py` — subclass `SystemDomainError` with `system_name = "<name>"`
   - `client.py` — subclass `BaseSystemClient` (receives `SharedHTTPClient` via DI)
2. Create `app/services/<name>_service.py` wrapping `<Name>Client`.
3. Create `app/api/v1/<name>_routes.py` using `Depends(get_<name>_service)`.
4. **Minimal DI & Router registration**:
   - In `app/core/AppContainer.py`:
     - Add `<name>_client` and `<name>_service` fields to `AppContainer`.
     - Instantiate them in `build_container()`.
     - **If the new system uses a different host/token**: add env vars to
       `app/core/config.py` + `.env.example`, create a **second `SharedHTTPClient`**
       instance in `build_container()`, and call its `startup()` / `shutdown()` in
       `AppContainer`. Do not alter the existing `SharedHTTPClient` class.
     - Add `get_<name>_service(request: Request)`.
   - In `app/api/v1/router.py`: mount `<name>_router` at `prefix="/<name>"`.
5. *(Optional)* Register AI read tools in `app/services/tool_registry.py` routing
   through `<Name>Service`.
6. Add tests in `tests/` covering `<Name>Client`, `<Name>Service`, and `/api/v1/<name>/*`.

---

## 5. Workflow D: Add New Infrastructure (Strictly Outside `app/core/`)

All infrastructure belongs in its own top-level package under `app/infrastructure/<capability>/` — **never** inside `app/core/`, `app/systems/`, `app/services/`, or `app/api/`.

1. Create `app/infrastructure/<capability>/`:
   - `__init__.py` — export manager/service classes
   - `client.py` or `<tech>_client.py` — encapsulates the SDK/connection/pool
     with explicit `async def startup()` and `async def close()` lifecycle methods
   - `exceptions.py` — transport/infrastructure exceptions subclassing `AppError`
     or `ExternalSystemError` (optional, only when needed)
   - `<capability>_service.py` — high-level operations consumed by services/AI
2. Keep `app/core/` free of infrastructure implementation:
   - Do **not** put connection setup, retry logic, SDK imports, queries, or
     client classes inside `app/core/`.
   - Add **only** typed env var fields (`repr=False` for secrets) to
     `app/core/config.py` and document them in `.env.example`.
   - In `app/core/AppContainer.py`, keep only thin wiring (instantiate the
     manager, call its `startup()`/`close()`, and expose a `Depends()` getter).
3. Keep `app/core/logging.py` redaction rules covering any new secret formats;
   never log credentials, tokens, or raw sensitive payloads.
4. Add unit tests using fakes/transports (no live external network required).

---

## 6. Verification Checklist

Run these checks after any change:

1. **No ad-hoc HTTP clients and no infrastructure inside `app/core/`**:
   ```powershell
   Select-String -Path "app\systems\*.py","app\systems\**\*.py","app\services\*.py","app\api\**\*.py","app\core\*.py" -Pattern "httpx\.AsyncClient|redis\.from_url|chromadb\.PersistentClient"
   ```
   Expected: **no matches**.
2. **Route & OpenAPI check**:
   Verify the new/modified path appears in `app.openapi()["paths"]` and static
   sub-paths precede dynamic `/{id}` routes.
3. **Run the unit test suite**:
   ```powershell
   python -m unittest tests.test_conversation_and_cache tests.test_architecture -v
   ```
   (Use your installed Python path if `python` is not on `PATH`.)
4. **Confirm isolation**: Review `git diff --stat` (or changed files) to verify
   no unrelated system modules, `app/main.py`, `app/infrastructure/http/*`, or
   `app/ai/providers/*` were modified.
