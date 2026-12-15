"""Fetch allowlisted pages, extract main text, save with metadata.
Also loads hand-copied pages from manual/ for sites that block scrapers.

Usage: python scripts/scrape.py
Output: data/raw/<source-id>.json
"""
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib import robotparser
from urllib.parse import urlparse

import httpx
import trafilatura
import yaml

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "raw"
MANUAL_DIR = ROOT / "manual"
USER_AGENT = "ChicagoHeatSafetyBot/0.1 (student project; contact: your-email@example.com)"
DELAY_SECONDS = 2  # be polite between requests


def robots_status(url: str) -> str:
    """Return 'ok', 'disallowed', or 'unreachable' for this URL's robots.txt."""
    parts = urlparse(url)
    rp = robotparser.RobotFileParser()
    rp.set_url(f"{parts.scheme}://{parts.netloc}/robots.txt")
    try:
        rp.read()
    except Exception:
        return "unreachable"  # if we can't confirm, skip
    return "ok" if rp.can_fetch(USER_AGENT, url) else "disallowed"


def scrape_one(source: dict) -> dict | None:
    url = source["url"]
    status = robots_status(url)
    if status != "ok":
        print(f"[skip] robots.txt {status}: {url}")
        return None

    resp = httpx.get(
        url,
        headers={"User-Agent": USER_AGENT},
        follow_redirects=True,
        timeout=20,
    )
    resp.raise_for_status()

    # Markdown output keeps headings (## ...) and lists, which the chunker uses.
    text = trafilatura.extract(
        resp.text,
        output_format="markdown",
        include_comments=False,
        include_tables=True,
        favor_precision=True,
    )
    meta = trafilatura.extract_metadata(resp.text)
    if not text:
        print(f"[warn] no main text extracted: {url}")
        return None

    return {
        "id": source["id"],
        "org": source["org"],
        "scope": source["scope"],
        "url": str(resp.url),
        "title": meta.title if meta else None,
        "page_date": meta.date if meta else None,  # page's own date, if present
        "scraped_at": datetime.now(timezone.utc).isoformat(),
        "manual": False,
        "text": text,
    }


def parse_manual_file(path: Path) -> dict:
    """Read a manual/*.md file: YAML front matter between '---' lines, then the text.

    Required front matter: id, org, scope, url, retrieved (date you copied it).
    Optional: title, page_date.
    """
    raw = path.read_text(encoding="utf-8")
    if not raw.startswith("---"):
        raise ValueError("missing front matter (file must start with ---)")
    _, front, body = raw.split("---", 2)
    meta = yaml.safe_load(front) or {}
    missing = [k for k in ("id", "org", "scope", "url", "retrieved") if not meta.get(k)]
    if missing:
        raise ValueError(f"front matter missing: {', '.join(missing)}")
    text = body.strip()
    if not text:
        raise ValueError("no text after front matter")
    return {
        "id": str(meta["id"]),
        "org": meta["org"],
        "scope": meta["scope"],
        "url": meta["url"],
        "title": meta.get("title"),
        "page_date": str(meta["page_date"]) if meta.get("page_date") else None,
        "scraped_at": str(meta["retrieved"]),  # date a person copied it
        "manual": True,
        "text": text,
    }


def load_manual_sources(manual_dir: Path = MANUAL_DIR) -> list[dict]:
    docs = []
    for path in sorted(manual_dir.glob("*.md")):
        if path.name.startswith("_"):
            continue  # skip templates like _TEMPLATE.md
        try:
            docs.append(parse_manual_file(path))
            print(f"[ok] manual: {path.name}")
        except Exception as exc:
            print(f"[error] manual {path.name}: {exc}")
    return docs


def save(doc: dict) -> None:
    (OUT_DIR / f"{doc['id']}.json").write_text(
        json.dumps(doc, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sources = yaml.safe_load((ROOT / "sources.yaml").read_text())["sources"]

    for source in sources:
        try:
            doc = scrape_one(source)
        except Exception as exc:  # keep going if one source fails
            print(f"[error] {source['id']}: {exc}")
            continue
        if doc:
            save(doc)
            print(f"[ok] {source['id']} ({len(doc['text'])} chars)")
        time.sleep(DELAY_SECONDS)

    for doc in load_manual_sources():
        save(doc)


if __name__ == "__main__":
    main()
