"""Keep files with their old versions:  python app.py save plan.txt YOUR-BUCKET, or versions, or back"""
import sys
from pathlib import Path

from google.cloud import storage


def make_bucket(client, name, location="asia-south1"):
    """Run once. Old versions are kept for 30 days, then deleted, so they don't cost money forever."""
    bucket = client.bucket(name)
    bucket.versioning_enabled = True
    bucket.iam_configuration.uniform_bucket_level_access_enabled = True
    bucket.iam_configuration.public_access_prevention = "enforced"  # Nobody can make this public by mistake.
    bucket.add_lifecycle_delete_rule(days_since_noncurrent_time=30)
    return client.create_bucket(bucket, location=location)


def save(bucket, path):
    bucket.blob(Path(path).name).upload_from_filename(str(path))


def versions(bucket, name):
    """Newest first. A generation is Google's number for one version of a file."""
    found = [blob for blob in bucket.client.list_blobs(bucket, prefix=name, versions=True) if blob.name == name]
    return sorted((blob.generation for blob in found), reverse=True)


def back(bucket, name):
    """Makes the version before this one the newest again. Nothing is lost, so you can undo the undo."""
    found = versions(bucket, name)
    if len(found) < 2:
        raise SystemExit("There's no older version")
    old = bucket.blob(name, generation=found[1])
    return bucket.copy_blob(old, bucket, name, source_generation=found[1])


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] not in ("save", "versions", "back"):
        sys.exit(__doc__)
    job, path, name = sys.argv[1:]
    client = storage.Client()  # Uses your "gcloud auth application-default login".
    bucket = client.lookup_bucket(name) or make_bucket(client, name)
    result = {"save": save, "versions": versions, "back": back}[job](bucket, path if job == "save" else Path(path).name)
    print(*result, sep="\n") if job == "versions" else print("Done")
