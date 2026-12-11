"""Shared logic for the two dashboards (dashboard.py and streamlit_app.py).

Data loading, chart styling, key insights and the video explorer live here so both apps
show exactly the same content. The database itself is built by EAS503_Final_Project.ipynb.

Engagement rate = (likes + comments) per 100 views.
"""
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

DB_PATH = Path(__file__).resolve().parent / "data" / "youtube.db"

TITLE = "What Makes Tech Videos Succeed on YouTube?"
SUBTITLE = ("We studied which topics, formats, lengths and creators drive the most audience engagement on "
            "technical YouTube content, and which videos leave viewers saying they learned something.")
DATA_COLLECTED = "December 4, 2026"
TEAM = "Shruti Priya, Carson Pretnar, Peter Smokowski"
FORMULA_INTRO = ("Engagement rate measures how many viewers actively responded to a video, so a small channel "
                 "and a channel with millions of subscribers can be compared fairly.")

TABLE_ROWS = 10
MIN_VIEWS_FOR_RANKING = 10_000  # keeps tiny videos with inflated ratios out of the engagement ranking
RANK_OPTIONS = {"views": "Most viewed", "engagement": "Highest engagement"}

LEARNING_KEYWORDS = ("learn", "understand", "explain", "thank", "helpful")
MIN_COMMENTS = 20
LENGTH_LABELS = {1: "Up to 1 min", 2: "1–3 min", 3: "3–10 min", 4: "10–20 min", 5: "20–60 min", 6: "Over 1 hr"}


# ---------------------------------------------------------------- queries

ENGAGEMENT = "(v.like_count + v.comment_count) * 100.0 / v.view_count"
_LEARNING_MATCH = " OR ".join(f"lower(c.comment_text) LIKE '%{word}%'" for word in LEARNING_KEYWORDS)

SQL = {
    "overview": f"""
        SELECT COUNT(*) AS videos, SUM(v.view_count) AS views, ROUND(AVG({ENGAGEMENT}), 2) AS avg_engagement,
               (SELECT COUNT(*) FROM channels) AS channels,
               (SELECT COUNT(*) FROM comments) AS comments,
               (SELECT COUNT(*) FROM topics)   AS topics
        FROM videos v""",
    "topics": f"""
        SELECT t.topic_name, COUNT(*) AS videos, ROUND(AVG({ENGAGEMENT}), 2) AS avg_engagement
        FROM videos v
        JOIN video_topics vt ON v.video_id = vt.video_id
        JOIN topics t        ON vt.topic_id = t.topic_id
        GROUP BY t.topic_name""",
    "types": f"""
        SELECT v.content_type, COUNT(*) AS videos, ROUND(AVG({ENGAGEMENT}), 2) AS avg_engagement
        FROM videos v
        JOIN video_topics vt ON v.video_id = vt.video_id
        GROUP BY v.content_type""",
    "length": f"""
        SELECT CASE WHEN v.duration_sec <= 60 THEN 1 WHEN v.duration_sec <= 180 THEN 2
                    WHEN v.duration_sec < 600 THEN 3 WHEN v.duration_sec < 1200 THEN 4
                    WHEN v.duration_sec < 3600 THEN 5 ELSE 6 END AS bucket,
               COUNT(*) AS videos, ROUND(AVG({ENGAGEMENT}), 2) AS avg_engagement
        FROM videos v
        WHERE v.video_id IN (SELECT video_id FROM video_topics)
        GROUP BY bucket ORDER BY bucket""",
    "creators": f"""
        SELECT c.channel_name, COUNT(*) AS videos,
               ROUND(AVG(CASE WHEN v.description LIKE '%0:00%' THEN 100.0 ELSE 0 END), 0) AS pct_with_chapters,
               ROUND(AVG({ENGAGEMENT}), 2) AS avg_engagement
        FROM videos v
        JOIN channels c ON v.channel_id = c.channel_id
        WHERE c.is_top_creator = 1
        GROUP BY c.channel_name""",
    "learning": f"""
        SELECT v.content_type, COUNT(*) AS comments,
               ROUND(AVG(CASE WHEN {_LEARNING_MATCH} THEN 100.0 ELSE 0 END), 1) AS pct_learning_comments
        FROM comments c
        JOIN videos v ON c.video_id = v.video_id
        GROUP BY v.content_type
        HAVING COUNT(*) >= {MIN_COMMENTS}""",
    "topic_list": "SELECT topic_id, topic_name FROM topics ORDER BY topic_name",
    "video_topics": "SELECT video_id, topic_id FROM video_topics",
    "catalog": f"""
        SELECT v.video_id, v.title, c.channel_name, v.duration_sec, v.view_count,
               v.like_count, v.comment_count, {ENGAGEMENT} AS engagement
        FROM videos v
        JOIN channels c ON v.channel_id = c.channel_id
        WHERE v.view_count > 0""",
}


