# TriageLens
Deterministic defect-triage tooling for quality engineering teams (Python 3, stdlib only): extractive log summarization, severity classification from signal phrases, duplicate defect detection via token-set similarity, and runbook retrieval in a RAG style index. No LLM in the loop; every decision is reproducible and testable.
Run: `python3 -m unittest discover -s tests` — 9 tests.
Honest limits: keyword/token heuristics, not a trained model; in-memory only, no server.
