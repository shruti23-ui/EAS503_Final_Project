"""Interactive dashboard: what makes tech videos succeed on YouTube?

Run `python dashboard.py` and open http://127.0.0.1:8050 in a browser.
"""
from contextlib import closing

from dash import ALL, Dash, Input, Output, State, ctx, dcc, html

import figures
import queries

TITLE = "What Makes Tech Videos Succeed on YouTube?"
DATA_COLLECTED = "December 4, 2026"
TEAM = "Shruti Priya, Carson Pretnar, Peter Smokowski"

GRAPH_CONFIG = {"displayModeBar": False, "responsive": True}
TABLE_ROWS = 10
MIN_VIEWS_FOR_RANKING = 10_000  # keeps tiny videos with inflated ratios out of the engagement ranking

NAV_ITEMS = [
    ("topics", "Topics"),
    ("format", "Format"),
    ("length", "Length"),
    ("creators", "Creators"),
    ("audience", "Audience"),
    ("explorer", "Explorer"),
    ("method", "Method"),
]
RANK_OPTIONS = [("views", "Most viewed"), ("engagement", "Highest engagement")]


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


DATA = load_data()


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


def leader(df, column):
    return df.sort_values(column, ascending=False).iloc[0]


def extremes(df, column):
    ordered = df.sort_values(column, ascending=False)
    return ordered.iloc[0], ordered.iloc[-1]


# ---------------------------------------------------------------- page sections

def navbar():
    return html.Nav(className="nav", children=html.Div(className="nav-inner", children=[
        html.A(href="#top", className="brand", children=[
            html.Img(src="/assets/favicon.svg", alt="", className="brand-mark"),
            html.Span("Tech Video Engagement"),
        ]),
        html.Div(className="nav-links", children=[
            html.A(label, href=f"#{anchor}") for anchor, label in NAV_ITEMS
        ]),
    ]))


def hero():
    overview = DATA["overview"]
    stats = [
        (f"{overview['videos']:,.0f}", "Videos analyzed"),
        (f"{overview['channels']:,.0f}", "Channels"),
        (compact(overview["views"]), "Total views"),
        (f"{overview['comments']:,.0f}", "Comments read"),
        (f"{overview['avg_engagement']:.2f}%", "Avg. engagement rate"),
    ]
    return html.Header(id="top", className="hero", children=html.Div(className="hero-inner", children=[
        html.Div(className="eyebrow eyebrow-dark", children=[
            html.Span(className="dot"), f"YouTube content analysis · Data collected {DATA_COLLECTED}",
        ]),
        html.H1(TITLE),
        html.P("We studied which topics, formats, lengths and creators drive the most audience "
               "engagement on technical YouTube content, and which videos leave viewers saying they learned something.",
               className="lede"),
        html.Div(className="stats", children=[
            html.Div(className="stat", children=[
                html.Div(value, className="stat-value"),
                html.Div(label, className="stat-label"),
            ]) for value, label in stats
        ]),
    ]))


def highlights():
    topic = leader(DATA["topics"], "avg_engagement")
    kind = leader(DATA["types"], "avg_engagement")
    length = leader(DATA["length"], "avg_engagement")
    learning = leader(DATA["learning"], "pct_learning_comments")
    cards = [
        ("Top topic", topic.topic_name, f"{topic.avg_engagement:.2f}% engagement", "#topics"),
        ("Top format", kind.content_type, f"{kind.avg_engagement:.2f}% engagement", "#format"),
        ("Best length", length.length_group, f"{length.avg_engagement:.2f}% engagement", "#length"),
        ("Most educational", learning.content_type, f"{learning.pct_learning_comments:.1f}% learning comments",
         "#audience"),
    ]
    return html.Div(className="highlights", children=[
        html.A(href=href, className="highlight", children=[
            html.Div(label, className="highlight-label"),
            html.Div(value, className="highlight-value"),
            html.Div(detail, className="highlight-detail"),
        ]) for label, value, detail, href in cards
    ])


