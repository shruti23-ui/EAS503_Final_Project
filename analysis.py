"""Answer the five research questions in SQL, verify every result with pandas,
and export one interactive chart per question to charts/.
"""
import sys
from contextlib import closing

import pandas as pd

import figures
import queries
from config import CHARTS_DIR


def matches(sql_values, pandas_values):
    """True when SQL and pandas produce the same set of values (to 2 decimals)."""
    return sorted(sql_values.round(2)) == sorted(pandas_values.round(2))


def report(title, result, verified):
    print(f"\n{title}")
    print(result.to_string(index=False))
    print("Verified with pandas:", "yes" if verified else "NO - results differ")


def load_tables(conn):
    tables = {name: pd.read_sql(f"SELECT * FROM {name}", conn)
              for name in ["videos", "channels", "topics", "video_topics", "comments"]}
    videos = tables["videos"]
    videos["engagement"] = (videos["like_count"] + videos["comment_count"]) * 100.0 / videos["view_count"]
    return tables


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    CHARTS_DIR.mkdir(exist_ok=True)

    with closing(queries.connect()) as conn:
        t = load_tables(conn)
        videos, video_topics = t["videos"], t["video_topics"]
        topic_videos = videos.merge(video_topics, on="video_id")

        # Q1: Which topics earn the most engagement?
        q1 = queries.engagement_by_topic(conn)
        check = topic_videos.merge(t["topics"], on="topic_id").groupby("topic_name")["engagement"].mean()
        report("Q1: Engagement rate by topic", q1, matches(q1["avg_engagement"], check))
        figures.bar_chart(q1, "topic_name", "avg_engagement", "Engagement rate",
                          title="Engagement rate by topic").write_html(CHARTS_DIR / "q1_topics.html")

        # Q2: Which type of video works best?
        q2 = queries.engagement_by_content_type(conn)
        check = topic_videos.groupby("content_type")["engagement"].mean()
        report("Q2: Engagement rate by video type", q2, matches(q2["avg_engagement"], check))
        figures.bar_chart(q2, "content_type", "avg_engagement", "Engagement rate",
                          title="Engagement rate by video type").write_html(CHARTS_DIR / "q2_video_types.html")

        # Q3: Do Shorts or long-form videos engage more?
        q3 = queries.engagement_by_length(conn)
        in_topics = videos[videos["video_id"].isin(video_topics["video_id"])]
        check = in_topics.groupby(in_topics["duration_sec"].apply(queries.length_bucket))["engagement"].mean()
        report("Q3: Engagement rate by video length", q3, matches(q3["avg_engagement"], check))
        figures.bar_chart(q3, "length_group", "avg_engagement", "Engagement rate", horizontal=False,
                          title="Engagement rate by video length").write_html(CHARTS_DIR / "q3_length.html")

        # Q4: How do the five leading creators compare?
        q4 = queries.top_creators(conn)
        creator_videos = videos.merge(t["channels"], on="channel_id").query("is_top_creator == 1")
        check = creator_videos.groupby("channel_name")["engagement"].mean()
        report("Q4: Leading creators", q4, matches(q4["avg_engagement"], check))
        figures.bar_chart(q4, "channel_name", "avg_engagement", "Engagement rate",
                          title="Engagement rate of the five leading creators").write_html(
            CHARTS_DIR / "q4_top_channels.html")

        # Q5: Which video types make viewers say they learned something?
        q5 = queries.learning_comments(conn)
        comments = t["comments"].merge(videos, on="video_id")
        pattern = "|".join(queries.LEARNING_KEYWORDS)
        comments["learning"] = comments["comment_text"].str.lower().str.contains(pattern) * 100.0
        comments = comments.groupby("content_type").filter(lambda g: len(g) >= queries.MIN_COMMENTS)
        check = comments.groupby("content_type")["learning"].mean().round(1)
        report("Q5: Share of comments that mention learning", q5, matches(q5["pct_learning_comments"], check))
        figures.bar_chart(q5, "content_type", "pct_learning_comments", "Learning comments", value_format=".1f",
                          title="Share of comments that mention learning").write_html(CHARTS_DIR / "q5_learning.html")

    print(f"\nCharts saved to {CHARTS_DIR}")


if __name__ == "__main__":
    main()
