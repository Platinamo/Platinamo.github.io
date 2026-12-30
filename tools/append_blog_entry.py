#!/usr/bin/env python3
"""Plan or append a verified post; never commits, pushes or removes files."""
import argparse
import json
import pathlib
from datetime import datetime, timezone
import blog_sources as s
import generate_feed as g

def main():
    p = argparse.ArgumentParser()
    p.add_argument("entry", type=pathlib.Path, help="Completed blog-entry JSON")
    p.add_argument("--write", action="store_true", help="Write only the selected category volume; default dry-run")
    args = p.parse_args()
    entry = s.read_json(args.entry.read_bytes())
    if not isinstance(entry, dict) or set(entry) != g.POST_FIELDS:
        raise ValueError("use the exact article template")
    now = datetime.now(timezone.utc)
    if entry.get("status") != "published" or g.parse_dt(entry["publish_at"]) > now:
        raise ValueError("only append confirmed published posts; hold private material outside repository")
    g.validate(s.load_posts(g.ROOT) + [entry], now)
    name, payload = s.append_plan(g.ROOT, entry)
    print(f"{'WRITE' if args.write else 'DRY RUN'}: {name} ({len(payload['posts'])}/100)")
    if args.write:
        (g.ROOT/name).write_text(json.dumps(payload, ensure_ascii=False, indent=2)+"\n")
        print("Source saved. Generate static output, inspect preview, then open a reviewed PR; no push performed.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
