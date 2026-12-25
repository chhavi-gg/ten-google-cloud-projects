"""A small pretend Google Cloud that lives in memory. It has only the parts these projects use."""
from pathlib import Path
from types import SimpleNamespace

from google.api_core.exceptions import AlreadyExists, NotFound


class Blob:
    """Acts like a Blob from google-cloud-storage."""
    def __init__(self, bucket, name, generation=None):
        self.bucket, self.name, self.generation = bucket, name, generation

    def upload_from_filename(self, filename):
        self.bucket.keep(self.name, Path(filename).read_bytes())


class Bucket:
    """Acts like a Bucket that keeps old versions."""
    def __init__(self):
        self.files, self.clock, self.client = [], 1000, self

    def keep(self, name, data):
        self.clock += 1
        self.files.append((name, self.clock, data))

    def blob(self, blob_name, generation=None):
        return Blob(self, blob_name, generation)

    def list_blobs(self, bucket, prefix=None, versions=None):
        return [Blob(self, name, number) for name, number, _ in self.files if name.startswith(prefix or "")]

    def copy_blob(self, blob, destination_bucket, new_name=None, source_generation=None):
        self.keep(new_name, next(data for name, number, data in self.files if (name, number) == (blob.name, source_generation)))


class Document:
    """Acts like a DocumentReference from google-cloud-firestore."""
    def __init__(self, store, path):
        self.store, self.path, self.id = store, path, path.split("/")[-1]

    def collection(self, collection_id):
        return Collection(self.store, f"{self.path}/{collection_id}")

    def get(self, transaction=None):
        data = self.store.data.get(self.path)
        return SimpleNamespace(id=self.id, exists=data is not None, to_dict=lambda: data and dict(data), get=lambda field: (data or {}).get(field))

    def set(self, document_data, merge=False):
        old = self.store.data.get(self.path, {}) if merge else {}
        new = {field: old.get(field, 0) + value.value if type(value).__name__ == "Increment" else value for field, value in document_data.items()}
        self.store.data[self.path] = {**old, **new}

    def create(self, document_data):
        if self.path in self.store.data:
            raise AlreadyExists("The document is already there")
        self.set(document_data)

    def update(self, field_updates):
        if self.path not in self.store.data:
            raise NotFound("No such document")
        self.set(field_updates, merge=True)


class Collection:
    """Acts like a CollectionReference, with the few questions these projects ask."""
    def __init__(self, store, path, steps=()):
        self.store, self.path, self.steps = store, path, steps

    def document(self, document_id):
        return Document(self.store, f"{self.path}/{document_id}")

    def then(self, step):
        return Collection(self.store, self.path, (*self.steps, step))

    def where(self, *, filter):
        assert filter.op_string == "==", "This pretend database can only look for equal values"
        return self.then(lambda rows: [row for row in rows if row.get(filter.field_path) == filter.value])

    def order_by(self, field_path, direction="ASCENDING"):
        return self.then(lambda rows: sorted(rows, key=lambda row: row.get(field_path), reverse=direction == "DESCENDING"))

    def limit(self, count):
        return self.then(lambda rows: rows[:count])

    def stream(self):
        depth = self.path.count("/") + 1
        rows = [Document(self.store, path).get() for path in sorted(self.store.data) if path.startswith(self.path + "/") and path.count("/") == depth]
        for step in self.steps:
            rows = step(rows)
        return iter(rows)


class Transaction:
    """Keeps the changes to one side, and makes them all at the end."""
    _read_only, _max_attempts, _id = False, 1, b"practice"

    def _clean_up(self):
        self.changes = []

    def _begin(self, retry_id=None):
        self.changes = []

    def _commit(self):
        for document, data, merge in self.changes:
            document.set(data, merge)

    def _rollback(self):
        self.changes = []

    def set(self, reference, document_data, merge=False):
        self.changes.append((reference, document_data, merge))


class Store:
    """Acts like a Firestore Client."""
    def __init__(self):
        self.data = {}

    def collection(self, name):
        return Collection(self, name)

    def transaction(self):
        return Transaction()


class Sender:
    """Acts like a Pub/Sub PublisherClient."""
    def __init__(self):
        self.sent = []

    def topic_path(self, project, topic):
        return f"projects/{project}/topics/{topic}"

    def publish(self, topic, data):
        self.sent.append((topic, data))
        return SimpleNamespace(result=lambda timeout=None: str(len(self.sent)))


class Warehouse:
    """Acts like a BigQuery Client. It gives back the rows you hand it."""
    def __init__(self, size, rows):
        self.size, self.rows, self.jobs = size, rows, []

    def query(self, query, job_config=None):
        self.jobs.append(job_config)
        return SimpleNamespace(total_bytes_processed=self.size, result=lambda: self.rows)


class Model:
    """Stands in for Gemini. Its replies are written in try_projects.py, in the shape of real ones."""
    def __init__(self, *replies):
        self.replies, self.seen = list(replies), []
        self.models = SimpleNamespace(generate_content=self.generate_content)

    def generate_content(self, *, model, contents, config=None):
        from google.genai import types
        self.seen.append({"contents": list(contents) if isinstance(contents, list) else contents, "config": config})
        reply = self.replies.pop(0)
        part = types.Part(text=reply) if isinstance(reply, str) else types.Part(function_call=types.FunctionCall(id=f"call-{len(self.seen)}", name=reply[0], args=reply[1]))
        return types.GenerateContentResponse(candidates=[types.Candidate(content=types.Content(role="model", parts=[part]))])
