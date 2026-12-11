"""Print the row count and a short preview of every table in the database."""
import sys
from contextlib import closing

import pandas as pd

import queries

TABLES = ["channels", "videos", "topics", "video_topics", "hashtags", "video_hashtags", "comments"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # video titles contain emoji
    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 20)
    pd.set_option("display.max_colwidth", 30)

    with closing(queries.connect()) as conn:
        for table in TABLES:
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print("=" * 60)
            print(f"{table}: {count} rows")
            print(pd.read_sql(f"SELECT * FROM {table} LIMIT 3", conn))


if __name__ == "__main__":
    main()
