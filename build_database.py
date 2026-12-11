"""Normalize the raw CSV into a seven-table SQLite database (3NF) at data/youtube.db."""
import re
import sqlite3
from contextlib import closing

import pandas as pd

from config import DB_PATH, RAW_CSV

SCHEMA = """
DROP TABLE IF EXISTS video_hashtags;
DROP TABLE IF EXISTS hashtags;
DROP TABLE IF EXISTS comments;
DROP TABLE IF EXISTS video_topics;
DROP TABLE IF EXISTS topics;
DROP TABLE IF EXISTS videos;
DROP TABLE IF EXISTS channels;

CREATE TABLE channels (
    channel_id     TEXT PRIMARY KEY,
    channel_name   TEXT,
    subscribers    INTEGER,
    is_top_creator INTEGER
);
CREATE TABLE videos (
    video_id      TEXT PRIMARY KEY,
    channel_id    TEXT REFERENCES channels(channel_id),
    title         TEXT,
    description   TEXT,
    published_at  TEXT,
    duration_sec  INTEGER,
    content_type  TEXT,
    view_count    INTEGER,
    like_count    INTEGER,
    comment_count INTEGER
);
CREATE TABLE topics (
    topic_id   INTEGER PRIMARY KEY,
    topic_name TEXT
);
CREATE TABLE video_topics (
    video_id TEXT REFERENCES videos(video_id),
    topic_id INTEGER REFERENCES topics(topic_id),
    PRIMARY KEY (video_id, topic_id)
);
CREATE TABLE hashtags (
    hashtag_id INTEGER PRIMARY KEY,
    tag        TEXT
);
CREATE TABLE video_hashtags (
    video_id   TEXT REFERENCES videos(video_id),
    hashtag_id INTEGER REFERENCES hashtags(hashtag_id),
    PRIMARY KEY (video_id, hashtag_id)
);
CREATE TABLE comments (
    comment_id   INTEGER PRIMARY KEY,
    video_id     TEXT REFERENCES videos(video_id),
    comment_text TEXT
);
"""

# Checked in order; the first matching pattern decides the label.
CONTENT_TYPE_PATTERNS = [
    ("Career & Interview", r"interview|roadmap|career|salary|job|resume|internship|placement"),
    ("Project / Build", r"build|from scratch|project|implement|end to end|portfolio"),
    ("Tools & Comparison", r" vs |versus|review|comparison"),
    ("Tutorial / Course", r"tutorial|course|step by step|beginner|lecture|learn|guide|one shot|full"),
    ("Concept Explainer", r"explain|intuition|how does|what is|what are|why|introduction|clearly"),
    ("News & Opinion", r"news|announced|released|launch|update|future of|will replace"),
]


def to_seconds(hms):
    """Convert "01:02:03" to 3723."""
    hours, minutes, seconds = (int(part) for part in str(hms).split(":"))
    return hours * 3600 + minutes * 60 + seconds


def content_type(title):
    lowered = title.lower()
    for label, pattern in CONTENT_TYPE_PATTERNS:
        if re.search(pattern, lowered):
            return label
    return "Other"


def split_column(df, column, separator, value_name):
    """Explode a delimited text column into one (video_id, value) row per item."""
    rows = [
        [video_id, item.strip()]
        for video_id, cell in zip(df["video_id"], df[column])
        for item in cell.split(separator)
        if item.strip()
    ]
    return pd.DataFrame(rows, columns=["video_id", value_name])


def main():
    raw = pd.read_csv(RAW_CSV)
    raw["hashtags"] = raw["hashtags"].fillna("")
    raw["top_comments"] = raw["top_comments"].fillna("")
    unique_videos = raw.drop_duplicates("video_id")

    with closing(sqlite3.connect(DB_PATH)) as conn:
        conn.executescript(SCHEMA)

        # channels: one row per channel (keep the top-creator flag if any row has it)
        channels = (raw.sort_values("is_top_creator", ascending=False)
                       .drop_duplicates("channel_id")
                       [["channel_id", "channel_name", "channel_subscribers", "is_top_creator"]]
                       .rename(columns={"channel_subscribers": "subscribers"}))
        channels.to_sql("channels", conn, if_exists="append", index=False)

        # videos: one row per video
        videos = unique_videos.copy()
        videos["duration_sec"] = videos["duration"].apply(to_seconds)
        videos["content_type"] = videos["title"].apply(content_type)
        videos = videos[["video_id", "channel_id", "title", "description", "published_at",
                         "duration_sec", "content_type", "view_count", "like_count", "comment_count"]]
        videos.to_sql("videos", conn, if_exists="append", index=False)

        # topics and the video_topics link table
        names = sorted(raw["sub_topic"].dropna().unique())
        topics = pd.DataFrame({"topic_id": range(1, len(names) + 1), "topic_name": names})
        topics.to_sql("topics", conn, if_exists="append", index=False)

        video_topics = (raw.dropna(subset=["sub_topic"])[["video_id", "sub_topic"]]
                           .drop_duplicates()
                           .merge(topics, left_on="sub_topic", right_on="topic_name"))
        video_topics[["video_id", "topic_id"]].to_sql("video_topics", conn, if_exists="append", index=False)

        # hashtags and the video_hashtags link table
        tags = split_column(unique_videos, "hashtags", ",", "tag")
        tags["tag"] = tags["tag"].str.lower()
        tags = tags.drop_duplicates()

        hashtags = pd.DataFrame({"tag": sorted(tags["tag"].unique())})
        hashtags["hashtag_id"] = range(1, len(hashtags) + 1)
        hashtags.to_sql("hashtags", conn, if_exists="append", index=False)

        tags = tags.merge(hashtags, on="tag")
        tags[["video_id", "hashtag_id"]].to_sql("video_hashtags", conn, if_exists="append", index=False)

        # comments: one row per comment
        comments = split_column(unique_videos, "top_comments", " ||| ", "comment_text")
        comments.to_sql("comments", conn, if_exists="append", index=False)

        conn.commit()

    print(f"Database saved to {DB_PATH}")


if __name__ == "__main__":
    main()
