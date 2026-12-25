"""Try any project on a pretend Google Cloud, on your own computer:  python try_projects.py 1

No account, no cost. Nothing here can reach the real Google Cloud."""
import base64
import importlib.util
import json
import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

HERE = Path(__file__).parent
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
try:
    import functions_framework
    from cloudevents.http import CloudEvent
    from google import genai
    from google.cloud import bigquery, firestore, pubsub_v1, storage, vision
except ImportError:
    sys.exit("First run: python -m pip install -r requirements.txt")
from pretend_google import Bucket, Model, Sender, Store, Warehouse

os.environ["GOOGLE_CLOUD_PROJECT"] = "practice"


def load(folder, file="app"):
    spec = importlib.util.spec_from_file_location(f"{folder}_{file}", HERE / folder / f"{file}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def open_site(folder, function):
    """Runs a function on your computer the way Cloud Run does, and returns a browser for it."""
    return functions_framework.create_app(function, str(HERE / folder / "main.py")).test_client()


def show(title, answer):
    print(f"{title} -> {answer.status_code} {json.dumps(answer.get_json(), ensure_ascii=False)}")


def one():
    app, bucket = load("01_file_cabinet"), Bucket()
    with tempfile.TemporaryDirectory() as name:
        plan = Path(name) / "plan.txt"
        for text in ["Meet on Friday", "Oops, wrong text"]:
            plan.write_text(text)
            app.save(bucket, plan)
    print("Versions, newest first:", app.versions(bucket, "plan.txt"))
    app.back(bucket, "plan.txt")
    print("After going back:       ", app.versions(bucket, "plan.txt"))
    print("The file now says:      ", bucket.files[-1][2].decode())


def two():
    app, store, today = load("02_habits"), Store(), date(2026, 12, 20)
    for days_ago in [6, 3, 2, 1, 1]:
        app.tick(store, "walk", today - timedelta(days=days_ago))
    print(f"Before today's walk: {app.streak(store, 'walk', today)} days in a row")
    app.tick(store, "walk", today)
    print(f"After today's walk:  {app.streak(store, 'walk', today)} days in a row")


def three():
    site = open_site("03_first_function", "reading_time")
    for words in ["900", "lots"]:
        show(f"/?words={words}", site.get("/", query_string={"words": words}))


def four():
    site, store = open_site("04_live_poll", "poll"), Store()
    with mock.patch.object(sys.modules["main"], "database", lambda: store):
        for voter, choices in [("a" * 32, [0]), ("b" * 32, [2, 2]), ("c" * 32, [0, 1])]:
            site.set_cookie("voter", voter)
            for choice in choices:
                answer = site.post("/vote", json={"choice": choice})
            print(f"Person {voter[0].upper()} chose {choices} ->", {option["name"]: option["votes"] for option in answer.get_json()["options"]})
        print("B pressed twice and C changed their mind. Still one vote each.")


def five():
    app = load("05_read_signs")
    letters = lambda word, sure: vision.Word(symbols=[vision.Symbol(text=letter) for letter in word], confidence=sure)
    page = vision.Page(blocks=[vision.Block(paragraphs=[vision.Paragraph(words=[letters("CLOSED", .99), letters("MONDAY", .98), letters("0PEN", .61)])])])
    answer = vision.AnnotateImageResponse(full_text_annotation=vision.TextAnnotation(text="CLOSED MONDAY\n0PEN 10-5\n", pages=[page]))
    text, doubts = app.read(mock.Mock(spec=vision.ImageAnnotatorClient, **{"document_text_detection.return_value": answer}), b"a photo")
    print(text, *[f"Check this one: {word} ({sure:.0%} sure)" for word, sure in doubts], sep="\n")
    print("(An example answer. The real one reads your photo.)")


def six():
    site, sender, store = open_site("06_sign_ups", "sign_up"), Sender(), Store()
    app = sys.modules["main"]
    with mock.patch.object(app, "sender", lambda: sender), mock.patch.object(app, "database", lambda: store):
        for email in ["Asha@example.com", "not an email"]:
            show(email, site.post("/", json={"email": email}))
        message = {"message": {"data": base64.b64encode(sender.sent[0][1]).decode()}}
        for _ in range(2):  # Pub/Sub sometimes delivers twice.
            app.welcome(CloudEvent({"type": "google.cloud.pubsub.topic.v1.messagePublished", "source": "practice"}, message))
    print("On the list:", [path.split("/")[-1] for path in store.data])


def seven():
    app = load("07_big_data")
    rows = [{"play": "example play one", "times": 12}, {"play": "example play two", "times": 7}]
    read, found = app.ask(Warehouse(5_000_000, rows), "moon")
    print(f"Reads {read / 1e6:,.0f} MB", *[f"{play}: {times} times" for play, times in found], "(Example rows. The real table has real counts.)", sep="\n")
    try:
        app.ask(Warehouse(3_000_000_000_000, []), "moon")
    except SystemExit as stop:
        print(f"\nA huge table: {stop}")


def eight():
    app, menu = load("08_menu"), (HERE / "08_menu" / "menu.txt").read_text(encoding="utf-8")
    dishes = [{"dish": "Masala dosa", "about": "Crêpe de riz, pommes de terre épicées", "price": 90}, {"dish": "Pani puri", "about": "Bouchées croquantes, eau épicée", "price": 60},
              {"dish": "Filter coffee", "about": "Café filtre au lait", "price": 40}]
    for price in (40, 400):
        dishes[2]["price"] = price
        found, same = app.translate(Model(json.dumps(dishes)), menu, "French")
        print(*[f"{dish['dish']:<16}{dish['price']:>4}  {dish['about']}" for dish in found], "All prices match.\n" if same else "The prices don't match. Don't print this.", sep="\n")


def nine():
    app = load("09_refund_agent")
    model = Model(("find_order", {"number": "A12"}), ("refund", {"number": "A12", "reason": "Arrived broken"}), "I'm sorry about the lamp. I've refunded ₹250, and you don't need to send it back.")
    message = "My lamp from order A12 arrived broken"
    print(message)
    print("\n" + app.agent(model, app.Shop(), message, lambda values: print("  Refund order A12? (y/n) y") or True, print))


def ten():
    site, store = open_site("10_notice_board", "board"), Store()
    app, model = sys.modules["main"], Model('{"verdict": "ok"}', '{"verdict": "wait"}')
    with mock.patch.object(app, "database", lambda: store), mock.patch.object(app, "ai", lambda: model), mock.patch.dict(os.environ, OWNER_PASSWORD="practice"):
        for text in ["Found: a blue bottle in room 2", "BUY CHEAP PHONES NOW!!!", "Hi"]:
            show(text, site.post("/notices", json={"text": text}))
        print("Everyone sees:", [notice["text"] for notice in site.get("/notices").get_json()["notices"]])
        show("A stranger looks at the waiting ones", site.get("/waiting"))
        print("The owner sees:", [notice["text"] for notice in site.get("/waiting", headers={"X-Owner": "practice"}).get_json()["notices"]])


PROJECTS = [one, two, three, four, five, six, seven, eight, nine, ten]

if __name__ == "__main__":
    number = sys.argv[1] if len(sys.argv) == 2 else ""
    if number not in map(str, range(1, 11)):
        sys.exit("Choose a project from 1 to 10, like this: python try_projects.py 1")
    PROJECTS[int(number) - 1]()
