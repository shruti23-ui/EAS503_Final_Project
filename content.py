"""Dashboard content shared by the Dash app (dashboard.py) and the Streamlit app (streamlit_app.py).

Everything here is framework-neutral: data loading, number formatting, chart definitions,
key insights and the video explorer logic. Each app only decides how to render it.
"""
from contextlib import closing

import figures
import queries

TITLE = "What Makes Tech Videos Succeed on YouTube?"
SUBTITLE = ("We studied which topics, formats, lengths and creators drive the most audience engagement on "
            "technical YouTube content, and which videos leave viewers saying they learned something.")
DATA_COLLECTED = "December 4, 2026"
TEAM = "Shruti Priya, Carson Pretnar, Peter Smokowski"

TABLE_ROWS = 10
MIN_VIEWS_FOR_RANKING = 10_000  # keeps tiny videos with inflated ratios out of the engagement ranking
RANK_OPTIONS = {"views": "Most viewed", "engagement": "Highest engagement"}

FORMULA_INTRO = ("Engagement rate measures how many viewers actively responded to a video, so a small channel "
                 "and a channel with millions of subscribers can be compared fairly.")


# ---------------------------------------------------------------- data

def load_data():
    with closing(queries.connect()) as conn:
        return {
            "overview": queries.overview(conn),
            "topics": queries.engagement_by_topic(conn),
            "types": queries.engagement_by_content_type(conn),
            "length": queries.engagement_by_length(conn),
            "creators": queries.top_creators(conn),
            "learning": queries.learning_comments(conn),
            "topic_list": queries.topics(conn),
            "video_topics": queries.video_topics(conn),
            "catalog": queries.video_catalog(conn),
        }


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


def _ranked(df, column):
    return df.sort_values(column, ascending=False)


# ---------------------------------------------------------------- headline content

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


# ---------------------------------------------------------------- chart sections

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
            "figure": figures.bar_chart(topics, "topic_name", "avg_engagement", "Engagement rate",
                                        hover_fields=[("Videos", "videos", "")]),
            "insight": (t_top.topic_name, f" leads at {t_top.avg_engagement:.2f}%, "
                        f"{t_top.avg_engagement / t_low.avg_engagement:.1f}× the rate for "
                        f"{t_low.topic_name} ({t_low.avg_engagement:.2f}%)."),
        },
        {
            "anchor": "format", "number": "02", "tag": "Format",
            "question": "Which kind of video works best?",
            "subtitle": "Average engagement rate by video type, classified from the title",
            "figure": figures.bar_chart(types, "content_type", "avg_engagement", "Engagement rate",
                                        hover_fields=[("Videos", "videos", "")]),
            "insight": (k_top.content_type, f" videos lead at {k_top.avg_engagement:.2f}%, "
                        f"ahead of {k_next.content_type} at {k_next.avg_engagement:.2f}%."),
        },
        {
            "anchor": "length", "number": "03", "tag": "Length",
            "question": "Do Shorts or long-form videos engage more?",
            "subtitle": "Average engagement rate by video length",
            "figure": figures.bar_chart(length, "length_group", "avg_engagement", "Engagement rate",
                                        horizontal=False, hover_fields=[("Videos", "videos", "")]),
            "insight": (l_top.length_group, f" videos engage best at {l_top.avg_engagement:.2f}%; "
                        f"{l_low.length_group} videos engage least at {l_low.avg_engagement:.2f}%."),
        },
        {
            "anchor": "creators", "number": "04", "tag": "Leading creators",
            "question": "How do the five leading creators compare?",
            "subtitle": "Average engagement rate across each creator's latest uploads (up to 25)",
            "figure": figures.bar_chart(creators, "channel_name", "avg_engagement", "Engagement rate",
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
            "figure": figures.bar_chart(learning, "content_type", "pct_learning_comments", "Learning comments",
                                        value_format=".1f", hover_fields=[("Comments", "comments", "")]),
            "insight": (f"{e_top.pct_learning_comments:.1f}%", f" of comments on {e_top.content_type} videos "
                        f"mention learning, {e_top.pct_learning_comments / e_low.pct_learning_comments:.1f}× "
                        f"the rate for {e_low.content_type} ({e_low.pct_learning_comments:.1f}%)."),
        },
    ]


def data_notes():
    keywords = ", ".join(queries.LEARNING_KEYWORDS)
    return [
        ("Source", f"YouTube Data API v3, collected {DATA_COLLECTED}."),
        ("Sample", "Eight topic searches (the 25 most-viewed videos and 12 Shorts each) plus the 25 latest "
                   "uploads from five leading creators."),
        ("Video type", "Assigned from keywords in each title, e.g. “interview” or “roadmap” → Career & Interview."),
        ("Learning comments", f"Top comments containing: {keywords}. "
                              f"Video types with at least {queries.MIN_COMMENTS} comments."),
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


def youtube_url(video_id):
    return f"https://www.youtube.com/watch?v={video_id}"
