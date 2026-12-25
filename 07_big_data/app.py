"""Ask a big table a question, and never pay more than you allow:  python app.py moon"""
import sys

from google.cloud import bigquery

LIMIT = 50_000_000  # 50 MB. BigQuery charges by how much it reads, not by how much it returns.
QUESTION = """
    SELECT corpus AS play, SUM(word_count) AS times
    FROM `bigquery-public-data.samples.shakespeare`
    WHERE LOWER(word) = @word
    GROUP BY play ORDER BY times DESC LIMIT 3
"""


def ask(client, word):
    # @word keeps the question and the answer apart, so nobody can type SQL into it.
    values = [bigquery.ScalarQueryParameter("word", "STRING", word.lower())]
    check = client.query(QUESTION, job_config=bigquery.QueryJobConfig(query_parameters=values, dry_run=True, use_query_cache=False))  # Free. It only measures.
    if check.total_bytes_processed > LIMIT:
        raise SystemExit(f"This would read {check.total_bytes_processed / 1e6:,.0f} MB. Your limit is {LIMIT / 1e6:,.0f} MB.")
    job = client.query(QUESTION, job_config=bigquery.QueryJobConfig(query_parameters=values, maximum_bytes_billed=LIMIT))  # And a hard stop, in case.
    return check.total_bytes_processed, [(row["play"], row["times"]) for row in job.result()]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    read, rows = ask(bigquery.Client(), sys.argv[1])
    print(f"Reads {read / 1e6:,.0f} MB")
    for play, times in rows:
        print(f"{play}: {times} times")