def load_data():
    if not DB_PATH.exists():
        raise SystemExit(f"Database not found at {DB_PATH}. Run EAS503_Final_Project.ipynb to build it.")
    with closing(sqlite3.connect(DB_PATH)) as conn:
        data = {name: pd.read_sql(query, conn) for name, query in SQL.items()}
    data["overview"] = data["overview"].iloc[0].to_dict()
    data["length"].insert(0, "length_group", data["length"].pop("bucket").map(LENGTH_LABELS))
    return data


# ---------------------------------------------------------------- formatting

def compact(number):
    for threshold, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if number >= threshold:
            return f"{number / threshold:.1f}{suffix}"
    return f"{number:,.0f}"


def duration(seconds):
    hours, rest = divmod(int(seconds), 3600)
    minutes, secs = divmod(rest, 60)
    return f"{hours}:{minutes:02d}:{secs:02d}" if hours else f"{minutes}:{secs:02d}"


def youtube_url(video_id):
    return f"https://www.youtube.com/watch?v={video_id}"


def _ranked(df, column):
    return df.sort_values(column, ascending=False)


# ---------------------------------------------------------------- chart style

FONT = 'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
ACCENT, MUTED = "#2a78d6", "#c4d6ee"
TEXT, TEXT_SECONDARY = "#1b1f24", "#5b6270"
GRID, BASELINE = "#eceef1", "#cfd4da"


def bar_chart(df, category, value, value_title, *, horizontal=True, suffix="%",
              value_format=".2f", hover_fields=(), title=None, height=None):
    """Single-series bar chart with the leading bar highlighted.

    Horizontal charts are sorted so the largest value sits at the top;
    vertical charts keep the row order of `df` (useful for ordered buckets).
    hover_fields: (label, column, d3-format) tuples added to the tooltip.
    """
    data = df.sort_values(value) if horizontal else df
    values = data[value]
    hover = [f"<b>%{{{'y' if horizontal else 'x'}}}</b>",
             f"{value_title}: %{{{'x' if horizontal else 'y'}:{value_format}}}{suffix}"]
    hover += [f"{label}: %{{customdata[{i}]{fmt}}}" for i, (label, _, fmt) in enumerate(hover_fields)]

    fig = go.Figure(go.Bar(
        x=values if horizontal else data[category],
        y=data[category] if horizontal else values,
        orientation="h" if horizontal else "v",
        marker=dict(color=[ACCENT if v == values.max() else MUTED for v in values], line=dict(width=0)),
        text=[f"{v:{value_format}}{suffix}" for v in values],
        textposition="outside",
        textfont=dict(color=TEXT_SECONDARY, size=12),
        cliponaxis=False,
        customdata=data[[column for _, column, _ in hover_fields]].to_numpy() if hover_fields else None,
        hovertemplate="<br>".join(hover) + "<extra></extra>",
    ))

    value_axis = dict(
        title=dict(text=value_title, font=dict(size=12, color=TEXT_SECONDARY)),
        range=[0, values.max() * 1.18], ticksuffix=suffix, showgrid=True, gridcolor=GRID,
        zeroline=False, tickfont=dict(color=TEXT_SECONDARY, size=11), fixedrange=True,
    )
    category_axis = dict(showgrid=False, showline=True, linecolor=BASELINE, ticks="",
                         tickfont=dict(color=TEXT, size=12), automargin=True, fixedrange=True)
    fig.update_layout(
        template="plotly_white",
        height=height or (36 * len(data) + 72 if horizontal else 340),
        margin=dict(l=8, r=16, t=64 if title else 8, b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=TEXT),
        bargap=0.42, barcornerradius=4, showlegend=False,
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(family=FONT, size=13, color=TEXT)),
        xaxis=value_axis if horizontal else category_axis,
        yaxis=category_axis if horizontal else value_axis,
    )
    if title:
        fig.update_layout(title=dict(text=title, x=0, xanchor="left", font=dict(size=18)))
    return fig


