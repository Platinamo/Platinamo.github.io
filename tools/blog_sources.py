"""Strict serialized editorial source reader. No browser-side JSON injection."""
import json
import pathlib
import re

LEGACY = "posts/manifest.json"
MAX_POSTS = 100
VOLUME = re.compile(r"posts/([a-z0-9]+(?:-[a-z0-9]+)*)-([1-9][0-9]*)\.json\Z")
CATEGORIES = {
    "game-news": "Game news", "game-guides": "Game guides",
    "gameplay-mechanics": "Gameplay & mechanics", "banners-events": "Banners & events",
    "character-profiles": "Character profiles", "lore-stories": "Lore & stories",
    "world-regions": "World & regions", "product-updates": "Product updates",
    "community": "Community", "offers": "Offers", "celebrations": "Celebrations",
}
FIELDS = {"_comment", "category", "volume", "posts"}

def source_path(path):
    return path == LEGACY or bool(VOLUME.fullmatch(path))

def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result

def read_json(data):
    return json.loads(data, object_pairs_hook=no_duplicate_keys)

def read_sources(paths, read):
    """Read each numbered volume serially, return rows and volume IDs for append protection."""
    paths = list(paths)
    if not paths or len(set(paths)) != len(paths):
        raise ValueError("missing or duplicate editorial source paths")
    if paths == [LEGACY]:
        rows = read_json(read(LEGACY))
        if not isinstance(rows, list) or not rows or any(not isinstance(row, dict) for row in rows):
            raise ValueError("legacy manifest must contain a non-empty list of articles")
        return rows, {}
    groups = {}
    for path in paths:
        match = VOLUME.fullmatch(path)
        if not match or match[1] not in CATEGORIES or len(match[2]) > 8:
            raise ValueError(f"unknown or mixed editorial source path: {path}")
        groups.setdefault(match[1], []).append((int(match[2]), path))
    rows, locations = [], {}
    for key in sorted(groups):
        for expected, (part, path) in enumerate(sorted(groups[key]), 1):
            if part != expected:
                raise ValueError(f"{key}: volumes must be contiguous starting at 1")
            payload = read_json(read(path))
            if (not isinstance(payload, dict) or set(payload) != FIELDS
                    or payload["category"] != CATEGORIES[key]
                    or type(payload["volume"]) is not int or payload["volume"] != part
                    or not isinstance(payload["_comment"], str)
                    or not payload["_comment"].strip() or len(payload["_comment"]) > 500):
                raise ValueError(f"{path}: invalid volume metadata")
            entries = payload["posts"]
            if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_POSTS:
                raise ValueError(f"{path}: must contain 1–100 articles")
            if part < len(groups[key]) and len(entries) != MAX_POSTS:
                raise ValueError(f"{path}: fill each volume before creating the next")
            ids = []
            for row in entries:
                if not isinstance(row, dict) or row.get("category") != payload["category"]:
                    raise ValueError(f"{path}: article category must match its volume")
                if not isinstance(row.get("content_id"), str):
                    raise ValueError(f"{path}: invalid article content_id")
                ids.append(row["content_id"])
                rows.append(row)
            locations[path] = ids
    return rows, locations

def load_archive(root):
    root = pathlib.Path(root)
    paths = [p.relative_to(root).as_posix() for p in (root/"posts").rglob("*.json")]
    def read(path):
        source = root/path
        if source.is_symlink() or not source.is_file() or source.stat().st_size > 8_000_000:
            raise ValueError(f"invalid editorial source file: {path}")
        return source.read_bytes()
    return read_sources(paths, read)

def load_posts(root):
    return load_archive(root)[0]

def archive_manifest(locations):
    """Derived from validated sources; never edit or trust as an editorial input."""
    return json.dumps({
        "max_posts_per_volume": MAX_POSTS,
        "total_posts": sum(len(ids) for ids in locations.values()),
        "volumes": [{"file": name, "category": CATEGORIES[VOLUME.fullmatch(name)[1]],
                     "volume": int(VOLUME.fullmatch(name)[2]), "count": len(ids)}
                    for name, ids in locations.items()],
    }, ensure_ascii=False, indent=2) + "\n"

def append_plan(root, entry):
    """Select the next category volume, with rollover at exactly 100 articles."""
    root = pathlib.Path(root)
    rows, locations = load_archive(root)
    if not locations:
        raise ValueError("migrate the legacy manifest before using the append helper")
    if any(row.get("content_id") == entry.get("content_id") for row in rows):
        raise ValueError("article content_id already exists; never silently replace an entry")
    key = next((k for k, category in CATEGORIES.items() if category == entry.get("category")), None)
    if key is None:
        raise ValueError("unknown category")
    names = [name for name in locations if VOLUME.fullmatch(name)[1] == key]
    if names and len(locations[names[-1]]) < MAX_POSTS:
        name = names[-1]
        payload = read_json((root/name).read_bytes())
    else:
        part = len(names) + 1
        name = f"posts/{key}-{part}.json"
        payload = {"_comment": "Append approved articles only; maximum 100 per volume.",
                   "category": CATEGORIES[key], "volume": part, "posts": []}
    payload["posts"].append(entry)
    return name, payload