def chart_card(anchor, number, tag, question, subtitle, figure, insight):
    return html.Section(id=anchor, className="card", children=[
        html.Div(className="card-tag", children=[html.Span(number, className="card-number"), tag]),
        html.H2(question, className="card-title"),
        html.P(subtitle, className="card-subtitle"),
        dcc.Graph(figure=figure, config=GRAPH_CONFIG, className="card-graph"),
        html.Div(className="insight", children=[
            html.Div("Key insight", className="insight-label"),
            html.P(insight, className="insight-text"),
        ]),
    ])


def topic_card():
    df = DATA["topics"]
    top, low = extremes(df, "avg_engagement")
    return chart_card(
        "topics", "01", "Topics", "Which topics earn the most engagement?",
        "Average engagement rate of videos found under each topic search",
        figures.bar_chart(df, "topic_name", "avg_engagement", "Engagement rate",
                          hover_fields=[("Videos", "videos", "")]),
        [html.Strong(top.topic_name), f" leads at {top.avg_engagement:.2f}%, "
         f"{top.avg_engagement / low.avg_engagement:.1f}× the rate for {low.topic_name} ({low.avg_engagement:.2f}%)."],
    )


def type_card():
    df = DATA["types"]
    top, runner_up = df.sort_values("avg_engagement", ascending=False).iloc[:2].itertuples()
    return chart_card(
        "format", "02", "Format", "Which kind of video works best?",
        "Average engagement rate by video type, classified from the title",
        figures.bar_chart(df, "content_type", "avg_engagement", "Engagement rate",
                          hover_fields=[("Videos", "videos", "")]),
        [html.Strong(top.content_type), f" videos lead at {top.avg_engagement:.2f}%, "
         f"ahead of {runner_up.content_type} at {runner_up.avg_engagement:.2f}%."],
    )


def length_card():
    df = DATA["length"]
    top, low = extremes(df, "avg_engagement")
    return chart_card(
        "length", "03", "Length", "Do Shorts or long-form videos engage more?",
        "Average engagement rate by video length",
        figures.bar_chart(df, "length_group", "avg_engagement", "Engagement rate", horizontal=False,
                          hover_fields=[("Videos", "videos", "")]),
        [html.Strong(top.length_group), f" videos engage best at {top.avg_engagement:.2f}%; "
         f"{low.length_group} videos engage least at {low.avg_engagement:.2f}%."],
    )


def creator_card():
    df = DATA["creators"]
    top, low = extremes(df, "avg_engagement")
    return chart_card(
        "creators", "04", "Leading creators", "How do the five leading creators compare?",
        "Average engagement rate across each creator's latest uploads (up to 25)",
        figures.bar_chart(df, "channel_name", "avg_engagement", "Engagement rate",
                          hover_fields=[("Videos", "videos", ""), ("With chapters", "pct_with_chapters", ":.0f")]),
        [html.Strong(top.channel_name), f" leads at {top.avg_engagement:.2f}% and adds chapters to "
         f"{top.pct_with_chapters:.0f}% of its videos; {low.channel_name} trails at {low.avg_engagement:.2f}%."],
    )


def learning_card():
    df = DATA["learning"]
    top, low = extremes(df, "pct_learning_comments")
    return chart_card(
        "audience", "05", "Audience", "Which videos make viewers say they learned something?",
        "Share of top comments that mention learning, understanding or thanks",
        figures.bar_chart(df, "content_type", "pct_learning_comments", "Learning comments",
                          value_format=".1f", hover_fields=[("Comments", "comments", "")]),
        [html.Strong(f"{top.pct_learning_comments:.1f}%"), f" of comments on {top.content_type} videos mention "
         f"learning, {top.pct_learning_comments / low.pct_learning_comments:.1f}× the rate for "
         f"{low.content_type} ({low.pct_learning_comments:.1f}%)."],
    )


