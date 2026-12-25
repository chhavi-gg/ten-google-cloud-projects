"""Tick a habit each day and see your streak:  python app.py walk"""
import sys
from datetime import date, timedelta

from google.cloud import firestore


def tick(database, habit, today):
    # The day is the document's name, so ticking twice on one day still counts once.
    database.collection("habits").document(habit).collection("days").document(today.isoformat()).set({"day": today.isoformat()})


def streak(database, habit, today, most=400):
    """Counts back from today, or from yesterday if you haven't ticked today yet."""
    days = database.collection("habits").document(habit).collection("days").order_by("day", direction=firestore.Query.DESCENDING).limit(most)
    done = {day.id for day in days.stream()}
    day, count = today if today.isoformat() in done else today - timedelta(days=1), 0
    while day.isoformat() in done:
        day, count = day - timedelta(days=1), count + 1
    return count


if __name__ == "__main__":
    if len(sys.argv) != 2 or "/" in sys.argv[1]:
        sys.exit(__doc__)
    store = firestore.Client()
    tick(store, sys.argv[1], date.today())
    print(f"{sys.argv[1]}: {streak(store, sys.argv[1], date.today())} days in a row")
