#!/usr/bin/env python3
"""
CLI scaffolder for extend-systems-and-endpoints:
  - add-system:       Scaffold a new external system (Workflow C)
  - remove-system:    Remove an external system slice and unwire DI/routes
  - add-endpoint:     Add a new endpoint to an existing system (Workflow B)
  - modify-endpoint:  Inspect or update an existing endpoint slice (Workflow A)
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[4]
APP_DIR = ROOT_DIR / "app"
TESTS_DIR = ROOT_DIR / "tests"


def _to_pascal_case(name: str) -> str:
    parts = [p for p in re.split(r"[^a-zA-Z0-9]+", name) if p]
    return "".join(p.upper() if len(p) <= 2 else p.capitalize() for p in parts)


def _to_snake_case(name: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", name.strip()).strip("_").lower()
    if not s or not re.match(r"^[a-z][a-z0-9_]*$", s):
        raise ValueError(f"Invalid identifier: {name!r}")
    return s


def _write_or_preview(path: Path, content: str, *, dry_run: bool, overwrite: bool = False) -> None:
    if path.exists() and not overwrite:
        raise FileExistsError(f"File already exists: {path.relative_to(ROOT_DIR)}")
    if dry_run:
        print(f"[DRY-RUN] Would write {path.relative_to(ROOT_DIR)}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"[CREATED] {path.relative_to(ROOT_DIR)}")


def _edit_or_preview(path: Path, new_content: str, *, dry_run: bool, label: str) -> None:
    if dry_run:
        print(f"[DRY-RUN] Would update {path.relative_to(ROOT_DIR)} ({label})")
        return
    path.write_text(new_content, encoding="utf-8")
    print(f"[UPDATED] {path.relative_to(ROOT_DIR)} ({label})")


def _resolve_container_path() -> Path:
    for candidate in ("app_container.py", "AppContainer.py", "dependencies.py"):
        p = APP_DIR / "core" / candidate
        if p.exists():
            return p
    raise FileNotFoundError("DI container module not found in app/core/")


def _insert_before_marker(text: str, marker: str, addition: str) -> str:
    idx = text.find(marker)
    if idx == -1:
        raise ValueError(f"Marker not found: {marker!r}")
    return text[:idx] + addition + text[idx:]


def cmd_add_system(args: argparse.Namespace) -> int:
    sys_name = _to_snake_case(args.name)
    pascal = args.pascal_name or _to_pascal_case(sys_name)
    dry_run = args.dry_run
    deps_path = _resolve_container_path()
    deps_module = deps_path.stem

    sys_dir = APP_DIR / "systems" / sys_name
    if sys_dir.exists() and not dry_run:
        print(f"Error: system '{sys_name}' already exists at {sys_dir}", file=sys.stderr)
        return 1

    endpoints_py = f'''from __future__ import annotations


class {pascal}Endpoints:
    """Centralized endpoint paths for the {pascal} API."""

    BASE = "/api/{sys_name}"
    ITEMS = f"{{BASE}}/items"
    ITEM_BY_ID = f"{{BASE}}/items/{{{{item_id}}}}"
'''

    schemas_py = f'''from __future__ import annotations

from app.systems.base.schemas import DotNetModel


class {pascal}ItemResponse(DotNetModel):
    id: int
    name: str
'''

    exceptions_py = f'''from __future__ import annotations

from app.systems.base.exceptions import SystemDomainError


class {pascal}SystemError(SystemDomainError):
    """Raised on {pascal} system integration failures."""

    system_name = "{sys_name}"
'''

    client_py = f'''from __future__ import annotations

from typing import Any

from app.systems.{sys_name}.endpoints import {pascal}Endpoints
from app.systems.base.client import BaseSystemClient


class {pascal}Client(BaseSystemClient):
    """Dedicated HTTP client for {pascal} API endpoints."""

    async def get_items(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            {pascal}Endpoints.ITEMS,
            {{"page": page, "pageSize": page_size}},
            access_token=access_token,
            response_language=response_language,
        )

    async def get_item_by_id(
        self,
        item_id: int,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        return await self._get(
            {pascal}Endpoints.ITEM_BY_ID.format(item_id=item_id),
            access_token=access_token,
            response_language=response_language,
        )
'''

    init_py = f'''from app.systems.{sys_name}.client import {pascal}Client
from app.systems.{sys_name}.endpoints import {pascal}Endpoints
from app.systems.{sys_name}.exceptions import {pascal}SystemError

__all__ = [
    "{pascal}Client",
    "{pascal}Endpoints",
    "{pascal}SystemError",
]
'''

    service_py = f'''from __future__ import annotations

from typing import Any

from app.services.pagination import validate_dict
from app.systems.{sys_name}.client import {pascal}Client
from app.systems.{sys_name}.schemas import {pascal}ItemResponse
from app.systems.base.schemas import PaginatedResponse


class {pascal}Service:
    """Business domain service for {pascal}."""

    def __init__(self, client: {pascal}Client) -> None:
        self._client = client

    async def get_items(
        self,
        *,
        page: int = 1,
        page_size: int = 20,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_items(
            page=page,
            page_size=page_size,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict(PaginatedResponse, data)

    async def get_item_by_id(
        self,
        item_id: int,
        *,
        access_token: str | None = None,
        response_language: str = "en",
    ) -> dict[str, Any]:
        data = await self._client.get_item_by_id(
            item_id=item_id,
            access_token=access_token,
            response_language=response_language,
        )
        return validate_dict({pascal}ItemResponse, data)
'''

    routes_py = f'''from __future__ import annotations

from fastapi import APIRouter, Depends, Query

from app.core.{deps_module} import get_{sys_name}_service
from app.services.{sys_name}_service import {pascal}Service

router = APIRouter(tags=["{pascal}"])


# Static sub-paths must precede /{{item_id}}
@router.get("/items")
async def get_items(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, alias="pageSize", ge=1, le=100),
    service: {pascal}Service = Depends(get_{sys_name}_service),
):
    return await service.get_items(page=page, page_size=page_size)


@router.get("/items/{{item_id}}")
async def get_item_by_id(
    item_id: int,
    service: {pascal}Service = Depends(get_{sys_name}_service),
):
    return await service.get_item_by_id(item_id=item_id)
'''

    test_py = f'''from __future__ import annotations

import unittest
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.{deps_module} import build_container
from app.main import create_app
from app.services.{sys_name}_service import {pascal}Service
from app.systems.{sys_name}.client import {pascal}Client
from app.systems.{sys_name}.endpoints import {pascal}Endpoints


class {pascal}SystemTests(unittest.IsolatedAsyncioTestCase):
    async def test_client_calls_endpoints_with_injected_http(self):
        mock_http = AsyncMock()
        mock_http.get = AsyncMock(return_value={{"id": 1, "name": "Sample"}})
        client = {pascal}Client(mock_http)

        await client.get_item_by_id(1, access_token="tok")
        mock_http.get.assert_awaited_once_with(
            {pascal}Endpoints.ITEM_BY_ID.format(item_id=1),
            params=None,
            access_token="tok",
            response_language="en",
        )

    def test_v1_routes_registered(self):
        cfg = Settings(_env_file=None, gemini_api_key="", anthropic_api_key="")
        container = build_container(cfg)
        container.{sys_name}_service = AsyncMock(spec={pascal}Service)
        container.{sys_name}_service.get_items = AsyncMock(
            return_value={{"totalCount": 0, "page": 1, "pageSize": 20, "totalPages": 0, "items": []}}
        )
        app = create_app(cfg=cfg, container=container)
        with TestClient(app) as client:
            res = client.get("/api/v1/{sys_name}/items")
            self.assertEqual(res.status_code, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
'''

    _write_or_preview(sys_dir / "__init__.py", init_py, dry_run=dry_run)
    _write_or_preview(sys_dir / "endpoints.py", endpoints_py, dry_run=dry_run)
    _write_or_preview(sys_dir / "schemas.py", schemas_py, dry_run=dry_run)
    _write_or_preview(sys_dir / "exceptions.py", exceptions_py, dry_run=dry_run)
    _write_or_preview(sys_dir / "client.py", client_py, dry_run=dry_run)
    _write_or_preview(APP_DIR / "services" / f"{sys_name}_service.py", service_py, dry_run=dry_run)
    _write_or_preview(APP_DIR / "api" / "v1" / f"{sys_name}_routes.py", routes_py, dry_run=dry_run)
    _write_or_preview(TESTS_DIR / f"test_system_{sys_name}.py", test_py, dry_run=dry_run)

    # Wire into DI container (app/core/{deps_module}.py)
    deps_text = deps_path.read_text(encoding="utf-8")
    if f"get_{sys_name}_service" not in deps_text:
        deps_text = _insert_before_marker(
            deps_text,
            "from app.services.accounting_service import AccountingService",
            f"from app.services.{sys_name}_service import {pascal}Service\n",
        )
        deps_text = _insert_before_marker(
            deps_text,
            "from app.systems.accounting.client import AccountingClient",
            f"from app.systems.{sys_name}.client import {pascal}Client\n",
        )
        deps_text = _insert_before_marker(
            deps_text,
            "    accounting_client: AccountingClient\n",
            f"    {sys_name}_client: {pascal}Client\n",
        )
        deps_text = _insert_before_marker(
            deps_text,
            "    accounting_service: AccountingService\n",
            f"    {sys_name}_service: {pascal}Service\n",
        )
        deps_text = _insert_before_marker(
            deps_text,
            "    accounting_client = AccountingClient(http_client)\n",
            f"    {sys_name}_client = {pascal}Client(http_client)\n",
        )
        deps_text = _insert_before_marker(
            deps_text,
            "    accounting_service = AccountingService(accounting_client)\n",
            f"    {sys_name}_service = {pascal}Service({sys_name}_client)\n",
        )
        deps_text = _insert_before_marker(
            deps_text,
            "        accounting_client=accounting_client,\n",
            f"        {sys_name}_client={sys_name}_client,\n",
        )
        deps_text = _insert_before_marker(
            deps_text,
            "        accounting_service=accounting_service,\n",
            f"        {sys_name}_service={sys_name}_service,\n",
        )
        deps_text += (
            f"\n\ndef get_{sys_name}_service(request: Request) -> {pascal}Service:\n"
            f"    return get_container(request).{sys_name}_service\n"
        )
        _edit_or_preview(deps_path, deps_text, dry_run=dry_run, label=f"register {pascal}Client & {pascal}Service")

    # Mount in app/api/v1/router.py
    router_path = APP_DIR / "api" / "v1" / "router.py"
    router_text = router_path.read_text(encoding="utf-8")
    if f"{sys_name}_routes" not in router_text:
        router_text = _insert_before_marker(
            router_text,
            "from app.api.v1.accounting_routes import router as accounting_router",
            f"from app.api.v1.{sys_name}_routes import router as {sys_name}_router\n",
        )
        router_text += f'v1_router.include_router({sys_name}_router, prefix="/{sys_name}")\n'
        _edit_or_preview(router_path, router_text, dry_run=dry_run, label=f"mount /{sys_name} router")

    return 0


def cmd_add_endpoint(args: argparse.Namespace) -> int:
    sys_name = _to_snake_case(args.system)
    ep_name = _to_snake_case(args.endpoint)
    ep_const = ep_name.upper()
    ep_pascal = _to_pascal_case(ep_name)
    dry_run = args.dry_run
    http_method = args.method.upper()
    route_subpath = args.path if args.path.startswith("/") else f"/{args.path}"

    sys_dir = APP_DIR / "systems" / sys_name
    if not sys_dir.exists():
        print(f"Error: system '{sys_name}' does not exist under app/systems/", file=sys.stderr)
        return 1

    # 1. endpoints.py
    ep_path = sys_dir / "endpoints.py"
    ep_text = ep_path.read_text(encoding="utf-8")
    if f"{ep_const} =" not in ep_text:
        ep_text = ep_text.rstrip() + f'\n    {ep_const} = f"{{BASE}}{route_subpath}"\n'
        _edit_or_preview(ep_path, ep_text, dry_run=dry_run, label=f"add {ep_const}")

    # 2. schemas.py
    schema_name = f"{ep_pascal}Response"
    schemas_path = sys_dir / "schemas.py"
    schemas_text = schemas_path.read_text(encoding="utf-8")
    if f"class {schema_name}" not in schemas_text:
        schemas_text = (
            schemas_text.rstrip()
            + f"\n\n\nclass {schema_name}(DotNetModel):\n    pass\n"
        )
        _edit_or_preview(schemas_path, schemas_text, dry_run=dry_run, label=f"add {schema_name}")

    # 3. client.py
    client_path = sys_dir / "client.py"
    client_text = client_path.read_text(encoding="utf-8")
    ep_class_match = re.search(r"from app\.systems\." + re.escape(sys_name) + r"\.endpoints import (\w+)", client_text)
    ep_class = ep_class_match.group(1) if ep_class_match else f"{_to_pascal_case(sys_name)}Endpoints"
    method_prefix = "get" if http_method == "GET" else "post"
    client_method = f"{method_prefix}_{ep_name}"
    if f"def {client_method}(" not in client_text:
        helper_call = "_get" if http_method == "GET" else "_post"
        client_text = client_text.rstrip() + (
            f"\n\n    async def {client_method}(\n"
            f"        self,\n"
            f"        *,\n"
            f"        access_token: str | None = None,\n"
            f'        response_language: str = "en",\n'
            f"    ) -> dict[str, Any]:\n"
            f"        return await self.{helper_call}(\n"
            f"            {ep_class}.{ep_const},\n"
            f"            access_token=access_token,\n"
            f"            response_language=response_language,\n"
            f"        )\n"
        )
        _edit_or_preview(client_path, client_text, dry_run=dry_run, label=f"add {client_method}()")

    # 4. service
    svc_file = "system_overview_service.py" if sys_name == "ai_context" else f"{sys_name}_service.py"
    svc_path = APP_DIR / "services" / svc_file
    svc_text = svc_path.read_text(encoding="utf-8")
    svc_method = f"{method_prefix}_{ep_name}"
    if f"def {svc_method}(" not in svc_text:
        svc_text = _insert_before_marker(
            svc_text,
            f"from app.systems.{sys_name}.schemas import",
            "",
        ) if f"from app.systems.{sys_name}.schemas import" in svc_text else svc_text
        if schema_name not in svc_text:
            svc_text = svc_text.replace(
                f"from app.systems.{sys_name}.schemas import (\n",
                f"from app.systems.{sys_name}.schemas import (\n    {schema_name},\n",
                1,
            )
        svc_text = svc_text.rstrip() + (
            f"\n\n    async def {svc_method}(\n"
            f"        self,\n"
            f"        *,\n"
            f"        access_token: str | None = None,\n"
            f'        response_language: str = "en",\n'
            f"    ) -> dict[str, Any]:\n"
            f"        data = await self._client.{client_method}(\n"
            f"            access_token=access_token,\n"
            f"            response_language=response_language,\n"
            f"        )\n"
            f"        return validate_dict({schema_name}, data)\n"
        )
        _edit_or_preview(svc_path, svc_text, dry_run=dry_run, label=f"add {svc_method}()")

    # 5. routes (insert static routes before dynamic /{id} routes if present)
    routes_file = "ai_routes.py" if sys_name == "ai_context" else f"{sys_name}_routes.py"
    routes_path = APP_DIR / "api" / "v1" / routes_file
    routes_text = routes_path.read_text(encoding="utf-8")
    deps_module = _resolve_container_path().stem
    router_var = "ai_context_router" if sys_name == "ai_context" else "router"
    dep_fn = "get_system_overview_service" if sys_name == "ai_context" else f"get_{sys_name}_service"
    svc_cls = "SystemOverviewService" if sys_name == "ai_context" else f"{_to_pascal_case(sys_name)}Service"
    decorator = f'@{router_var}.{http_method.lower()}("{route_subpath}")'
    if decorator not in routes_text:
        route_block = (
            f"{decorator}\n"
            f"async def {svc_method}(\n"
            f"    service: {svc_cls} = Depends({dep_fn}),\n"
            f"):\n"
            f"    return await service.{svc_method}()\n\n\n"
        )
        dynamic_match = re.search(rf"@{router_var}\.\w+\(\"/\{{", routes_text)
        if dynamic_match and "{" not in route_subpath:
            idx = dynamic_match.start()
            routes_text = routes_text[:idx] + route_block + routes_text[idx:]
        else:
            routes_text = routes_text.rstrip() + "\n\n\n" + route_block.rstrip() + "\n"
        _edit_or_preview(routes_path, routes_text, dry_run=dry_run, label=f"add {http_method} {route_subpath}")

    return 0


def cmd_modify_endpoint(args: argparse.Namespace) -> int:
    sys_name = _to_snake_case(args.system)
    ep_const = _to_snake_case(args.endpoint).upper()
    sys_dir = APP_DIR / "systems" / sys_name
    if not sys_dir.exists():
        print(f"Error: system '{sys_name}' does not exist under app/systems/", file=sys.stderr)
        return 1

    ep_path = sys_dir / "endpoints.py"
    ep_text = ep_path.read_text(encoding="utf-8")

    if args.new_path:
        new_subpath = args.new_path if args.new_path.startswith("/") else f"/{args.new_path}"
        pattern = re.compile(rf'^(\s*{re.escape(ep_const)}\s*=\s*f"\{{BASE\}})([^"]+)(")', re.MULTILINE)
        if not pattern.search(ep_text):
            print(f"Error: endpoint constant '{ep_const}' not found in {ep_path.relative_to(ROOT_DIR)}", file=sys.stderr)
            return 1
        updated = pattern.sub(rf"\g<1>{new_subpath}\g<3>", ep_text, count=1)
        _edit_or_preview(ep_path, updated, dry_run=args.dry_run, label=f"update {ep_const} -> {new_subpath}")

    # Show all files in the owning slice for Workflow A review
    svc_file = "system_overview_service.py" if sys_name == "ai_context" else f"{sys_name}_service.py"
    routes_file = "ai_routes.py" if sys_name == "ai_context" else f"{sys_name}_routes.py"
    slice_files = [
        ep_path,
        sys_dir / "schemas.py",
        sys_dir / "client.py",
        APP_DIR / "services" / svc_file,
        APP_DIR / "api" / "v1" / routes_file,
        APP_DIR / "services" / "tool_registry.py",
    ]
    print(f"\nWorkflow A slice for '{sys_name}.{ep_const}':")
    for f in slice_files:
        if f.exists():
            print(f"  - {f.relative_to(ROOT_DIR)}")
    return 0


_PROTECTED_BUILTIN_SYSTEMS = frozenset({"accounting", "inventory", "orders", "ai_context"})


def _delete_or_preview(path: Path, *, dry_run: bool) -> None:
    if not path.exists():
        return
    if dry_run:
        kind = "directory" if path.is_dir() else "file"
        print(f"[DRY-RUN] Would remove {kind} {path.relative_to(ROOT_DIR)}")
        return
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()
    print(f"[REMOVED] {path.relative_to(ROOT_DIR)}")


def cmd_remove_system(args: argparse.Namespace) -> int:
    sys_name = _to_snake_case(args.name)
    dry_run = args.dry_run

    if sys_name == "base":
        print("Error: cannot remove 'app/systems/base'.", file=sys.stderr)
        return 1

    if sys_name in _PROTECTED_BUILTIN_SYSTEMS and not args.force:
        print(
            f"Error: '{sys_name}' is a built-in system. Pass --force if you really want to remove it.",
            file=sys.stderr,
        )
        return 1

    sys_dir = APP_DIR / "systems" / sys_name
    svc_path = APP_DIR / "services" / f"{sys_name}_service.py"
    routes_path = APP_DIR / "api" / "v1" / f"{sys_name}_routes.py"
    test_path = TESTS_DIR / f"test_system_{sys_name}.py"

    deps_path = _resolve_container_path()
    deps_text = deps_path.read_text(encoding="utf-8")
    router_path = APP_DIR / "api" / "v1" / "router.py"
    router_text = router_path.read_text(encoding="utf-8")

    has_files = any(p.exists() for p in (sys_dir, svc_path, routes_path, test_path))
    has_wiring = (
        f"{sys_name}_service" in deps_text
        or f"{sys_name}_client" in deps_text
        or f"{sys_name}_routes" in router_text
    )
    if not has_files and not has_wiring:
        print(f"Error: no files or container/router wiring found for system '{sys_name}'.", file=sys.stderr)
        return 1

    _delete_or_preview(sys_dir, dry_run=dry_run)
    _delete_or_preview(svc_path, dry_run=dry_run)
    _delete_or_preview(routes_path, dry_run=dry_run)
    _delete_or_preview(test_path, dry_run=dry_run)

    # Unwire from DI container
    orig_deps = deps_text
    for pattern in (
        rf"^from app\.services\.{re.escape(sys_name)}_service import .*\n",
        rf"^from app\.systems\.{re.escape(sys_name)}\.client import .*\n",
        rf"^\s*{re.escape(sys_name)}_client:\s*.*\n",
        rf"^\s*{re.escape(sys_name)}_service:\s*.*\n",
        rf"^\s*{re.escape(sys_name)}_client\s*=\s*.*\n",
        rf"^\s*{re.escape(sys_name)}_service\s*=\s*.*\n",
        rf"^\s*{re.escape(sys_name)}_client={re.escape(sys_name)}_client,\n",
        rf"^\s*{re.escape(sys_name)}_service={re.escape(sys_name)}_service,\n",
    ):
        deps_text = re.sub(pattern, "", deps_text, flags=re.MULTILINE)
    deps_text = re.sub(
        rf"\n*def get_{re.escape(sys_name)}_service\(request: Request\)[^\n]*:\n(?:\s+[^\n]*\n?)*",
        "\n",
        deps_text,
    )
    deps_text = deps_text.rstrip() + "\n"
    if deps_text != orig_deps:
        _edit_or_preview(deps_path, deps_text, dry_run=dry_run, label=f"unwire {sys_name} client & service")

    # Unmount from app/api/v1/router.py
    orig_router = router_text
    for pattern in (
        rf"^from app\.api\.v1\.{re.escape(sys_name)}_routes import router as {re.escape(sys_name)}_router\n",
        rf"^v1_router\.include_router\({re.escape(sys_name)}_router,\s*prefix=\"/{re.escape(sys_name)}\"\)\n",
    ):
        router_text = re.sub(pattern, "", router_text, flags=re.MULTILINE)
    router_text = router_text.rstrip() + "\n"
    if router_text != orig_router:
        _edit_or_preview(router_path, router_text, dry_run=dry_run, label=f"unmount /{sys_name} router")

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="extend",
        description="Scaffold or update systems and endpoints following project clean architecture.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_sys = sub.add_parser("add-system", help="Workflow C: scaffold a new external system.")
    p_sys.add_argument("name", help="System name in snake_case (e.g., hr, fleet, crm).")
    p_sys.add_argument("--pascal-name", default=None, help="Optional PascalCase class prefix (e.g., HR).")
    p_sys.add_argument("--dry-run", action="store_true", help="Preview changes without writing files.")
    p_sys.set_defaults(func=cmd_add_system)

    p_rm = sub.add_parser("remove-system", help="Remove an external system slice and unwire DI/routes.")
    p_rm.add_argument("name", help="System name in snake_case (e.g., hr, fleet, crm).")
    p_rm.add_argument("--force", action="store_true", help="Allow removing a built-in system.")
    p_rm.add_argument("--dry-run", action="store_true", help="Preview changes without deleting files.")
    p_rm.set_defaults(func=cmd_remove_system)

    p_ep = sub.add_parser("add-endpoint", help="Workflow B: add a new endpoint to an existing system.")
    p_ep.add_argument("system", help="Existing system name (e.g., accounting, inventory, orders).")
    p_ep.add_argument("endpoint", help="Endpoint name in snake_case (e.g., cash_flow).")
    p_ep.add_argument("--path", required=True, help="Relative path under system BASE (e.g., /cash-flow).")
    p_ep.add_argument("--method", default="GET", choices=["GET", "POST"], help="HTTP method.")
    p_ep.add_argument("--dry-run", action="store_true", help="Preview changes without writing files.")
    p_ep.set_defaults(func=cmd_add_endpoint)

    p_mod = sub.add_parser("modify-endpoint", help="Workflow A: inspect or update an existing endpoint.")
    p_mod.add_argument("system", help="Existing system name.")
    p_mod.add_argument("endpoint", help="Endpoint constant/name (e.g., income_statement).")
    p_mod.add_argument("--new-path", default=None, help="Optional new relative path under BASE.")
    p_mod.add_argument("--dry-run", action="store_true", help="Preview changes without writing files.")
    p_mod.set_defaults(func=cmd_modify_endpoint)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
