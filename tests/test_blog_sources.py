"""Serialization boundary and category regression; no real posts are created."""
import copy
import json
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/"tools"))
from blog_sources import read_sources, archive_manifest, append_plan

def volume(n, count=1, category="Game guides"):
    return {"_comment": "QA only", "category": category, "volume": n,
            "posts": [{"content_id": f"qa-{n}-{i}", "category": category} for i in range(count)]}

def parse(payload):
    return read_sources(payload, lambda p: json.dumps(payload[p]).encode())

def reject(payload):
    try:
        parse(payload)
    except ValueError:
        return
    raise AssertionError("invalid volume accepted")

p1, p2 = "posts/game-guides-1.json", "posts/game-guides-2.json"
rows, locations = parse({p2: volume(2), p1: volume(1, 100)})
assert len(rows) == 101 and rows[0]["content_id"] == "qa-1-0" and rows[-1]["content_id"] == "qa-2-0"
assert list(locations) == [p1, p2]
assert json.loads(archive_manifest(locations))["total_posts"] == 101
assert [x["count"] for x in json.loads(archive_manifest(locations))["volumes"]] == [100, 1]
reject({p1: volume(1, 101)})
reject({p1: volume(1, 99), p2: volume(2)})
reject({p2: volume(2)})
reject({p1: volume(1, category="Offers")})
bad = volume(1); bad["posts"][0]["category"] = "Offers"; reject({p1: bad})
reject({p1: volume(1), "posts/manifest.json": []})
reject({"posts/unknown-1.json": volume(1)})
reject({p1: volume(1, 0)})
try:
    read_sources([p1], lambda _: b'{"category":"Game guides","category":"Offers"}')
except ValueError:
    pass
else:
    raise AssertionError("duplicate key accepted")
print("PASS: numeric serial order, 100-post boundary, category, gaps, mixed legacy, duplicate keys")

import tempfile
with tempfile.TemporaryDirectory() as temp:
    root = pathlib.Path(temp)
    (root/"posts").mkdir()
    (root/p1).write_text(json.dumps(volume(1, 100)))
    name, payload = append_plan(root, {"content_id": "qa-new", "category": "Game guides"})
    assert name == p2 and payload["volume"] == 2 and len(payload["posts"]) == 1
    (root/p2).write_text(json.dumps(payload))
    name, payload = append_plan(root, {"content_id": "qa-other", "category": "Game guides"})
    assert name == p2 and len(payload["posts"]) == 2
    name, payload = append_plan(root, {"content_id": "qa-offer", "category": "Offers"})
    assert name == "posts/offers-1.json"
print("PASS: deterministic archive manifest and automatic rollover")
