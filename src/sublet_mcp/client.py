"""Thin client for the SUBLET hackathon marketplace API.

The API is the one the SUBLET web app itself uses. It is not officially
documented, so endpoints may change; everything goes through this module so
there is one place to fix.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://hackathons.crewbasecollective.com"
LISTING_TYPES = ("agent", "skill", "mini_project")
STATE_DIR = Path(os.environ.get("SUBLET_STATE_DIR", Path.home() / ".config" / "sublet-mcp"))


class SubletError(RuntimeError):
    """An error returned by the marketplace (message is the server's own)."""


class SubletClient:
    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        email: str | None = None,
        password: str | None = None,
        timeout: float = 20.0,
    ) -> None:
        self.base_url = (base_url or os.environ.get("SUBLET_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
        self._token = token or os.environ.get("SUBLET_TOKEN") or None
        self._email = email or os.environ.get("SUBLET_EMAIL") or None
        self._password = password or os.environ.get("SUBLET_PASSWORD") or None
        self._http = httpx.Client(
            base_url=self.base_url,
            timeout=timeout,
            headers={"Accept": "application/json", "User-Agent": "sublet-mcp/0.1 (+https://github.com/AVemmos/sublet-mcp)"},
        )

    # ---- low level -------------------------------------------------------

    def _request(self, method: str, path: str, body: Any = None, auth: bool = True, _retry: bool = True) -> Any:
        headers = {}
        if auth:
            headers["Authorization"] = f"Bearer {self._ensure_token()}"
        resp = self._http.request(method, path, json=body, headers=headers)
        if resp.status_code == 401 and auth and _retry and self._email and self._password:
            self._token = None  # expired token: log in again once
            return self._request(method, path, body, auth, _retry=False)
        try:
            data = resp.json()
        except ValueError:
            data = None
        if not resp.is_success:
            msg = (data or {}).get("error") if isinstance(data, dict) else None
            raise SubletError(msg or f"Request failed ({resp.status_code})")
        if data is None:
            raise SubletError(f"Unexpected non-JSON response from {path}; the API may have changed.")
        return data

    def _ensure_token(self) -> str:
        if self._token:
            return self._token
        if not (self._email and self._password):
            raise SubletError(
                "Not logged in. Set SUBLET_EMAIL and SUBLET_PASSWORD (or SUBLET_TOKEN) in the MCP server's environment."
            )
        data = self._request(
            "POST", "/api/auth/login", {"email": self._email, "password": self._password}, auth=False
        )
        self._token = data["token"]
        return self._token

    # ---- public catalog (no login) -----------------------------------------

    def catalog(self, type: str = "", search: str = "") -> dict:
        if type and type not in LISTING_TYPES:
            raise SubletError(f"type must be one of {', '.join(LISTING_TYPES)} (or empty for all)")
        # Works without login; when logged in the server also marks which
        # listings you own, bought, or have a pending request on.
        logged_in = bool(self._token or (self._email and self._password))
        path = "/api/marketplace/catalog?" + str(httpx.QueryParams({"type": type, "search": search}))
        return self._request("GET", path, auth=logged_in)

    # ---- account -----------------------------------------------------------

    def me(self) -> dict:
        return self._request("GET", "/api/marketplace/me")

    def listing(self, listing_id: str) -> dict:
        return self._request("GET", f"/api/marketplace/listings/{listing_id}")

    # ---- selling -----------------------------------------------------------

    def create_listing(self, name: str, description: str, type: str, url: str, price: int) -> dict:
        return self._request("POST", "/api/marketplace/listings", _listing_body(name, description, type, url, price))

    def update_listing(self, listing_id: str, name: str, description: str, type: str, url: str, price: int) -> dict:
        return self._request(
            "PUT", f"/api/marketplace/listings/{listing_id}", _listing_body(name, description, type, url, price)
        )

    def delete_listing(self, listing_id: str) -> dict:
        return self._request("DELETE", f"/api/marketplace/listings/{listing_id}")

    def decide(self, request_id: str, approve: bool) -> dict:
        return self._request(
            "POST",
            f"/api/marketplace/requests/{request_id}/decision",
            {"decision": "approved" if approve else "rejected"},
        )

    # ---- buying ------------------------------------------------------------

    def request_purchase(self, listing_id: str, price: int | None) -> dict:
        return self._request("POST", f"/api/marketplace/listings/{listing_id}/requests", {"price": price})


def _listing_body(name: str, description: str, type: str, url: str, price: int) -> dict:
    if type not in LISTING_TYPES:
        raise SubletError(f"type must be one of {', '.join(LISTING_TYPES)}")
    if not name.strip() or len(name) > 100:
        raise SubletError("name is required and must be at most 100 characters")
    if not description.strip() or len(description) > 2000:
        raise SubletError("description is required and must be at most 2000 characters")
    if not url.strip() or len(url) > 20000:
        raise SubletError("url (endpoint URL or usage instructions) is required, at most 20000 characters")
    if int(price) < 0:
        raise SubletError("price must be 0 or more credits")
    return {
        "name": name.strip(),
        "description": description.strip(),
        "type": type,
        "url": url.strip(),
        "price": int(price),
    }


# ---- "what's new" tracking --------------------------------------------------


def diff_new_listings(listings: list[dict], mark_seen: bool = True) -> dict:
    """Compare listings with the last snapshot saved on disk.

    Returns new listings and listings whose price changed since the last call.
    """
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    path = STATE_DIR / "seen_listings.json"
    try:
        seen: dict[str, Any] = json.loads(path.read_text())
    except (FileNotFoundError, ValueError):
        seen = {}
    first_run = not seen
    new, repriced = [], []
    for item in listings:
        prev = seen.get(item["id"])
        if prev is None:
            new.append(item)
        elif prev.get("price") != item.get("price"):
            repriced.append({**item, "previous_price": prev.get("price")})
    if mark_seen:
        snapshot = {i["id"]: {"price": i.get("price"), "name": i.get("name")} for i in listings}
        path.write_text(json.dumps(snapshot, indent=2))
    return {"first_run": first_run, "new": new, "repriced": repriced, "total_listings": len(listings)}
