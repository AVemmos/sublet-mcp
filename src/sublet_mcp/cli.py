"""Small command-line companion: `sublet browse`, `sublet new`, `sublet me`."""

from __future__ import annotations

import argparse
import json
import sys

from .client import SubletClient, SubletError, diff_new_listings


def _print_listing(i: dict) -> None:
    price = i.get("price")
    price_s = "free" if price == 0 else f"{price} cr"
    print(f"- {i.get('name')}  [{i.get('type')}]  {price_s}  by {i.get('creator_label')}  ★{i.get('points', 0)}")
    print(f"  id: {i.get('id')}")
    desc = (i.get("description") or "").replace("\n", " ")
    if desc:
        print(f"  {desc[:160]}{'…' if len(desc) > 160 else ''}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="sublet",
        description="SUBLET hackathon marketplace from the terminal",
        epilog="sublet-mcp by AVemmos · https://github.com/AVemmos/sublet-mcp",
    )
    p.add_argument("--version", action="version", version="sublet-mcp 0.1.0 by AVemmos")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("browse", help="list listings")
    b.add_argument("search", nargs="?", default="")
    b.add_argument("--type", default="", choices=["", "agent", "skill", "mini_project"])
    b.add_argument("--json", action="store_true")
    n = sub.add_parser("new", help="show listings new or repriced since last check")
    n.add_argument("--peek", action="store_true", help="don't update the saved snapshot")
    sub.add_parser("me", help="your wallet, listings and requests (needs login)")
    args = p.parse_args(argv)

    c = SubletClient()
    try:
        if args.cmd == "browse":
            data = c.catalog(args.type, args.search)
            if args.json:
                print(json.dumps(data, indent=2))
            else:
                ls = data.get("listings", [])
                print(f"{len(ls)} listing(s)")
                for i in ls:
                    _print_listing(i)
        elif args.cmd == "new":
            r = diff_new_listings(c.catalog().get("listings", []), mark_seen=not args.peek)
            print(f"{len(r['new'])} new, {len(r['repriced'])} repriced (of {r['total_listings']})")
            for i in r["new"]:
                _print_listing(i)
            for i in r["repriced"]:
                print(f"~ {i['name']}: {i['previous_price']} → {i['price']} cr")
        elif args.cmd == "me":
            print(json.dumps(c.me(), indent=2))
    except SubletError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
