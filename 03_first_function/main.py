"""How long does this take to read? Open /?words=900"""
import functions_framework

PER_MINUTE = 200


@functions_framework.http
def reading_time(request):
    try:
        words = int(request.args.get("words", ""))
        if not 1 <= words <= 1_000_000:
            raise ValueError
    except ValueError:  # Anyone can call this, so expect anything.
        return {"error": "Add the number of words, like this: ?words=900"}, 400
    return {"words": words, "minutes": max(1, round(words / PER_MINUTE))}
