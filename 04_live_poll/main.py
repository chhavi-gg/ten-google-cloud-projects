"""A poll that everyone watches live. One vote each."""
import re
import uuid
from functools import cache
from pathlib import Path

import functions_framework
from flask import make_response
from google.cloud import firestore

OPTIONS = ["Workshop", "Talk", "Demo day"]


@cache
def database():
    return firestore.Client()


def cast(store, voter, choice):
    """Counts the vote, or moves it if this person already voted. A transaction does all of it or none of it."""
    votes, totals = store.collection("votes").document(voter), store.collection("poll").document("totals")

    @firestore.transactional
    def change(transaction):
        before = votes.get(transaction=transaction)
        old = before.get("choice") if before.exists else None
        if old == choice:
            return
        steps = {str(choice): firestore.Increment(1)}
        if old is not None:
            steps[str(old)] = firestore.Increment(-1)
        transaction.set(votes, {"choice": choice})
        transaction.set(totals, steps, merge=True)
    change(store.transaction())


def count(store):
    saved = store.collection("poll").document("totals").get()
    found = saved.to_dict() if saved.exists else {}
    return [{"name": name, "votes": found.get(str(number), 0)} for number, name in enumerate(OPTIONS)]


@functions_framework.http
def poll(request):
    if request.path == "/results":
        return {"options": count(database())}
    if request.path == "/vote" and request.method == "POST":
        voter = request.cookies.get("voter", "")
        choice = (request.get_json(silent=True) or {}).get("choice") if request.is_json else None
        if not re.fullmatch(r"[0-9a-f]{32}", voter) or type(choice) is not int or not 0 <= choice < len(OPTIONS):
            return {"error": "Open the page and choose one"}, 400
        cast(database(), voter, choice)
        return {"options": count(database())}
    if request.path != "/":
        return {"error": "Not found"}, 404
    page = make_response((Path(__file__).parent / "page.html").read_text(encoding="utf-8"))
    if not request.cookies.get("voter"):  # Remembers this browser. Someone who clears it can vote again, so this isn't for elections.
        page.set_cookie("voter", uuid.uuid4().hex, max_age=30 * 86400, httponly=True, secure=True, samesite="Lax")
    return page
