"""Two small functions and a message between them. One takes a sign-up, the other does the work later."""
import base64
import json
import os
import re
from functools import cache

import functions_framework
from google.api_core.exceptions import AlreadyExists
from google.cloud import firestore, pubsub_v1


@cache
def sender():
    return pubsub_v1.PublisherClient()


@cache
def database():
    return firestore.Client()


@functions_framework.http
def sign_up(request):
    body = request.get_json(silent=True)
    email = body.get("email", "") if isinstance(body, dict) else ""
    if not isinstance(email, str) or len(email) > 200 or not re.fullmatch(r"[^@\s/]+@[^@\s/]+\.[^@\s/]+", email):
        return {"error": "Send an email address"}, 400
    topic = sender().topic_path(os.environ["GOOGLE_CLOUD_PROJECT"], "sign-ups")
    sender().publish(topic, json.dumps({"email": email.lower()}).encode()).result(timeout=10)  # Wait, so we never say thanks for a message that got lost.
    return {"message": "Thanks. You're on the list."}, 202


@functions_framework.cloud_event
def welcome(event):
    """Pub/Sub can deliver a message twice, so the email is the document's name and can only be created once."""
    email = json.loads(base64.b64decode(event.data["message"]["data"]))["email"]
    try:
        database().collection("people").document(email).create({"email": email, "joined": firestore.SERVER_TIMESTAMP})
    except AlreadyExists:
        print("Already on the list")
        return
    print("Added one person")  # No email in the log. Logs are read by more people than you think.
