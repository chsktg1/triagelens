import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from triagelens import classify_severity, summarize_log, find_duplicates, triage

LOG = """INFO starting service
WARN retrying connection
ERROR failed to write to database
Exception: NullPointerException in handler
Caused by: java.sql.SQLException: connection timeout
INFO request completed
DEBUG heartbeat ok"""
EXISTING = [{"id": "D1", "title": "Player crashes on launch", "body": "app crash when opening video player on android"},
            {"id": "D2", "title": "Subtitle alignment off", "body": "cosmetic subtitle position wrong"}]
RUNBOOKS = [{"id": "RB1", "title": "Database connection timeout runbook", "body": "check pool size and database timeout settings"},
            {"id": "RB2", "title": "Subtitle rendering guide", "body": "subtitle font and alignment checks"}]

class T(unittest.TestCase):
    def test_severity_critical(self):
        self.assertEqual(classify_severity("App crash on startup", "users see crash"), "critical")
    def test_severity_high(self):
        self.assertEqual(classify_severity("API returns 500", "exception in handler"), "high")
    def test_severity_low_default(self):
        self.assertEqual(classify_severity("Button color", "looks slightly off"), "low")
    def test_summary_picks_error_lines(self):
        s = summarize_log(LOG, 2)
        self.assertTrue(any("ERROR" in l or "Caused by" in l for l in s))
        self.assertEqual(len(s), 2)
    def test_summary_short_log_unchanged(self):
        self.assertEqual(summarize_log("one line"), ["one line"])
    def test_duplicate_found(self):
        d = {"title": "Video player crashes at launch", "body": "crash opening video player android app"}
        dups = find_duplicates(d, EXISTING, threshold=0.3)
        self.assertEqual(dups[0][0], "D1")
    def test_no_duplicate_for_unrelated(self):
        d = {"title": "Billing invoice totals wrong", "body": "invoice tax calculation incorrect"}
        self.assertEqual(find_duplicates(d, EXISTING, threshold=0.5), [])
    def test_triage_routes_duplicate(self):
        d = {"title": "Video player crashes at launch", "body": "crash opening video player android app"}
        r = triage(d, EXISTING, RUNBOOKS)
        self.assertEqual(r["route"], "duplicate_review")
    def test_triage_runbook_retrieval(self):
        d = {"title": "Database timeout error", "body": "exception connection timeout failed"}
        r = triage(d, [], RUNBOOKS)
        self.assertEqual(r["suggested_runbooks"][0], "RB1")
        self.assertEqual(r["severity"], "high")
        self.assertEqual(r["route"], "sev1_queue")
if __name__ == "__main__": unittest.main()
