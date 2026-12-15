"""Chunk every scraped page in data/raw/ into data/chunks/chunks.jsonl.

Run from the project root: python -m scripts.chunk
"""
import json
from pathlib import Path

from src.chunking import chunk_document

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
OUT_FILE = ROOT / "data" / "chunks" / "chunks.jsonl"


def main() -> None:
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with OUT_FILE.open("w", encoding="utf-8") as out:
        for path in sorted(RAW_DIR.glob("*.json")):
            doc = json.loads(path.read_text(encoding="utf-8"))
            chunks = chunk_document(doc)
            for chunk in chunks:
                out.write(json.dumps(chunk, ensure_ascii=False) + "\n")
            sizes = [c["word_count"] for c in chunks]
            print(f"{doc['id']}: {len(chunks)} chunks (words {min(sizes)}-{max(sizes)})" if sizes
                  else f"{doc['id']}: 0 chunks (empty text?)")
            total += len(chunks)
    print(f"\n{total} chunks written to {OUT_FILE}")


if __name__ == "__main__":
    main()
