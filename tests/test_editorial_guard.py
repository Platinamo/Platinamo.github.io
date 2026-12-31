"""Local git fixture; synthetic entries never appear in the real repository or feed."""
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"tools"))
import editorial_guard as guard
from generate_feed import complete_post_fields

FIXED = datetime(2026, 12, 30, tzinfo=timezone.utc)
ENV = dict(os.environ, GIT_AUTHOR_NAME="QA", GIT_AUTHOR_EMAIL="qa@example.invalid", GIT_COMMITTER_NAME="QA", GIT_COMMITTER_EMAIL="qa@example.invalid")


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], env=ENV, stderr=subprocess.DEVNULL).decode().strip()


def commit(root, message):
    git(root, "add", "-A")
    git(root, "commit", "-m", message)
    return git(root, "rev-parse", "HEAD")


def write_rows(root, rows):
    (root/guard.MANIFEST).write_text(json.dumps(rows, ensure_ascii=False, indent=2)+"\n")


with tempfile.TemporaryDirectory(prefix="platinamo-editorial-test-") as tmp:
    root = Path(tmp)/"repo"
    shutil.copytree(ROOT, root, ignore=shutil.ignore_patterns(".git", "__pycache__", "blog-review-screenshots"))
    # Keep the legacy regression fixture isolated even after production migration.
    original = guard.bs.load_posts(root)
    for path in (root/"posts").rglob("*.json"):
        path.unlink()
    write_rows(root, original)
    git(root, "init")
    base = commit(root, "trusted site fixture")
    guard.ROOT = root
    original = json.loads((root/guard.MANIFEST).read_text())
    # A valid new article in a temporary repo, with intentionally synthetic QA source.
    original_article = next(x for x in original if x["content_id"] == "genshin-adventure-awaits")
    fixture = copy.deepcopy(original_article)
    asset = "assets/games/Honkai_Star_Rail.jpg"
    fixture.update(content_id="qa-only-new-article", url="https://platinamo.com/posts/qa-only-new-article.html",
                   title="QA fixture only — never publish", image_path=asset,
                   image_sha256=hashlib.sha256((root/asset).read_bytes()).hexdigest(),
                   image_alt="Synthetic QA artwork reference", publish_at="2026-12-29T10:00:00Z",
                   category="Character profiles", related_product_ids=["honkai-star-rail"],
                   references=[{"label":"Original Platinamo QA source","url":"https://example.org/qa-article"},
                               {"label":"Official QA fixture","url":"https://example.org/qa-reference"}])
    fixture["video"]={"youtube_id":"QAfixture01","title":"Synthetic QA video only","caption":"Local test fixture; no external video."}
    fixture["references"].append({"label":"Synthetic QA YouTube source","url":"https://www.youtube.com/watch?v=QAfixture01"})
    assert complete_post_fields(fixture)
    write_rows(root, original+[fixture])
    source_head = commit(root, "source only")
    git(root, "checkout", "--detach", base)
    out = Path(tmp)/"generated"
    errors = guard.verify(base, source_head, "editorial/qa", out, FIXED)
    assert errors and all("stale/missing generated output" in e for e in errors), errors
    assert (out/"posts/qa-only-new-article.html").exists()
    assert 'data-youtube-id="QAfixture01"' in (out/"posts/qa-only-new-article.html").read_text()
    assert (out/"updates/honkai-star-rail.html").exists()
    git(root, "checkout", "--detach", source_head)
    for path in out.rglob("*"):
        if path.is_file():
            dest=root/path.relative_to(out)
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(path,dest)
    ready=commit(root,"trusted generated outputs")
    git(root,"checkout","--detach",base)
    assert guard.verify(base, ready, "editorial/qa", Path(tmp)/"verified", FIXED)==[]
    # Run original regression tests on a multi-article generated tree.
    git(root, "checkout", "--detach", ready)
    subprocess.run([sys.executable, "tests/test_storefront.py"],cwd=root,check=True)
    # Mutate only the synthetic QA branch: invalid category, duplicates, held HTML,
    # forbidden CSS and hand-authored extra HTML. No real production files changed.
    duplicate=copy.deepcopy(fixture)
    duplicate.update(content_id="qa-duplicate",url="https://platinamo.com/posts/qa-duplicate.html",category="Character spotlight")
    held=json.loads((root/"tools/blog-entry.template.json").read_text())
    held.update(content_id="qa-held",url="https://platinamo.com/posts/qa-held.html")
    write_rows(root,original+[fixture,duplicate,held])
    (root/"posts/qa-held.html").write_text("generated page must not exist")
    (root/"assets/blog-v2.css").write_text("/* unauthorized QA change */")
    invalid=commit(root,"invalid editorial fixture")
    git(root,"checkout","--detach",base)
    errors=guard.verify(base,invalid,"editorial/qa",Path(tmp)/"invalid",FIXED)
    for phrase in ("forbidden editorial change","duplicate artwork hash","duplicate source URL","invalid category","held article has public HTML"):
        assert any(phrase in e for e in errors), (phrase,errors)
    assert not (Path(tmp)/"invalid").exists()
print("PASS: source-only preview, deterministic outputs, multi-article tests, locked paths and invalid editorial content")
