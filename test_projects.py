"""Runs all ten projects on the pretend Google Cloud:  python -m unittest"""
import inspect
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest import mock

import pretend_google as pretend
import try_projects as projects
from google.cloud import bigquery, firestore, pubsub_v1, storage


class Projects(unittest.TestCase):
    def run_one(self, number):
        out = io.StringIO()
        with redirect_stdout(out):
            projects.PROJECTS[number - 1]()
        return out.getvalue()

    def test_every_project_and_every_call(self):
        """Every call to the pretend cloud must also be a call the real package accepts."""
        pairs = {pretend.Blob: storage.Blob, pretend.Bucket: storage.Bucket, pretend.Document: firestore.DocumentReference, pretend.Collection: firestore.CollectionReference,
                 pretend.Store: firestore.Client, pretend.Transaction: firestore.Transaction, pretend.Sender: pubsub_v1.PublisherClient, pretend.Warehouse: bigquery.Client}
        checked = set()

        def watch(name, real, original):
            def call(self, *args, **more):
                inspect.signature(real).bind(*(() if name == "Sender.topic_path" else (self,)), *args, **more)  # topic_path is static.
                checked.add(name)
                return original(self, *args, **more)
            return call
        patches = []
        for fake, real in pairs.items():
            for name, original in list(vars(fake).items()):
                if inspect.isfunction(original) and not name.startswith("_") and name not in ("keep", "then"):
                    target = getattr(real, name, None) or getattr(storage.Client, name)
                    patches.append(mock.patch.object(fake, name, watch(f"{fake.__name__}.{name}", target, original)))
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        expected = ["Meet on Friday", "4 days in a row", '"minutes": 4', "Still one vote each", "61% sure", "['asha@example.com']", "3,000,000 MB", "Don't print this", "refunded ₹250", "403"]
        for number, words in enumerate(expected, 1):
            with self.subTest(number):
                self.assertIn(words, self.run_one(number))
        self.assertGreaterEqual(len(checked), 18, checked)

    def test_streak_survives_gaps(self):
        app, store, day = projects.load("02_habits"), pretend.Store(), projects.date(2026, 3, 1)
        self.assertEqual(app.streak(store, "walk", day), 0)
        app.tick(store, "walk", day - projects.timedelta(days=1))  # The 28th of February.
        self.assertEqual(app.streak(store, "walk", day), 1)

    def test_poll_refuses_bad_votes(self):
        site, store = projects.open_site("04_live_poll", "poll"), pretend.Store()
        with mock.patch.object(sys.modules["main"], "database", lambda: store):
            page = site.get("/")
            self.assertIn("HttpOnly", page.headers["Set-Cookie"])
            site.set_cookie("voter", "a" * 32)
            for body in [{"choice": 9}, {"choice": True}, {"choice": "0"}, [], None]:
                self.assertEqual(site.post("/vote", json=body).status_code, 400)
            site.set_cookie("voter", "../totals")
            self.assertEqual(site.post("/vote", json={"choice": 0}).status_code, 400)
        self.assertEqual(store.data, {})

    def test_sign_up_refuses_bad_emails(self):
        site = projects.open_site("06_sign_ups", "sign_up")
        for body in [{"email": "a/b@c.com"}, {"email": 5}, {}, [], None]:
            self.assertEqual(site.post("/", json=body).status_code, 400)

    def test_big_data_sets_the_hard_stop(self):
        app, house = projects.load("07_big_data"), pretend.Warehouse(10, [])
        app.ask(house, "Moon")
        self.assertTrue(house.jobs[0].dry_run)
        self.assertEqual((house.jobs[1].maximum_bytes_billed, house.jobs[1].query_parameters[0].value), (app.LIMIT, "moon"))

    def test_refund_rules(self):
        shop = projects.load("09_refund_agent").Shop()
        self.assertEqual([("refunded" in shop.refund(number, "broken")) for number in ["A12", "A12", "B07", "C33", "Z99"]], [True, False, False, False, False])

    def test_agent_hears_no(self):
        app = projects.load("09_refund_agent")
        model, shop = pretend.Model(("refund", {"number": "A12", "reason": "x"}), "A person will write back."), app.Shop()
        app.agent(model, shop, "Refund me", lambda values: False)
        self.assertFalse(shop.orders["A12"]["refunded"])
        result = model.seen[1]["contents"][-1].parts[0].function_response
        self.assertEqual(result.id, "call-1")
        self.assertIn("said no", result.response["error"])

    def test_board(self):
        site, store = projects.open_site("10_notice_board", "board"), pretend.Store()
        app = sys.modules["main"]
        with mock.patch.object(app, "database", lambda: store), mock.patch.object(app, "PER_DAY", 3), mock.patch.dict("os.environ", OWNER_PASSWORD="right"):
            with mock.patch.object(app, "ai", side_effect=RuntimeError):  # When the AI is down, a person decides.
                self.assertIn("A person", site.post("/notices", json={"text": "First notice"}).get_json()["message"])
            with mock.patch.object(app, "check", lambda text: "shown"), mock.patch.object(app, "datetime", SimpleNamespace(now=lambda zone: self.later())):
                site.post("/notices", json={"text": "Second notice"})
                self.assertEqual(site.post("/notices", json={"text": "Third notice"}).status_code, 201)
                self.assertEqual(site.post("/notices", json={"text": "Fourth notice"}).status_code, 429)
            self.assertEqual([row["text"] for row in site.get("/notices").get_json()["notices"]], ["Third notice", "Second notice"])
            owner = {"X-Owner": "right"}
            self.assertEqual(site.get("/waiting", headers={"X-Owner": "wrong"}).status_code, 403)
            key = site.get("/waiting", headers=owner).get_json()["notices"][0]["id"]
            self.assertEqual(site.post("/waiting", headers=owner, json={"id": "a/b", "yes": True}).status_code, 404)
            site.post("/waiting", headers=owner, json={"id": key, "yes": True})
            self.assertEqual(len(site.get("/notices").get_json()["notices"]), 3)
        with mock.patch.dict("os.environ", OWNER_PASSWORD=""):
            self.assertEqual(site.get("/waiting", headers={"X-Owner": ""}).status_code, 403, "No password set must lock everyone out")

    def later(self, clock=[0]):
        from datetime import datetime, timedelta, timezone
        clock[0] += 1
        return datetime.now(timezone.utc) + timedelta(milliseconds=50 * clock[0])


if __name__ == "__main__":
    unittest.main()
