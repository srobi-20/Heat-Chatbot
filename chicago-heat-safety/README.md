# Chicago Heat Safety Chatbot

A retrieval-augmented chatbot that answers extreme-heat safety questions for Chicago
using only text scraped from verified public-health and government sources.

## Pipeline
1. `scripts/scrape.py`: fetch allowlisted pages, extract text, save with metadata
2. chunk by heading and embed into a vector store (next)
3. retrieve relevant chunks for a question (next)
4. generate an answer from the retrieved chunks only, with source links (next)
5. safety layer: hard-coded emergency response and "I'm not sure" fallback

## Setup
```
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/scrape.py
```

## Safety
This project is informational and is not medical advice. Heat stroke symptoms
(confusion, fainting, hot dry skin) always trigger a "call 911" response.