# ---------------------------------------------------------------- page content

def stats(data):
    overview = data["overview"]
    return [
        (f"{overview['videos']:,.0f}", "Videos analyzed"),
        (f"{overview['channels']:,.0f}", "Channels"),
        (compact(overview["views"]), "Total views"),
        (f"{overview['comments']:,.0f}", "Comments read"),
        (f"{overview['avg_engagement']:.2f}%", "Avg. engagement rate"),
    ]


def highlights(data):
    """(label, value, detail, section anchor) for the 'at a glance' cards."""
    topic = _ranked(data["topics"], "avg_engagement").iloc[0]
    kind = _ranked(data["types"], "avg_engagement").iloc[0]
    length = _ranked(data["length"], "avg_engagement").iloc[0]
    learning = _ranked(data["learning"], "pct_learning_comments").iloc[0]
    return [
        ("Top topic", topic.topic_name, f"{topic.avg_engagement:.2f}% engagement", "topics"),
        ("Top format", kind.content_type, f"{kind.avg_engagement:.2f}% engagement", "format"),
        ("Best length", length.length_group, f"{length.avg_engagement:.2f}% engagement", "length"),
        ("Most educational", learning.content_type,
         f"{learning.pct_learning_comments:.1f}% learning comments", "audience"),
    ]


def chart_sections(data):
    """One dict per research question. `insight` is (bold lead, remaining sentence)."""
    topics, types, length = data["topics"], data["types"], data["length"]
    creators, learning = data["creators"], data["learning"]

    t_top, t_low = _ranked(topics, "avg_engagement").iloc[[0, -1]].itertuples()
    k_top, k_next = _ranked(types, "avg_engagement").iloc[:2].itertuples()
    l_top, l_low = _ranked(length, "avg_engagement").iloc[[0, -1]].itertuples()
    c_top, c_low = _ranked(creators, "avg_engagement").iloc[[0, -1]].itertuples()
    e_top, e_low = _ranked(learning, "pct_learning_comments").iloc[[0, -1]].itertuples()

    return [
        {
            "anchor": "topics", "number": "01", "tag": "Topics",
            "question": "Which topics earn the most engagement?",
            "subtitle": "Average engagement rate of videos found under each topic search",
            "figure": bar_chart(topics, "topic_name", "avg_engagement", "Engagement rate",
                                hover_fields=[("Videos", "videos", "")]),
            "insight": (t_top.topic_name, f" leads at {t_top.avg_engagement:.2f}%, "
                        f"{t_top.avg_engagement / t_low.avg_engagement:.1f}× the rate for "
                        f"{t_low.topic_name} ({t_low.avg_engagement:.2f}%)."),
        },
        {
            "anchor": "format", "number": "02", "tag": "Format",
            "question": "Which kind of video works best?",
            "subtitle": "Average engagement rate by video type, classified from the title",
            "figure": bar_chart(types, "content_type", "avg_engagement", "Engagement rate",
                                hover_fields=[("Videos", "videos", "")]),
            "insight": (k_top.content_type, f" videos lead at {k_top.avg_engagement:.2f}%, "
                        f"ahead of {k_next.content_type} at {k_next.avg_engagement:.2f}%."),
        },
        {
            "anchor": "length", "number": "03", "tag": "Length",
            "question": "Do Shorts or long-form videos engage more?",
            "subtitle": "Average engagement rate by video length",
            "figure": bar_chart(length, "length_group", "avg_engagement", "Engagement rate",
                                horizontal=False, hover_fields=[("Videos", "videos", "")]),
            "insight": (l_top.length_group, f" videos engage best at {l_top.avg_engagement:.2f}%; "
                        f"{l_low.length_group} videos engage least at {l_low.avg_engagement:.2f}%."),
        },
        {
            "anchor": "creators", "number": "04", "tag": "Leading creators",
            "question": "How do the five leading creators compare?",
            "subtitle": "Average engagement rate across each creator's latest uploads (up to 25)",
            "figure": bar_chart(creators, "channel_name", "avg_engagement", "Engagement rate",
                                hover_fields=[("Videos", "videos", ""),
                                              ("With chapters", "pct_with_chapters", ":.0f")]),
            "insight": (c_top.channel_name, f" leads at {c_top.avg_engagement:.2f}% and adds chapters to "
                        f"{c_top.pct_with_chapters:.0f}% of its videos; {c_low.channel_name} trails at "
                        f"{c_low.avg_engagement:.2f}%."),
        },
        {
            "anchor": "audience", "number": "05", "tag": "Audience",
            "question": "Which videos make viewers say they learned something?",
            "subtitle": "Share of top comments that mention learning, understanding or thanks",
            "figure": bar_chart(learning, "content_type", "pct_learning_comments", "Learning comments",
                                value_format=".1f", hover_fields=[("Comments", "comments", "")]),
            "insight": (f"{e_top.pct_learning_comments:.1f}%", f" of comments on {e_top.content_type} videos "
                        f"mention learning, {e_top.pct_learning_comments / e_low.pct_learning_comments:.1f}× "
                        f"the rate for {e_low.content_type} ({e_low.pct_learning_comments:.1f}%)."),
        },
    ]