def data_card():
    keywords = ", ".join(queries.LEARNING_KEYWORDS)
    items = [
        ("Source", f"YouTube Data API v3, collected {DATA_COLLECTED}."),
        ("Sample", "Eight topic searches (the 25 most-viewed videos and 12 Shorts each) plus the 25 latest "
                   "uploads from five leading creators."),
        ("Video type", "Assigned from keywords in each title, e.g. “interview” or “roadmap” → Career & Interview."),
        ("Learning comments", f"Top comments containing: {keywords}. "
                              f"Video types with at least {queries.MIN_COMMENTS} comments."),
        ("Storage", "Normalized SQLite database (7 tables, 3NF). Every SQL result is cross-checked in pandas."),
    ]
    definitions = []
    for term, description in items:
        definitions += [html.Dt(term), html.Dd(description)]
    return html.Section(className="card", children=[
        html.Div(className="card-tag", children=[html.Span("i", className="card-number"), "About the data"]),
        html.H2("How the data was collected", className="card-title"),
        html.Dl(definitions, className="method-list"),
    ])


def chip_button(kind, value, label):
    return html.Button(label, id={"type": kind, "value": value}, n_clicks=0, className="chip")


def explorer():
    topic_buttons = [chip_button("topic-chip", "all", "All topics")] + [
        chip_button("topic-chip", row.topic_id, row.topic_name) for row in DATA["topic_list"].itertuples()
    ]
    return html.Section(id="explorer", className="card card-wide", children=[
        html.Div(className="card-tag", children=[html.Span("06", className="card-number"), "Explore"]),
        html.H2("Video explorer", className="card-title"),
        html.P("Pick a topic and a ranking to see the videos behind the numbers. Click a title to open it on YouTube.",
               className="card-subtitle"),
        html.Div(className="filters", children=[
            html.Div(className="filter-row", children=[
                html.Div("Topic", className="filter-label"),
                html.Div(topic_buttons, className="chips"),
            ]),
            html.Div(className="filter-row", children=[
                html.Div("Rank by", className="filter-label"),
                html.Div([chip_button("rank-option", value, label) for value, label in RANK_OPTIONS],
                         className="segmented"),
            ]),
        ]),
        dcc.Store(id="explorer-state", data={"topic": "all", "rank": "views"}),
        html.Div(className="table-wrap", children=html.Table(id="video-table", className="video-table")),
        html.P(id="table-note", className="table-note"),
    ])


def formula_token(label, value=None, operator=False):
    if operator:
        return html.Span(label, className="formula-operator")
    return html.Span(className="formula-token", children=[
        html.Span(label, className="formula-token-label"),
        html.Span(value, className="formula-token-value") if value is not None else None,
    ])


def method_section():
    return html.Section(id="method", className="card card-wide card-formula", children=[
        html.Div(className="card-tag", children=[html.Span("07", className="card-number"), "Method"]),
        html.H2("How engagement rate is calculated", className="card-title"),
        html.P("Engagement rate measures how many viewers actively responded to a video, so a small channel "
               "and a channel with millions of subscribers can be compared fairly.", className="card-subtitle"),
        html.Div(className="formula", children=[
            formula_token("(", operator=True),
            formula_token("Likes"),
            formula_token("+", operator=True),
            formula_token("Comments"),
            formula_token(")", operator=True),
            formula_token("÷", operator=True),
            formula_token("Views"),
            formula_token("× 100", operator=True),
            formula_token("=", operator=True),
            html.Span("Engagement rate", className="formula-result"),
        ]),
        html.Div(id="worked-example", className="worked-example"),
        html.Ul(className="method-notes", children=[
            html.Li("Each chart shows the average of the individual video rates within a group."),
            html.Li("A video found under two topic searches counts toward both topics."),
            html.Li(f"Across all {DATA['overview']['videos']:,.0f} videos the average rate is "
                    f"{DATA['overview']['avg_engagement']:.2f}%: roughly 2 likes or comments for every 100 views."),
        ]),
    ])


# ---------------------------------------------------------------- app

app = Dash(
    __name__,
    title="Tech Video Engagement",
    update_title=None,
    external_stylesheets=["https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap"],
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)
app.index_string = """<!DOCTYPE html>
<html lang="en">
<head>
    {%metas%}
    <title>{%title%}</title>
    <link rel="icon" type="image/svg+xml" href="/assets/favicon.svg">
    {%css%}
</head>
<body>
    {%app_entry%}
    <footer>{%config%}{%scripts%}{%renderer%}</footer>
</body>
</html>"""
server = app.server

