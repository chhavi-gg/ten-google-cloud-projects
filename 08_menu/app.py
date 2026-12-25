"""Turn a menu into another language, and prove the prices didn't change:  python app.py menu.txt French"""
import json
import os
import re
import sys
from pathlib import Path

from google import genai
from google.genai import types

MODEL = os.environ.get("MODEL", "gemini-3.8-flash")
SHAPE = {"type": "ARRAY", "items": {"type": "OBJECT", "required": ["dish", "about", "price"], "properties": {
    "dish": {"type": "STRING", "description": "The dish in its own language, unchanged"}, "about": {"type": "STRING", "description": "What it is, in up to 8 words, in the new language"}, "price": {"type": "INTEGER"}}}}


def connect():
    return genai.Client(enterprise=True, project=os.environ["GOOGLE_CLOUD_PROJECT"], location="global")


def translate(client, menu, language):
    answer = client.models.generate_content(model=MODEL, contents=menu, config=types.GenerateContentConfig(
        system_instruction=f"This is a menu. Describe each dish in {language}. Keep every dish and every price.", response_mime_type="application/json", response_schema=SHAPE))
    if not answer.text:
        raise RuntimeError("No answer came back. Try again.")
    dishes = json.loads(answer.text)
    # The menu and the answer must have the same prices, in the same order. Code can check that. You shouldn't have to.
    same = [int(price) for price in re.findall(r"(\d+)\s*$", menu, re.M)] == [dish["price"] for dish in dishes]
    return dishes, same


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    dishes, same = translate(connect(), Path(sys.argv[1]).read_text(encoding="utf-8"), sys.argv[2])
    for dish in dishes:
        print(f"{dish['dish']:<20}{dish['price']:>6}  {dish['about']}")
    print("\nAll prices match the menu." if same else "\nThe prices don't match the menu. Don't print this.")