def data_notes():
    return [
        ("Source", f"YouTube Data API v3, collected {DATA_COLLECTED}."),
        ("Sample", "Eight topic searches (the 25 most-viewed videos and 12 Shorts each) plus the 25 latest "
                   "uploads from five leading creators."),
        ("Video type", "Assigned from keywords in each title, e.g. “interview” or “roadmap” → Career & Interview."),
        ("Learning comments", f"Top comments containing: {', '.join(LEARNING_KEYWORDS)}. "
                              f"Video types with at least {MIN_COMMENTS} comments."),
        ("Storage", "Normalized SQLite database (7 tables, 3NF). Every SQL result is cross-checked in pandas."),
    ]


def method_notes(data):
    overview = data["overview"]
    return [
        "Each chart shows the average of the individual video rates within a group.",
        "A video found under two topic searches counts toward both topics.",
        f"Across all {overview['videos']:,.0f} videos the average rate is {overview['avg_engagement']:.2f}%: "
        "roughly 2 likes or comments for every 100 views.",
    ]


# ---------------------------------------------------------------- video explorer

def topic_options(data):
    """Ordered {value: label} for the topic filter; "all" first."""
    options = {"all": "All topics"}
    options.update({row.topic_id: row.topic_name for row in data["topic_list"].itertuples()})
    return options


def explore_videos(data, topic_id="all", rank_by="views"):
    """Return (top videos DataFrame, explanatory note) for the explorer table."""
    videos = data["catalog"]
    if topic_id != "all":
        members = data["video_topics"].loc[data["video_topics"]["topic_id"] == topic_id, "video_id"]
        videos = videos[videos["video_id"].isin(members)]

    if rank_by == "engagement":
        videos = videos[videos["view_count"] >= MIN_VIEWS_FOR_RANKING].sort_values("engagement", ascending=False)
        note = f"Ranked by engagement rate. Videos with fewer than {MIN_VIEWS_FOR_RANKING:,} views are excluded."
    else:
        videos = videos.sort_values("view_count", ascending=False)
        note = "Ranked by total views."
    return videos.head(TABLE_ROWS).reset_index(drop=True), note


def worked_example(videos):
    """Numbers for the formula example, using the highest-ranked video that shows its like count."""
    shown = videos[videos["like_count"] > 0]
    if shown.empty:
        return None
    row = shown.iloc[0]
    return {
        "rank": int(shown.index[0]) + 1,
        "title": row.title,
        "math": f"({row.like_count:,.0f} likes + {row.comment_count:,.0f} comments) ÷ "
                f"{row.view_count:,.0f} views × 100 = ",
        "result": f"{row.engagement:.2f}%",
    }
