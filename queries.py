"""SQL queries shared by the analysis script and the dashboard.

Engagement rate is defined as (likes + comments) per 100 views.
"""
import sqlite3

import pandas as pd

from config import DB_PATH

ENGAGEMENT = "(v.like_count + v.comment_count) * 100.0 / v.view_count"

# A comment counts as a "learning" comment if it contains any of these words.
LEARNING_KEYWORDS = ("learn", "understand", "explain", "thank", "helpful")

# Video types need at least this many comments to be included in the learning analysis.
MIN_COMMENTS = 20

LENGTH_LABELS = {
    1: "Up to 1 min",
    2: "1–3 min",
    3: "3–10 min",
    4: "10–20 min",
    5: "20–60 min",
    6: "Over 1 hr",
}


def length_bucket(seconds):
    """Python mirror of the SQL length buckets, used to verify the SQL result."""
    if seconds <= 60:
        return 1
    if seconds <= 180:
        return 2
    if seconds < 600:
        return 3
    if seconds < 1200:
        return 4
    if seconds < 3600:
        return 5
    return 6


def connect():
    """Open the database, building it from the raw CSV first if it does not exist yet."""
    if not DB_PATH.exists():
        import build_database
        build_database.main()
    return sqlite3.connect(DB_PATH)


def overview(conn):
    row = pd.read_sql(f"""
        SELECT COUNT(*)                     AS videos,
               SUM(v.view_count)            AS views,
               ROUND(AVG({ENGAGEMENT}), 2)  AS avg_engagement,
               (SELECT COUNT(*) FROM channels) AS channels,
               (SELECT COUNT(*) FROM comments) AS comments,
               (SELECT COUNT(*) FROM topics)   AS topics
        FROM videos v
    """, conn)
    return row.iloc[0].to_dict()


def engagement_by_topic(conn):
    return pd.read_sql(f"""
        SELECT t.topic_name,
               COUNT(*) AS videos,
               ROUND(AVG({ENGAGEMENT}), 2) AS avg_engagement
        FROM videos v
        JOIN video_topics vt ON v.video_id = vt.video_id
        JOIN topics t        ON vt.topic_id = t.topic_id
        GROUP BY t.topic_name
        ORDER BY avg_engagement DESC
    """, conn)


def engagement_by_content_type(conn):
    return pd.read_sql(f"""
        SELECT v.content_type,
               COUNT(*) AS videos,
               ROUND(AVG({ENGAGEMENT}), 2) AS avg_engagement
        FROM videos v
        JOIN video_topics vt ON v.video_id = vt.video_id
        GROUP BY v.content_type
        ORDER BY avg_engagement DESC
    """, conn)


def engagement_by_length(conn):
    result = pd.read_sql(f"""
        SELECT CASE
                 WHEN v.duration_sec <= 60   THEN 1
                 WHEN v.duration_sec <= 180  THEN 2
                 WHEN v.duration_sec < 600   THEN 3
                 WHEN v.duration_sec < 1200  THEN 4
                 WHEN v.duration_sec < 3600  THEN 5
                 ELSE                             6
               END AS bucket,
               COUNT(*) AS videos,
               ROUND(AVG({ENGAGEMENT}), 2) AS avg_engagement
        FROM videos v
        WHERE v.video_id IN (SELECT video_id FROM video_topics)
        GROUP BY bucket
        ORDER BY bucket
    """, conn)
    result.insert(0, "length_group", result.pop("bucket").map(LENGTH_LABELS))
    return result


def top_creators(conn):
    return pd.read_sql(f"""
        SELECT c.channel_name,
               COUNT(*) AS videos,
               ROUND(AVG(CASE WHEN v.description LIKE '%0:00%' THEN 100.0 ELSE 0 END), 0) AS pct_with_chapters,
               ROUND(AVG({ENGAGEMENT}), 2) AS avg_engagement
        FROM videos v
        JOIN channels c ON v.channel_id = c.channel_id
        WHERE c.is_top_creator = 1
        GROUP BY c.channel_name
        ORDER BY avg_engagement DESC
    """, conn)


def learning_comments(conn):
    matches = " OR ".join(f"lower(c.comment_text) LIKE '%{word}%'" for word in LEARNING_KEYWORDS)
    return pd.read_sql(f"""
        SELECT v.content_type,
               COUNT(*) AS comments,
               ROUND(AVG(CASE WHEN {matches} THEN 100.0 ELSE 0 END), 1) AS pct_learning_comments
        FROM comments c
        JOIN videos v ON c.video_id = v.video_id
        GROUP BY v.content_type
        HAVING COUNT(*) >= {MIN_COMMENTS}
        ORDER BY pct_learning_comments DESC
    """, conn)


def topics(conn):
    return pd.read_sql("SELECT topic_id, topic_name FROM topics ORDER BY topic_name", conn)


def video_topics(conn):
    return pd.read_sql("SELECT video_id, topic_id FROM video_topics", conn)


def video_catalog(conn):
    return pd.read_sql(f"""
        SELECT v.video_id,
               v.title,
               c.channel_name,
               v.duration_sec,
               v.view_count,
               v.like_count,
               v.comment_count,
               {ENGAGEMENT} AS engagement
        FROM videos v
        JOIN channels c ON v.channel_id = c.channel_id
        WHERE v.view_count > 0
    """, conn)
