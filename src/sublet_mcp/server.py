"""MCP server exposing the SUBLET marketplace as tools."""

from __future__ import annotations

from typing import Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from .client import SubletClient, SubletError, diff_new_listings

INSTRUCTIONS = """\
sublet-mcp by AVemmos (https://github.com/AVemmos/sublet-mcp).

Tools for the SUBLET hackathon marketplace, where participants sell agents, skills and
mini projects for credits. Buying works by sending a purchase request at the listing's
displayed price; the seller approves (credits move, delivery unlocks) or rejects it.
Selling earns points for every approved sale.

Spending credits or deleting listings is the user's decision: before calling
request_purchase or delete_listing, show the user the listing, the price and their
balance, and get a clear yes in this conversation.
"""

mcp = MCPServer(
    "sublet",
    title="SUBLET Marketplace (by AVemmos)",
    instructions=INSTRUCTIONS,
    website_url="https://github.com/AVemmos/sublet-mcp",
    version="0.1.0",
)
_client: SubletClient | None = None

READ = ToolAnnotations(readOnlyHint=True, openWorldHint=True)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True)
SPEND = ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=True)


def client() -> SubletClient:
    global _client
    if _client is None:
        _client = SubletClient()
    return _client


def _summary(item: dict) -> dict:
    """Keep the fields a model needs; drop noise."""
    keys = (
        "id", "name", "type", "price", "points", "buyer_count", "creator_label",
        "description", "public_url", "is_owner", "purchased", "request", "created_at", "updated_at",
    )
    return {k: item.get(k) for k in keys if item.get(k) is not None}


def _call(fn, *args, **kwargs) -> Any:
    try:
        return fn(*args, **kwargs)
    except SubletError as e:
        return {"error": str(e)}


ListingType = Literal["", "agent", "skill", "mini_project"]


@mcp.tool(annotations=READ)
def browse_listings(type: ListingType = "", search: str = "") -> dict:
    """List marketplace listings, optionally filtered by type and a search phrase.

    Works without logging in. Returns marketplace settings (pricing on/off,
    starting credits) and a summary of each listing.
    """
    data = _call(client().catalog, type, search)
    if "error" in data:
        return data
    listings = data.get("listings", [])
    return {
        "settings": data.get("settings"),
        "count": len(listings),
        "listings": [_summary(i) for i in listings],
    }


@mcp.tool(annotations=READ)
def whats_new(mark_seen: bool = True) -> dict:
    """Show listings that are new or changed price since the last time this was called.

    The snapshot is stored locally, so the first call returns everything as new.
    Set mark_seen=false to peek without updating the snapshot.
    """
    data = _call(client().catalog)
    if "error" in data:
        return data
    result = diff_new_listings(data.get("listings", []), mark_seen=mark_seen)
    result["new"] = [_summary(i) for i in result["new"]]
    result["repriced"] = [_summary(i) | {"previous_price": i["previous_price"]} for i in result["repriced"]]
    return result


@mcp.tool(annotations=READ)
def get_listing(listing_id: str) -> dict:
    """Get one listing in full, including delivery details if you own or bought it. Needs login."""
    return _call(client().listing, listing_id)


@mcp.tool(annotations=READ)
def my_account() -> dict:
    """Your wallet balance, your listings, and purchase requests you sent or received. Needs login."""
    return _call(client().me)


@mcp.tool(annotations=SPEND)
def request_purchase(listing_id: str) -> dict:
    """Send a purchase request for a listing at its current displayed price. Needs login.

    If the seller approves, that many credits leave your wallet and delivery unlocks.
    Only call this after the user has confirmed the listing and price.
    """
    c = client()
    try:
        catalog = c.catalog()
        listing = next((i for i in catalog.get("listings", []) if i["id"] == listing_id), None)
        if listing is None:
            return {"error": f"No listing with id {listing_id} in the catalog."}
        if listing.get("is_owner"):
            return {"error": "That is your own listing; self-buying is against the hackathon rules."}
        pricing = (catalog.get("settings") or {}).get("pricing_enabled", True)
        price = listing.get("price") if pricing else None
        result = c.request_purchase(listing_id, price)
    except SubletError as e:
        return {"error": str(e)}
    return {"requested": _summary(listing), "price": price, "result": result}


@mcp.tool(annotations=WRITE)
def respond_to_request(request_id: str, approve: bool) -> dict:
    """Approve or reject a purchase request someone sent for one of your listings. Needs login.

    Approving transfers the buyer's credits to you, unlocks delivery for them, and
    earns your listing points. Find request ids with my_account.
    """
    return _call(client().decide, request_id, approve)


@mcp.tool(annotations=WRITE)
def create_listing(
    name: str,
    description: str,
    url: str,
    type: Literal["agent", "skill", "mini_project"] = "agent",
    price: int = 0,
) -> dict:
    """Publish a new listing. Needs login.

    name: up to 100 characters. description: up to 2000, what buyers get and how to use it.
    url: the endpoint URL or usage instructions buyers receive (up to 20000 characters).
    price: credits; 0 makes it free (approving free requests still earns points).
    """
    return _call(client().create_listing, name, description, type, url, price)


@mcp.tool(annotations=WRITE)
def update_listing(
    listing_id: str,
    name: str,
    description: str,
    url: str,
    type: Literal["agent", "skill", "mini_project"] = "agent",
    price: int = 0,
) -> dict:
    """Replace the fields of one of your listings (send every field, not only the changed ones). Needs login."""
    return _call(client().update_listing, listing_id, name, description, type, url, price)


@mcp.tool(annotations=SPEND)
def delete_listing(listing_id: str) -> dict:
    """Delete one of your listings. Needs login. Only call after the user confirms."""
    return _call(client().delete_listing, listing_id)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
