"""Read the words in a photo of a sign:  python app.py sign.png"""
import sys
from pathlib import Path

from google.cloud import vision


def read(client, data):
    """Returns the text and how sure Google is about each word it doubts."""
    answer = client.document_text_detection(image=vision.Image(content=data))
    if answer.error.message:  # This service puts some problems in the answer instead of raising an error.
        raise RuntimeError(answer.error.message)
    doubts = []
    for page in answer.full_text_annotation.pages:
        for block in page.blocks:
            for paragraph in block.paragraphs:
                for word in paragraph.words:
                    if word.confidence < 0.8:
                        doubts.append(("".join(symbol.text for symbol in word.symbols), round(word.confidence, 2)))
    return answer.full_text_annotation.text.strip(), doubts


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    text, doubts = read(vision.ImageAnnotatorClient(), Path(sys.argv[1]).read_bytes())
    print(text or "I can't see any words.")
    for word, sure in doubts:
        print(f"Check this one: {word} ({sure:.0%} sure)")
