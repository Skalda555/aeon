import base64
import json
import time
import unittest
from unittest.mock import patch

import budget
import research
import sources
from http_client import SourceError, request

START = "2026-11-03"
END = "2026-12-03"


class ResearchTests(unittest.TestCase):
    def test_existing_topic_options_and_slug(self):
        self.assertEqual(research.parse_topic("Bitcoin ETF --quick --days=14"),
                         ("Bitcoin ETF", "bitcoin-etf", 14, True))
        for invalid in ("", "word; echo unsafe", "https://example.net", "foo --days=0", "foo --bad", "foo\nbar"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                research.parse_topic(invalid)

    def test_no_keys_and_source_failure_keep_other_evidence(self):
        row = sources.result("Hacker News", "https://news.ycombinator.com/item?id=1", "Bitcoin ETF growth",
                             "", "2026-11-15")
        def blocked(*_):
            raise SourceError("HTTP 403")
        with patch.object(research.dates, "get_date_range", return_value=(START, END)), patch.dict(
            research.PLATFORMS, {"Hacker News": lambda *_: [row], "Reddit": blocked}, clear=True
        ), patch.object(budget, "reserve") as reserve, patch.object(sources, "x_search") as paid:
            data = research.research("Bitcoin ETF", {}, {})
        self.assertEqual(data["sources"]["Reddit"]["stav"], "HTTP 403")
        self.assertEqual(data["evidence"][0]["id"], 1)
        self.assertEqual(data["api"]["requests"], 0)
        reserve.assert_not_called()
        paid.assert_not_called()

    def test_relevance_date_deduplication_and_clusters(self):
        def row(index, title, date="2026-11-22"):
            return sources.result("Hacker News", f"https://news.ycombinator.com/item?id={index}", title, "", date)
        rows = [row(1, "Bitcoin ETF rapid institutional growth"), row(2, "Bitcoin ETF rapid institutional growth"),
                row(3, "Bitcoin ETF rapid institutional optimism"), row(4, "Bitcoin ETF risk", "2026-10-10"),
                row(5, "Tropical plants in South America")]
        selected, groups = research.rank("Bitcoin ETF", START, END, 30, rows, 10)
        self.assertEqual(len(selected), 2)
        self.assertEqual(groups, [[1, 2]])
        self.assertTrue(any(row["sentiment"] == "kladný" for row in selected))

    def test_read_only_routes_headers_and_response_shapes(self):
        tweet = {"id": "123", "text": "Bitcoin ETF", "createdAt": "Mon Nov 16 03:51:48 +0000 2026"}
        cases = {
            "twitterapi": ({"tweets": [tweet]}, "X-API-Key"),
            "xquik": ({"tweets": [tweet]}, "X-API-Key"),
            "twexapi": ({"code": 200, "data": [{"tweet_id": "123", "text": tweet["text"], "created_at": tweet["createdAt"]}]},
                        "Authorization"),
        }
        for provider, (response, header) in cases.items():
            with self.subTest(provider=provider), patch.object(sources, "request", return_value=response) as http:
                rows, count = sources.x_search(provider, "fixture", "Bitcoin ETF", START, END, 5)
                self.assertEqual(count, 1)
                self.assertEqual(rows[0]["url"], "https://x.com/i/status/123")
                self.assertEqual(http.call_args.args[0], provider)
                self.assertEqual(http.call_args.kwargs["header"][0], header)

    def test_xml_and_citation_guards(self):
        with patch.object(sources, "request", return_value=b'<!DOCTYPE feed [<!ENTITY x SYSTEM "file:///private">]><feed/>'):
            with self.assertRaises(SourceError):
                sources.arxiv("bitcoin", START, END)
        self.assertIsNone(sources.result("X", "https://127.0.0.1/status/13", "Title", "", END))
        self.assertEqual(sources.plain("Hi <b>there</b> https://example.net/a\u202e", 100), "Hi there")

    def test_transport_rejects_redirect_without_following(self):
        with patch("http_client.http.client.HTTPSConnection") as https:
            conn = https.return_value
            conn.getresponse.return_value.status = 302
            with self.assertRaisesRegex(SourceError, "302"):
                request("twitterapi", header=("X-API-Key", "fixture"))
            https.assert_called_once_with("api.twitterapi.io", timeout=8)
            conn.close.assert_called_once()


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.settings = {"provider": "twitterapi", "monthlyBudgetCents": 1, "maxPosts": 1}
        self.env = {"TWITTERAPI_IO_KEY": "fixture1", "XQUIK_API_KEY": "fixture2"}

    def test_exhaustion_disables_all_paid_providers(self):
        with patch.object(budget, "reserve", return_value=(None, 9000)) as reserve, patch.object(sources, "x_search") as paid:
            state, rows, usage = research.x_result(self.settings, "Bitcoin", START, END, self.env, {})
        self.assertIn("vyčerpán", state)
        self.assertEqual(usage["requests"], 0)
        self.assertEqual(rows, [])
        self.assertEqual(reserve.call_args.args[-3:], ("twitterapi", 3000, 10000))
        paid.assert_not_called()

    def test_success_and_failure_reserve_before_call_and_cache_only_success(self):
        tweet = sources.result("X", "https://x.com/i/status/123", "", "Bitcoin fixture1", END)
        events = []
        def reserve(*_):
            events.append("reserve")
            return 3000, 3000
        def paid(*_):
            self.assertEqual(events, ["reserve"])
            events.append("paid")
            return [tweet, tweet], 2
        cache = {}
        with patch.object(budget, "reserve", side_effect=reserve), patch.object(sources, "x_search", side_effect=paid):
            _, rows, usage = research.x_result(self.settings, "Bitcoin", START, END, self.env, cache)
            _, repeated, cached = research.x_result(self.settings, "Bitcoin", START, END, self.env, cache)
        self.assertEqual(len(rows), 1)
        self.assertNotIn("fixture1", rows[0]["text"])
        self.assertEqual(usage["postsFetched"], 2)
        self.assertEqual(repeated, rows)
        self.assertEqual(cached["requests"], 0)
        self.assertTrue(cached["cache"])
        for key, (_, value) in list(cache.items()):
            cache[key] = (time.time() - 21601, value)
        with patch.object(budget, "reserve", return_value=(3000, 6000)), patch.object(
            sources, "x_search", side_effect=SourceError("HTTP 429")
        ):
            state, _, usage = research.x_result(self.settings, "Bitcoin", START, END, self.env, cache)
        self.assertEqual(state, "HTTP 429")
        self.assertEqual(usage["reservedMicroUsd"], 3000)

    def test_ledger_conflict_rereads_before_reserving(self):
        month = budget.datetime.now(budget.timezone.utc).strftime("%Y-%m")
        def ledger(count):
            state = {"month": month, "reserved": {"xquik": count * 3000}, "requests": {"xquik": count}}
            return {"sha": "abc", "content": base64.b64encode(json.dumps(state).encode())}
        with patch.object(budget, "request", side_effect=[ledger(2), SourceError("HTTP 409", 409), ledger(3)]) as http:
            result = budget.reserve("user/repo", "fixture", "a" * 40, "twitterapi", 3000, 10_000)
        self.assertEqual(result, (None, 9000))
        self.assertEqual([call.args[0] for call in http.call_args_list], ["ledger-read", "ledger-write", "ledger-read"])

    def test_first_run_and_future_or_corrupt_state(self):
        with patch.object(budget, "request", side_effect=[SourceError("HTTP 404", 404), {}, {}]) as http:
            self.assertEqual(budget.reserve("user/repo", "fixture", "a" * 40, "xquik", 150, 10000), (150, 150))
            self.assertEqual(http.call_args.kwargs["body"]["branch"], budget.BRANCH)
        with patch.object(budget, "request", return_value={"sha": "a", "content": "invalid"}):
            with self.assertRaisesRegex(SourceError, "Poškozená"):
                budget.reserve("user/repo", "fixture", "a" * 40, "xquik", 150, 10000)


if __name__ == "__main__":
    unittest.main()
