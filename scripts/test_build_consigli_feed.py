"""Tests for build_consigli_feed.py. Run: python3 -m unittest discover -s scripts -p 'test_*.py'"""
import json
import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_consigli_feed as b  # noqa: E402

BASE = "https://arrivato.flbanca.it/come-arrivare/"


def meta(**over):
    m = {
        "consiglio_id": "villaggio-natale-2026",
        "consiglio_enabled": True,
        "consiglio_priority": 50,
        "consiglio_title": "Come arrivare al Villaggio di Natale",
        "consiglio_body": "In piazza Solferino fermano i bus 11, 14, 29, 59, 63 e 67.",
        "consiglio_cta": "Apri la guida",
        "consiglio_start": "2026-12-05",
        "consiglio_end": "2027-01-06",
        "consiglio_placements": ["home", "stop", "nearby"],
        "consiglio_stop_codes": ["1294", "2069", "3418", "2529", "2531"],
        "consiglio_line_ids": ["11", "14", "29", "59", "59/", "63", "67"],
    }
    m.update(over)
    return {k: v for k, v in m.items() if v is not None}


def page(name, m=None, canonical=None):
    canonical = canonical or BASE + name
    block = f'<script type="application/json" id="consiglio">{json.dumps(m)}</script>' if m is not None else ""
    return f'<!doctype html><html lang="it"><head><link rel="canonical" href="{canonical}">{block}</head><body></body></html>'


def collect(pages):
    return b.collect_tips(pages, [])


class Valid(unittest.TestCase):
    def test_villaggio_matches_spec_example(self):
        tips = collect({"villaggio-di-natale.html": page("villaggio-di-natale.html", meta())})
        self.assertEqual(tips, [{
            "id": "villaggio-natale-2026",
            "enabled": True,
            "priority": 50,
            "title": "Come arrivare al Villaggio di Natale",
            "body": "In piazza Solferino fermano i bus 11, 14, 29, 59, 63 e 67.",
            "ctaLabel": "Apri la guida",
            "url": BASE + "villaggio-di-natale.html",
            "startAt": "2026-12-05T00:00:00+01:00",
            "endAt": "2027-01-06T23:59:59+01:00",
            "placements": ["home", "stop", "nearby"],
            "match": {"stopCodes": ["1294", "2069", "3418", "2529", "2531"],
                      "lineIds": ["11", "14", "29", "59", "59/", "63", "67"]},
            "icon": None,
        }])

    def test_guide_without_block_or_id_is_left_out(self):
        pages = {"a.html": page("a.html"), "b.html": page("b.html", {"consiglio_enabled": True})}
        self.assertEqual(collect(pages), [])

    def test_disabled_guide_is_left_out(self):
        self.assertEqual(collect({"a.html": page("a.html", meta(consiglio_enabled=False))}), [])

    def test_sorted_by_id_and_placements_in_fixed_order(self):
        pages = {
            "a.html": page("a.html", meta(consiglio_id="zeta", consiglio_placements=["stop", "home"])),
            "b.html": page("b.html", meta(consiglio_id="alfa")),
        }
        tips = collect(pages)
        self.assertEqual([t["id"] for t in tips], ["alfa", "zeta"])
        self.assertEqual(tips[1]["placements"], ["home", "stop"])

    def test_feed_roundtrip_validates(self):
        tips = collect({"a.html": page("a.html", meta())})
        feed = b.build_feed(tips, datetime(2026, 12, 3, 9, 0, tzinfo=b.ROME))
        self.assertEqual(feed["updatedAt"], "2026-12-03T09:00:00+01:00")
        b.validate_feed(json.loads(b.dumps(feed)))


