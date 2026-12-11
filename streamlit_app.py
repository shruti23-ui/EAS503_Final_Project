"""Streamlit version of the dashboard, for hosting on Streamlit Community Cloud.

Run locally with `streamlit run streamlit_app.py`.
"""
from html import escape
from pathlib import Path

import streamlit as st

import content

ASSETS = Path(__file__).resolve().parent / "assets"
FONT_URL = "https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap"
CHART_CONFIG = {"displayModeBar": False}

st.set_page_config(page_title="Tech Video Engagement", page_icon=":material/bar_chart:", layout="wide")


@st.cache_data(show_spinner=False)
def load_data():
    return content.load_data()


def inject_styles():
    shared = (ASSETS / "style.css").read_text(encoding="utf-8")
    overrides = (ASSETS / "streamlit.css").read_text(encoding="utf-8")
    st.html(f"<style>@import url('{FONT_URL}');\n{shared}\n{overrides}</style>")


def card_header(number, tag, title, subtitle=None, anchor=None):
    anchor_html = f'<div id="{anchor}"></div>' if anchor else ""
    subtitle_html = f'<p class="card-subtitle">{escape(subtitle)}</p>' if subtitle else ""
    st.html(f"""{anchor_html}
        <div class="card-tag"><span class="card-number">{number}</span>{escape(tag)}</div>
        <h2 class="card-title">{escape(title)}</h2>{subtitle_html}""")


def hero(data):
    stats = "".join(f'<div class="stat"><div class="stat-value">{value}</div>'
                    f'<div class="stat-label">{label}</div></div>' for value, label in content.stats(data))
    st.html(f"""
    <header id="top" class="hero st-hero"><div class="hero-inner">
        <div class="eyebrow eyebrow-dark"><span class="dot"></span>
            YouTube content analysis · Data collected {content.DATA_COLLECTED}</div>
        <h1>{escape(content.TITLE)}</h1>
        <p class="lede">{escape(content.SUBTITLE)}</p>
        <div class="stats">{stats}</div>
    </div></header>""")


def highlights(data):
    cards = "".join(f'<a class="highlight" href="#{anchor}"><div class="highlight-label">{label}</div>'
                    f'<div class="highlight-value">{escape(value)}</div>'
                    f'<div class="highlight-detail">{detail}</div></a>'
                    for label, value, detail, anchor in content.highlights(data))
    st.html(f'<div class="highlights">{cards}</div>')


def chart_card(section):
    with st.container(border=True, key=f"card-{section['anchor']}"):
        card_header(section["number"], section["tag"], section["question"], section["subtitle"],
                    anchor=section["anchor"])
        st.plotly_chart(section["figure"], theme=None, config=CHART_CONFIG)
        lead, rest = section["insight"]
        st.html(f'<div class="insight"><div class="insight-label">Key insight</div>'
                f'<p class="insight-text"><strong>{escape(lead)}</strong>{escape(rest)}</p></div>')


def data_card():
    with st.container(border=True, key="card-data"):
        card_header("i", "About the data", "How the data was collected")
        rows = "".join(f"<dt>{term}</dt><dd>{escape(text)}</dd>" for term, text in content.data_notes())
        st.html(f'<dl class="method-list">{rows}</dl>')


def explorer(data):
    with st.container(border=True, key="card-explorer"):
        card_header("06", "Explore", "Video explorer",
                    "Pick a topic and a ranking to see the videos behind the numbers.", anchor="explorer")
        topics = content.topic_options(data)
        topic_id = st.pills("Topic", list(topics), format_func=topics.get, default="all", required=True)
        rank_by = st.segmented_control("Rank by", list(content.RANK_OPTIONS),
                                       format_func=content.RANK_OPTIONS.get, default="views", required=True)

        videos, note = content.explore_videos(data, topic_id, rank_by)
        table = videos.assign(
            rank=range(1, len(videos) + 1),
            length=videos["duration_sec"].map(content.duration),
            views=videos["view_count"].map(content.compact),
            link=videos["video_id"].map(content.youtube_url),
        )
        st.dataframe(
            table,
            hide_index=True,
            column_order=["rank", "title", "channel_name", "length", "views", "engagement", "link"],
            column_config={
                "rank": st.column_config.NumberColumn("#", width=40),
                "title": st.column_config.TextColumn("Video", width="large"),
                "channel_name": st.column_config.TextColumn("Channel"),
                "length": st.column_config.TextColumn("Length", alignment="right"),
                "views": st.column_config.TextColumn("Views", alignment="right"),
                "engagement": st.column_config.ProgressColumn(
                    "Engagement", format="%.2f%%", min_value=0,
                    max_value=float(videos["engagement"].max()) if len(videos) else 1.0),
                "link": st.column_config.LinkColumn("Watch", display_text="Open ↗", width=80),
            },
        )
        st.html(f'<p class="table-note">{note}</p>')
    return videos


def method_section(data, videos):
    with st.container(border=True, key="card-method"):
        card_header("07", "Method", "How engagement rate is calculated", content.FORMULA_INTRO, anchor="method")
        tokens = "".join(
            f'<span class="formula-operator">{part[1:]}</span>' if part.startswith("~")
            else f'<span class="formula-token">{part}</span>'
            for part in ["~(", "Likes", "~+", "Comments", "~)", "~÷", "Views", "~× 100", "~="]
        )
        st.html(f'<div class="formula">{tokens}<span class="formula-result">Engagement rate</span></div>')

        example = content.worked_example(videos)
        if example:
            st.html(f"""<div class="worked-example">
                <div class="worked-label">Worked example: #{example['rank']} in the explorer above</div>
                <div class="worked-title">{escape(example['title'])}</div>
                <div class="worked-math">{example['math']}<strong>{example['result']}</strong></div>
            </div>""")
        notes = "".join(f"<li>{escape(note)}</li>" for note in content.method_notes(data))
        st.html(f'<ul class="method-notes">{notes}</ul>')


def footer():
    st.html(f"""<footer class="footer">
        <span>EAS 503 Final Project · {content.TEAM}</span>
        <span>Data: YouTube Data API v3 · Collected {content.DATA_COLLECTED}</span>
    </footer>""")


def main():
    inject_styles()
    data = load_data()

    hero(data)
    highlights(data)

    sections = content.chart_sections(data)
    for row_start in range(0, len(sections), 2):
        columns = st.columns(2, gap="medium")
        for column, section in zip(columns, sections[row_start:row_start + 2]):
            with column:
                chart_card(section)
        if len(sections[row_start:row_start + 2]) == 1:
            with columns[1]:
                data_card()

    videos = explorer(data)
    method_section(data, videos)
    footer()


main()
