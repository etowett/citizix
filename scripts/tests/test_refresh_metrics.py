import datetime
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import refresh_metrics as metrics


class TrafficTests(unittest.TestCase):
    def test_equal_periods(self):
        self.assertEqual(list(metrics.windows(datetime.date(2026, 12, 21))), [
            ("2026-11-20", "2026-12-17"), ("2026-10-23", "2026-11-19")])

    def test_missing_and_capped(self):
        self.assertEqual(metrics.boost({}, {"sessions": 300}), (0, []))
        self.assertEqual(metrics.boost({"sessions": 1, "clicks": 0, "impressions": 9999},
                                       {"sessions": 200, "clicks": 150})[0], 30)
        self.assertIsNone(metrics.page_key("https://other.example/example/"))

    @patch("refresh_metrics.subprocess.check_output")
    @patch("refresh_metrics.ga_report.token", return_value="test")
    @patch("refresh_metrics.ga_report.post")
    def test_join(self, post, token, hugo):
        hugo.return_value = "path,permalink\na.md,https://citizix.com/a/\n"
        def reports(n):
            return [{"rows": [{"dimensionValues": [{"value": "/a"}],
                               "metricValues": [{"value": str(n)}]}]},
                    {"rows": [{"keys": ["https://citizix.com/a/"], "clicks": n, "impressions": 500}]}]
        post.side_effect = reports(5) + reports(25)
        records = [dict(file=f, raw=10, score=10, reasons=[]) for f in ("a.md", "draft.md")]
        metrics.enrich(records, datetime.date(2026, 12, 21))
        self.assertEqual([r["score"] for r in records], [15, 10])

    def test_no_match_is_not_a_successful_report(self):
        with patch.object(metrics.subprocess, "check_output", return_value="path,permalink\n"), \
             patch.object(metrics.ga_report, "token", return_value="test"), \
             patch.object(metrics, "fetch", return_value={}):
            with self.assertRaisesRegex(ValueError, "no current analytics"):
                metrics.enrich([{"file": "unpublished.md"}], datetime.date(2026, 12, 21))
