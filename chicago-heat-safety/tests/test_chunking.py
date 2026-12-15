"""Offline tests for chunking. Run: python -m unittest"""
import unittest

from src.chunking import MAX_WORDS, chunk_document, embedding_text, pack_paragraphs, split_sections

SAMPLE = """# Hot Weather

Hot weather can cause heat-related illness.

## What is heatstroke?

Heatstroke occurs when the body cannot control its temperature. Seek medical attention immediately.

## Heat exhaustion symptoms

Symptoms may include:

- Dizziness
- Headache
"""


def make_doc(text, **extra):
    base = {"id": "test", "org": "Org", "scope": "chicago", "url": "https://x.gov",
            "title": "Hot Weather", "page_date": "2026-01-01", "scraped_at": "2026-12-15"}
    return {**base, "text": text, **extra}


class TestSplitSections(unittest.TestCase):
    def test_heading_paths(self):
        paths = [path for path, _ in split_sections(SAMPLE)]
        self.assertEqual(paths, ["Hot Weather", "Hot Weather > What is heatstroke?",
                                 "Hot Weather > Heat exhaustion symptoms"])

    def test_no_headings_is_one_section(self):
        sections = split_sections("Just a paragraph.\n\nAnother paragraph.")
        self.assertEqual(len(sections), 1)
        self.assertEqual(sections[0][0], "")


class TestPacking(unittest.TestCase):
    def test_long_text_is_split_under_max(self):
        paragraph = " ".join(["Stay hydrated and cool."] * 200)  # ~800 words
        chunks = pack_paragraphs(paragraph, max_words=100)
        self.assertGreater(len(chunks), 1)
        for chunk in chunks:
            self.assertLessEqual(len(chunk.split()), 100)

    def test_list_stays_together(self):
        body = "Symptoms may include:\n\n- Dizziness\n- Headache\n- Nausea"
        self.assertEqual(len(pack_paragraphs(body)), 1)


class TestChunkDocument(unittest.TestCase):
    def test_metadata_is_kept(self):
        chunks = chunk_document(make_doc(SAMPLE, manual=True))
        self.assertTrue(chunks)
        for chunk in chunks:
            self.assertEqual(chunk["source_id"], "test")
            self.assertEqual(chunk["url"], "https://x.gov")
            self.assertEqual(chunk["page_date"], "2026-01-01")
            self.assertTrue(chunk["manual"])

    def test_tiny_sections_are_merged(self):
        chunks = chunk_document(make_doc(SAMPLE))
        self.assertLess(len(chunks), 3)  # three tiny sections should not stay three chunks

    def test_ids_are_unique_and_ordered(self):
        long_text = "\n\n".join(f"## Topic {i}\n\n" + " ".join(["word"] * 200) for i in range(4))
        chunks = chunk_document(make_doc(long_text))
        ids = [c["chunk_id"] for c in chunks]
        self.assertEqual(ids, sorted(set(ids)))

    def test_no_chunk_far_over_max(self):
        long_text = "## A\n\n" + " ".join(["word."] * 1000)
        for chunk in chunk_document(make_doc(long_text)):
            self.assertLessEqual(chunk["word_count"], MAX_WORDS * 1.2)

    def test_embedding_text_includes_context(self):
        chunk = chunk_document(make_doc(SAMPLE))[0]
        self.assertIn("Hot Weather", embedding_text(chunk))


if __name__ == "__main__":
    unittest.main()