app.layout = html.Div(children=[
    navbar(),
    hero(),
    html.Div(className="page", children=[
        highlights(),
        html.Main(className="grid", children=[
            topic_card(),
            type_card(),
            length_card(),
            creator_card(),
            learning_card(),
            data_card(),
            explorer(),
            method_section(),
        ]),
        html.Footer(className="footer", children=[
            html.Span(f"EAS 503 Final Project · {TEAM}"),
            html.Span(f"Data: YouTube Data API v3 · Collected {DATA_COLLECTED}"),
        ]),
    ]),
])


@app.callback(
    Output("explorer-state", "data"),
    Input({"type": "topic-chip", "value": ALL}, "n_clicks"),
    Input({"type": "rank-option", "value": ALL}, "n_clicks"),
    State("explorer-state", "data"),
    prevent_initial_call=True,
)
def select_filter(_topic_clicks, _rank_clicks, state):
    trigger = ctx.triggered_id
    key = "topic" if trigger["type"] == "topic-chip" else "rank"
    return {**state, key: trigger["value"]}


@app.callback(
    Output("video-table", "children"),
    Output("table-note", "children"),
    Output("worked-example", "children"),
    Output({"type": "topic-chip", "value": ALL}, "className"),
    Output({"type": "rank-option", "value": ALL}, "className"),
    Input("explorer-state", "data"),
)
def render_explorer(state):
    topic_id, rank_by = state["topic"], state["rank"]

    videos = DATA["catalog"]
    if topic_id != "all":
        members = DATA["video_topics"].query("topic_id == @topic_id")["video_id"]
        videos = videos[videos["video_id"].isin(members)]

    if rank_by == "engagement":
        videos = videos[videos["view_count"] >= MIN_VIEWS_FOR_RANKING].sort_values("engagement", ascending=False)
        note = f"Ranked by engagement rate. Videos with fewer than {MIN_VIEWS_FOR_RANKING:,} views are excluded."
    else:
        videos = videos.sort_values("view_count", ascending=False)
        note = "Ranked by total views."
    videos = videos.head(TABLE_ROWS)
    top_rate = videos["engagement"].max() if len(videos) else 1

    header = html.Thead(html.Tr([
        html.Th("#", className="num"), html.Th("Video"), html.Th("Channel"),
        html.Th("Length", className="num"), html.Th("Views", className="num"),
        html.Th("Engagement", className="eng"),
    ]))
    body = html.Tbody([
        html.Tr([
            html.Td(rank, className="num rank"),
            html.Td(html.A(row.title, href=f"https://www.youtube.com/watch?v={row.video_id}",
                           target="_blank", rel="noopener noreferrer"), className="title"),
            html.Td(row.channel_name, className="muted"),
            html.Td(duration(row.duration_sec), className="num muted"),
            html.Td(compact(row.view_count), className="num"),
            html.Td(className="eng", children=html.Div(className="eng-cell", children=[
                html.Div(className="eng-track", children=html.Div(
                    className="eng-fill", style={"width": f"{row.engagement / top_rate * 100:.0f}%"})),
                html.Span(f"{row.engagement:.2f}%", className="eng-value"),
            ])),
        ])
        for rank, row in enumerate(videos.itertuples(), start=1)
    ])

    chip_classes = ["chip active" if item["id"]["value"] == topic_id else "chip" for item in ctx.outputs_list[3]]
    rank_classes = ["chip active" if item["id"]["value"] == rank_by else "chip" for item in ctx.outputs_list[4]]
    return [header, body], note, worked_example(videos), chip_classes, rank_classes


def worked_example(videos):
    # Some creators hide like counts; use the highest-ranked video that shows them.
    candidates = videos[videos["like_count"] > 0]
    if candidates.empty:
        return None
    rank = videos.index.get_loc(candidates.index[0]) + 1
    row = candidates.iloc[0]
    return [
        html.Div(f"Worked example: #{rank} in the explorer above", className="worked-label"),
        html.Div(row.title, className="worked-title"),
        html.Div(className="worked-math", children=[
            f"({row.like_count:,.0f} likes + {row.comment_count:,.0f} comments) ÷ {row.view_count:,.0f} views × 100 = ",
            html.Strong(f"{row.engagement:.2f}%"),
        ]),
    ]


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8050, debug=False)