class Offsets(unittest.TestCase):
    def test_winter_and_summer_offsets_are_computed(self):
        tips = collect({"p.html": page("p.html", meta(consiglio_start="2027-03-27", consiglio_end="2027-06-15"))})
        self.assertEqual(tips[0]["startAt"], "2027-03-27T00:00:00+01:00")
        self.assertEqual(tips[0]["endAt"], "2027-06-15T23:59:59+02:00")

    def test_local_datetime_without_offset_is_turin_time(self):
        tips = collect({"p.html": page("p.html", meta(consiglio_start="2027-07-01T18:30", consiglio_end="2027-07-01T23:00"))})
        self.assertEqual(tips[0]["startAt"], "2027-07-01T18:30:00+02:00")

    def test_wrong_explicit_offset_is_an_error(self):
        with self.assertRaises(b.FeedError):
            collect({"p.html": page("p.html", meta(consiglio_start="2027-07-01T00:00:00+01:00"))})

    def test_test_does_not_depend_on_machine_zone(self):
        # rome_datetime never reads the local zone: the result carries Europe/Rome.
        self.assertEqual(b.rome_datetime("2026-12-05", end=False).tzinfo, b.ROME)


class Errors(unittest.TestCase):
    def assertFeedError(self, pages):
        with self.assertRaises(b.FeedError):
            collect(pages)

    def test_missing_fields(self):
        for key in ("consiglio_title", "consiglio_body", "consiglio_cta", "consiglio_start",
                    "consiglio_end", "consiglio_placements", "consiglio_priority"):
            with self.subTest(key=key):
                m = meta()
                del m[key]
                self.assertFeedError({"a.html": page("a.html", m)})

    def test_bad_dates(self):
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_start="5 dicembre"))})
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_start="2026-02-30"))})

    def test_end_before_start(self):
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_start="2027-01-07", consiglio_end="2027-01-06"))})

    def test_duplicate_ids(self):
        self.assertFeedError({"a.html": page("a.html", meta()), "b.html": page("b.html", meta())})

    def test_nearby_without_stop_codes(self):
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_stop_codes=[]))})

    def test_lines_only_is_fine_without_nearby(self):
        tips = collect({"a.html": page("a.html", meta(consiglio_stop_codes=[], consiglio_placements=["home", "stop"]))})
        self.assertEqual(tips[0]["match"]["stopCodes"], [])

    def test_no_stops_and_no_lines(self):
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_stop_codes=[], consiglio_line_ids=[], consiglio_placements=["home"]))})

    def test_unknown_or_route_placement(self):
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_placements=["route"]))})
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_placements=[]))})

    def test_canonical_of_another_page(self):
        self.assertFeedError({"a.html": page("a.html", meta(), canonical=BASE + "b.html")})

    def test_canonical_not_https_site(self):
        self.assertFeedError({"a.html": page("a.html", meta(), canonical="http://arrivato.flbanca.it/come-arrivare/a.html")})

    def test_bad_id_priority_codes(self):
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_id="Villaggio Natale"))})
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_priority=-1))})
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_stop_codes=["12a"]))})

    def test_unknown_key_and_emoji(self):
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_sponsor="x"))})
        self.assertFeedError({"a.html": page("a.html", meta(consiglio_title="Natale ✨"))})

    def test_invalid_json_block(self):
        bad = page("a.html").replace("</head>", '<script type="application/json" id="consiglio">{oops</script></head>')
        self.assertFeedError({"a.html": bad})

    def test_long_text_is_only_a_warning(self):
        warnings = []
        b.collect_tips({"a.html": page("a.html", meta(consiglio_body="x" * 130))}, warnings)
        self.assertEqual(len(warnings), 1)


class FeedValidation(unittest.TestCase):
    def test_rejects_extra_fields(self):
        tips = collect({"a.html": page("a.html", meta())})
        feed = b.build_feed(tips, datetime(2026, 12, 3, tzinfo=b.ROME))
        feed["tips"][0]["sponsorLabel"] = "x"
        with self.assertRaises(b.FeedError):
            b.validate_feed(feed)

    def test_rejects_wrong_version(self):
        with self.assertRaises(b.FeedError):
            b.validate_feed({"version": 2, "updatedAt": "2026-12-03T09:00:00+01:00", "tips": []})

    def test_empty_feed_is_valid(self):
        b.validate_feed({"version": 1, "updatedAt": "2026-12-03T09:00:00+01:00", "tips": []})


if __name__ == "__main__":
    unittest.main()
