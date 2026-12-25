"""An agent that handles returns, inside your rules:  python app.py "My lamp from order A12 arrived broken" """
import os
import sys

from google import genai
from google.genai import types

MODEL, MOST, LIMIT = os.environ.get("MODEL", "gemini-3.8-flash"), 1000, 6
RULES = "You work at a shop's returns desk. Look up the order before anything else. Refund only broken or wrong items. Be kind and short. If you can't help, say a person will write back."


class Shop:
    """The rules live here, so nobody can talk the model into breaking them."""
    def __init__(self):
        self.orders = {"A12": {"item": "Clay lamp", "paid": 250, "days_ago": 5, "refunded": False}, "B07": {"item": "Desk", "paid": 7000, "days_ago": 3, "refunded": False},
                       "C33": {"item": "Mug", "paid": 300, "days_ago": 90, "refunded": False}}

    def find_order(self, number):
        return self.orders.get(number.upper(), {"error": "No such order"})

    def refund(self, number, reason):
        order = self.orders.get(number.upper())
        if not order or order["refunded"] or order["days_ago"] > 30 or order["paid"] > MOST:
            return {"error": "Not allowed. It needs a real order, under 30 days old, not refunded yet, and at most ₹1,000."}
        order["refunded"] = True
        return {"refunded": order["paid"]}


def tool(name, description, **fields):
    return types.FunctionDeclaration(name=name, description=description, parameters_json_schema={"type": "object", "properties": {field: {"type": "string"} for field in fields}, "required": list(fields)})


TOOLS = types.Tool(function_declarations=[tool("find_order", "Looks up an order by its number.", number=str), tool("refund", "Pays the full price back.", number=str, reason=str)])


def connect():
    return genai.Client(enterprise=True, project=os.environ["GOOGLE_CLOUD_PROJECT"], location="global")


def agent(client, shop, message, allow, show=lambda line: None):
    history = [types.Content(role="user", parts=[types.Part.from_text(text=message)])]
    config = types.GenerateContentConfig(system_instruction=RULES, tools=[TOOLS], automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))  # We run the tools ourselves, so we can say no.
    for _ in range(LIMIT):
        answer = client.models.generate_content(model=MODEL, contents=history, config=config)
        if not answer.candidates or not answer.candidates[0].content:
            return "No answer came back. Try again."
        history.append(answer.candidates[0].content)  # The whole turn goes back, the model's own thinking included.
        if not answer.function_calls:
            return answer.text
        results = []
        for call in answer.function_calls:
            values = dict(call.args or {})
            if call.name == "find_order":
                result = shop.find_order(values.get("number", ""))
            elif call.name == "refund":
                result = shop.refund(values.get("number", ""), values.get("reason", "")) if allow(values) else {"error": "The person said no. Don't try again."}
            else:
                result = {"error": "There is no such tool"}
            show(f"  {call.name}({', '.join(map(str, values.values()))}) -> {result}")
            results.append(types.Part(function_response=types.FunctionResponse(id=call.id, name=call.name, response=result)))
        history.append(types.Content(role="user", parts=results))
    return "I stopped because it was taking too many steps."


def permission(values):
    try:
        return input(f"  Refund order {values.get('number')} because: {values.get('reason')}? (y/n) ").strip().lower() == "y"
    except EOFError:
        return False


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    print("\n" + agent(connect(), Shop(), sys.argv[1], permission, print))
