"""TriageLens: deterministic defect triage for quality engineering.
Extractive log summarization, severity classification, duplicate detection
via token-set similarity, and runbook retrieval (RAG-style, no LLM)."""
import re
from collections import Counter

SEVERITY_SIGNALS = {
    "critical": ["crash", "data loss", "security", "outage", "breach", "corruption"],
    "high": ["exception", "error", "failed", "timeout", "500", "nullpointer"],
    "medium": ["warning", "slow", "retry", "degraded", "flaky"],
    "low": ["typo", "cosmetic", "minor", "alignment"],
}
STOP = set("the a an is are was were in on at to of for and or with this that it its be by".split())

def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]

def classify_severity(title, body):
    text = (title + " " + body).lower()
    for sev in ["critical", "high", "medium", "low"]:
        if any(sig in text for sig in SEVERITY_SIGNALS[sev]):
            return sev
    return "low"

def summarize_log(log_text, max_lines=3):
    """Extractive summary: rank lines by error-keyword density, keep order."""
    lines = [l.strip() for l in log_text.strip().split("\n") if l.strip()]
    if len(lines) <= max_lines: return lines
    keys = ["error", "exception", "fail", "caused by", "at com.", "at org.", "traceback", "fatal"]
    scored = []
    for i, l in enumerate(lines):
        s = sum(1 for k in keys if k in l.lower())
        scored.append((i, s, l))
    top = sorted(scored, key=lambda x: (-x[1], x[0]))[:max_lines]
    return [l for _, _, l in sorted(top)]

def similarity(a, b):
    sa, sb = set(tokens(a)), set(tokens(b))
    if not sa or not sb: return 0.0
    return len(sa & sb) / len(sa | sb)

def find_duplicates(new_defect, existing, threshold=0.6):
    text = new_defect["title"] + " " + new_defect["body"]
    out = []
    for d in existing:
        sim = similarity(text, d["title"] + " " + d["body"])
        if sim >= threshold: out.append((d["id"], round(sim, 3)))
    return sorted(out, key=lambda x: -x[1])

class RunbookIndex:
    def __init__(self, docs):  # docs: list of {id, title, body}
        self.docs = docs
        self.df = Counter()
        for d in docs:
            for t in set(tokens(d["title"] + " " + d["body"])): self.df[t] += 1
    def retrieve(self, query, k=2):
        q = set(tokens(query))
        scored = []
        for d in self.docs:
            dt = Counter(tokens(d["title"] + " " + d["body"]))
            s = sum(dt[t] for t in q)
            if s: scored.append((d["id"], s))
        return [i for i, _ in sorted(scored, key=lambda x: (-x[1], x[0]))[:k]]

def triage(defect, existing, runbooks):
    sev = classify_severity(defect["title"], defect["body"])
    dups = find_duplicates(defect, existing)
    rb = RunbookIndex(runbooks).retrieve(defect["title"] + " " + defect["body"])
    return {"severity": sev, "duplicates": dups,
            "suggested_runbooks": rb,
            "route": "duplicate_review" if dups else ("sev1_queue" if sev in ("critical", "high") else "standard_queue")}
