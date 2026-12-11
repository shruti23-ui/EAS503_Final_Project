"""Dash version of the dashboard: what makes tech videos succeed on YouTube?

Run `python dashboard.py` and open http://127.0.0.1:8050 in a browser.
"""
from dash import ALL, Dash, Input, Output, State, ctx, dcc, html

import content

GRAPH_CONFIG = {"displayModeBar": False, "responsive": True}
NAV_ITEMS = [
    ("topics", "Topics"),
    ("format", "Format"),
    ("length", "Length"),
    ("creators", "Creators"),
    ("audience", "Audience"),
    ("explorer", "Explorer"),
    ("method", "Method"),
]

DATA = content.load_data()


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
    return html.Header(id="top", className="hero", children=html.Div(className="hero-inner", children=[
        html.Div(className="eyebrow eyebrow-dark", children=[
            html.Span(className="dot"), f"YouTube content analysis · Data collected {content.DATA_COLLECTED}",
        ]),
        html.H1(content.TITLE),
        html.P(content.SUBTITLE, className="lede"),
        html.Div(className="stats", children=[
            html.Div(className="stat", children=[
                html.Div(value, className="stat-value"),
                html.Div(label, className="stat-label"),
            ]) for value, label in content.stats(DATA)
        ]),
    ]))


def highlights():
    return html.Div(className="highlights", children=[
        html.A(href=f"#{anchor}", className="highlight", children=[
            html.Div(label, className="highlight-label"),
            html.Div(value, className="highlight-value"),
            html.Div(detail, className="highlight-detail"),
        ]) for label, value, detail, anchor in content.highlights(DATA)
    ])


def card_tag(number, label):
    return html.Div(className="card-tag", children=[html.Span(number, className="card-number"), label])


def chart_card(section):
    lead, rest = section["insight"]
    return html.Section(id=section["anchor"], className="card", children=[
        card_tag(section["number"], section["tag"]),
        html.H2(section["question"], className="card-title"),
        html.P(section["subtitle"], className="card-subtitle"),
        dcc.Graph(figure=section["figure"], config=GRAPH_CONFIG, className="card-graph"),
        html.Div(className="insight", children=[
            html.Div("Key insight", className="insight-label"),
            html.P([html.Strong(lead), rest], className="insight-text"),
        ]),
    ])


def data_card():
    definitions = []
    for term, description in content.data_notes():
        definitions += [html.Dt(term), html.Dd(description)]
    return html.Section(className="card", children=[
        card_tag("i", "About the data"),
        html.H2("How the data was collected", className="card-title"),
        html.Dl(definitions, className="method-list"),
    ])


def chip_button(kind, value, label):
    return html.Button(label, id={"type": kind, "value": value}, n_clicks=0, className="chip")


def explorer():
    return html.Section(id="explorer", className="card card-wide", children=[
        card_tag("06", "Explore"),
        html.H2("Video explorer", className="card-title"),
        html.P("Pick a topic and a ranking to see the videos behind the numbers. Click a title to open it on YouTube.",
               className="card-subtitle"),
        html.Div(className="filters", children=[
            html.Div(className="filter-row", children=[
                html.Div("Topic", className="filter-label"),
                html.Div([chip_button("topic-chip", value, label)
                          for value, label in content.topic_options(DATA).items()], className="chips"),
            ]),
            html.Div(className="filter-row", children=[
                html.Div("Rank by", className="filter-label"),
                html.Div([chip_button("rank-option", value, label)
                          for value, label in content.RANK_OPTIONS.items()], className="segmented"),
            ]),
        ]),
        dcc.Store(id="explorer-state", data={"topic": "all", "rank": "views"}),
        html.Div(className="table-wrap", children=html.Table(id="video-table", className="video-table")),
        html.P(id="table-note", className="table-note"),
    ])


def formula_token(label):
    return html.Span(label, className="formula-token")


def formula_operator(symbol):
    return html.Span(symbol, className="formula-operator")


def method_section():
    return html.Section(id="method", className="card card-wide card-formula", children=[
        card_tag("07", "Method"),
        html.H2("How engagement rate is calculated", className="card-title"),
        html.P(content.FORMULA_INTRO, className="card-subtitle"),
        html.Div(className="formula", children=[
            formula_operator("("), formula_token("Likes"), formula_operator("+"), formula_token("Comments"),
            formula_operator(")"), formula_operator("÷"), formula_token("Views"), formula_operator("× 100"),
            formula_operator("="), html.Span("Engagement rate", className="formula-result"),
        ]),
        html.Div(id="worked-example", className="worked-example"),
        html.Ul([html.Li(note) for note in content.method_notes(DATA)], className="method-notes"),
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
            *[chart_card(section) for section in content.chart_sections(DATA)],
            data_card(),
            explorer(),
            method_section(),
        ]),
        html.Footer(className="footer", children=[
            html.Span(f"EAS 503 Final Project · {content.TEAM}"),
            html.Span(f"Data: YouTube Data API v3 · Collected {content.DATA_COLLECTED}"),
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
    videos, note = content.explore_videos(DATA, state["topic"], state["rank"])
    top_rate = videos["engagement"].max() if len(videos) else 1

    header = html.Thead(html.Tr([
        html.Th("#", className="num"), html.Th("Video"), html.Th("Channel"),
        html.Th("Length", className="num"), html.Th("Views", className="num"),
        html.Th("Engagement", className="eng"),
    ]))
    body = html.Tbody([
        html.Tr([
            html.Td(rank, className="num rank"),
            html.Td(html.A(row.title, href=content.youtube_url(row.video_id),
                           target="_blank", rel="noopener noreferrer"), className="title"),
            html.Td(row.channel_name, className="muted"),
            html.Td(content.duration(row.duration_sec), className="num muted"),
            html.Td(content.compact(row.view_count), className="num"),
            html.Td(className="eng", children=html.Div(className="eng-cell", children=[
                html.Div(className="eng-track", children=html.Div(
                    className="eng-fill", style={"width": f"{row.engagement / top_rate * 100:.0f}%"})),
                html.Span(f"{row.engagement:.2f}%", className="eng-value"),
            ])),
        ])
        for rank, row in enumerate(videos.itertuples(), start=1)
    ])

    example = content.worked_example(videos)
    example_children = None if example is None else [
        html.Div(f"Worked example: #{example['rank']} in the explorer above", className="worked-label"),
        html.Div(example["title"], className="worked-title"),
        html.Div([example["math"], html.Strong(example["result"])], className="worked-math"),
    ]

    chip_classes = ["chip active" if item["id"]["value"] == state["topic"] else "chip"
                    for item in ctx.outputs_list[3]]
    rank_classes = ["chip active" if item["id"]["value"] == state["rank"] else "chip"
                    for item in ctx.outputs_list[4]]
    return [header, body], note, example_children, chip_classes, rank_classes


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8050, debug=False)
