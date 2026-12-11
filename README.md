# What Makes Tech Videos Succeed on YouTube?

An end-to-end analysis of engagement on technical YouTube content: data collection from the
YouTube Data API, a normalized SQLite database, SQL analysis verified in pandas, and an
interactive Dash dashboard.

**Team:** Shruti Priya, Carson Pretnar, Peter Smokowski (EAS 503 Final Project)

## Key findings

| Question | Finding |
|---|---|
| Which topics earn the most engagement? | Machine Learning leads at 2.94%; Statistics trails at 1.89%. |
| Which kind of video works best? | Career & Interview videos lead at 3.30%, ahead of Project / Build at 2.73%. |
| Do Shorts or long-form videos engage more? | 10–20 minute videos engage best (2.71%); 3–10 minute videos least (1.81%). |
| How do the leading creators compare? | 3Blue1Brown leads at 2.83% and adds chapters to 96% of its videos. |
| Which videos make viewers say they learned something? | 38.6% of comments on tutorials mention learning, 1.9× the rate for uncategorized videos. |

Engagement rate = (likes + comments) ÷ views × 100.

## Project structure

```
├── data/
│   └── youtube_mined_raw.csv   Raw dataset (collected December 4, 2026)
├── assets/
│   ├── style.css               Dashboard stylesheet (shared by both apps)
│   ├── streamlit.css           Streamlit-specific style adjustments
│   ├── nav.js                  Highlights the active section in the navigation bar
│   └── favicon.svg             Browser tab icon
├── .streamlit/config.toml      Streamlit theme
├── collect_data.py             Collects fresh data from the YouTube Data API (optional)
├── build_database.py           Normalizes the CSV into data/youtube.db (7 tables, 3NF)
├── inspect_database.py         Prints a preview of every table
├── analysis.py                 Answers the five questions; exports charts to charts/
├── dashboard.py                Dash app at http://127.0.0.1:8050
├── streamlit_app.py            Streamlit app (for Streamlit Community Cloud)
├── content.py                  Dashboard content shared by both apps
├── queries.py                  SQL shared by the analysis and the dashboards
├── figures.py                  Shared chart styling
├── config.py                   File paths
└── requirements.txt
```

The dashboard is available in two equivalent versions: a Dash app and a Streamlit app.
Both render the same charts, insights and video explorer from `content.py`.

## Getting started

Requires Python 3.11 or later.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Build the database, run the analysis, and launch the dashboard:

```bash
python build_database.py
python analysis.py
python dashboard.py
```

Then open http://127.0.0.1:8050. Stop the server with `Ctrl+C`.

To run the Streamlit version instead:

```bash
streamlit run streamlit_app.py
```

Both apps build `data/youtube.db` automatically from the CSV if it does not exist yet.

## Deploying to Streamlit Community Cloud

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
2. Click **Create app** → **Deploy a public app from GitHub**.
3. Repository: `shruti23-ui/EAS503_Final_Project`, branch: `main`, main file: `streamlit_app.py`.
4. Under **Advanced settings**, choose Python 3.12, then click **Deploy**.

The app gets a public `*.streamlit.app` URL that anyone can open.

`python inspect_database.py` prints the row count and a sample of each table.

## Collecting fresh data (optional)

The included CSV reproduces every number above. To collect new data instead:

1. In the [Google Cloud Console](https://console.cloud.google.com/), create a project,
   enable **YouTube Data API v3**, and create an API key.
2. Provide the key in one of two ways (never commit it):
   - set the `YOUTUBE_API_KEY` environment variable, or
   - save it in a `key.txt` file in the project root (already listed in `.gitignore`).
3. Run `python collect_data.py`. A full run uses about 2,000 of the 10,000 free daily quota units.

New data will produce slightly different results.

## Data model

The raw CSV has one row per video per topic search, which violates normal form:

- a video found by two topic searches appears twice;
- channel name and subscriber count repeat on every row for that channel;
- `hashtags` stores a comma-separated list in one cell;
- `top_comments` stores several comments in one cell, separated by ` ||| `.

`build_database.py` splits it into seven tables so that every fact is stored once:

| Table | One row per | Source |
|---|---|---|
| `channels` | channel | channel columns, deduplicated |
| `videos` | video | video columns, deduplicated; duration in seconds; `content_type` classified from the title |
| `topics` | topic (8) | unique `sub_topic` values |
| `video_topics` | video–topic pair | links each video to every topic search that found it |
| `hashtags` | hashtag | unique tags after splitting the list |
| `video_hashtags` | video–hashtag pair | links each video to its tags |
| `comments` | comment | each comment after splitting on ` ||| ` |

For example, video `0UbB7zx5ukk` appears in two CSV rows (found under *Python for Data* and
*Algorithms & Data Structures*). In the database it is one row in `videos`, two rows in
`video_topics`, three rows in `video_hashtags`, and its channel is one row in `channels`.

## Methodology notes

- Every SQL result in `analysis.py` is recomputed independently in pandas, and the script reports whether they match.
- Video types are assigned by keyword rules on the title (see `CONTENT_TYPE_PATTERNS` in `build_database.py`).
- A "learning" comment contains *learn*, *understand*, *explain*, *thank* or *helpful*; only video types with at least 20 comments are included.
- In the dashboard's video explorer, ranking by engagement excludes videos with fewer than 10,000 views so small videos with inflated ratios don't dominate.
