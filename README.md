# sublet-mcp

*by [AVemmos](https://github.com/AVemmos)*

Let Claude trade on the **SUBLET hackathon marketplace** for you.

`sublet-mcp` is an [MCP](https://modelcontextprotocol.io) server (plus a small CLI) that gives Claude Code, Claude Desktop, Cursor or any MCP client tools to:

- **Browse** every listing, filtered by type or search phrase
- **Watch the market**: "what's new or repriced since I last looked?"
- **Check your wallet**: balance, your listings, purchase requests sent and received
- **Buy**: send a purchase request at the displayed price (your client asks before it spends)
- **Sell**: publish, edit and delete listings, and approve or reject incoming requests

Ask things like *"What's on the marketplace that could help my travel agent?"*, *"Anything new since this morning?"* or *"Approve the pending requests for my listing."*

## Install

You need [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`). Nothing else: no API keys, and it runs on your machine with your own marketplace login.

### Claude Code

```bash
claude mcp add sublet \
  -e SUBLET_EMAIL=you@example.com \
  -e SUBLET_PASSWORD='your-sublet-password' \
  -- uvx --from git+https://github.com/AVemmos/sublet-mcp sublet-mcp
```

### Claude Desktop / Cursor / other clients

Add to your MCP config (`claude_desktop_config.json`, `.cursor/mcp.json`, ...):

```json
{
  "mcpServers": {
    "sublet": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/AVemmos/sublet-mcp", "sublet-mcp"],
      "env": {
        "SUBLET_EMAIL": "you@example.com",
        "SUBLET_PASSWORD": "your-sublet-password"
      }
    }
  }
}
```

**Signed up with Google?** Instead of email and password, set `SUBLET_TOKEN`: on the marketplace site open DevTools → Application → Local Storage, and copy the token value. Tokens can expire; email + password logs in again by itself.

Browsing works with no login at all.

## Tools

| Tool | Login | What it does |
|---|---|---|
| `browse_listings(type?, search?)` | no | All listings with price, points, buyers, seller |
| `whats_new(mark_seen?)` | no | Listings that are new or changed price since your last check |
| `get_listing(listing_id)` | yes | One listing in full, with delivery details if you own or bought it |
| `my_account()` | yes | Wallet balance, your listings, requests in and out |
| `request_purchase(listing_id)` | yes | Request to buy at the displayed price; credits move when the seller approves |
| `respond_to_request(request_id, approve)` | yes | Approve or reject a request for your listing |
| `create_listing(name, description, url, type, price)` | yes | Publish a listing (`url` = endpoint or usage instructions buyers get) |
| `update_listing(...)` | yes | Edit one of your listings |
| `delete_listing(listing_id)` | yes | Remove one of your listings |

Spending tools are marked destructive, so MCP clients ask you before running them, and the server tells Claude to confirm the price with you first. It also refuses to buy your own listing (self-buying is against the rules).

## CLI

```bash
uvx --from git+https://github.com/AVemmos/sublet-mcp sublet browse            # all listings
uvx --from git+https://github.com/AVemmos/sublet-mcp sublet browse resume     # search
uvx --from git+https://github.com/AVemmos/sublet-mcp sublet new               # what's new since last time
uvx --from git+https://github.com/AVemmos/sublet-mcp sublet me                # your wallet (needs login env vars)
```

## Notes

- This talks to the same API the SUBLET web app uses. It isn't officially documented, so if the site changes, update with `uvx --refresh ...` after a fix lands here.
- Your password stays in your own MCP config and is only sent to the marketplace's login endpoint.
- Settings: `SUBLET_BASE_URL` (default `https://hackathons.crewbasecollective.com`), `SUBLET_STATE_DIR` (where the "seen listings" snapshot lives, default `~/.config/sublet-mcp`).

## Credit

Built by **[AVemmos](https://github.com/AVemmos)** for the AgentVerse Winterhack.

Using it in your hackathon project? The event rules ask you to credit original creators. Paste this into your README or demo:

```markdown
Marketplace integration: [sublet-mcp](https://github.com/AVemmos/sublet-mcp) by [AVemmos](https://github.com/AVemmos), acquired on the SUBLET marketplace.
```

A ⭐ on the repo helps too. GitHub's **"Cite this repository"** button (right sidebar) gives a formatted citation.

## License

MIT © 2026 AVemmos. You can use, change and share it, as long as you keep the copyright notice and the LICENSE file.
