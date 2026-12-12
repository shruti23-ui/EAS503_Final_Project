# What Makes Tech Videos Succeed on YouTube?

An end-to-end analysis of engagement on technical YouTube content: data mined from the 
YouTube Data API v3, a normalized SQLite database, SQL analysis verified in pandas, and an 
interactive dashboard

**Live dashboard:** https://eas503project.streamlit.app/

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
├── EAS503_Final_Project.ipynb  The full pipeline: API data mining, 3NF database, SQL analysis
├── dashboard.py                Dash version of the dashboard
├── streamlit_app.py            Streamlit version of the dashboard (deployed)
├── core.py                     Queries, chart style and insights shared by both dashboards
├── data/
│   ├── youtube_mined_raw.csv   Raw dataset mined from the YouTube Data API on December 4, 2026
│   └── youtube.db              Normalized SQLite database built by the notebook
├── assets/                     Dashboard stylesheets, navigation script and icon
├── .streamlit/config.toml      Streamlit theme
└── requirements.txt
```

## The notebook

[`EAS503_Final_Project.ipynb`](EAS503_Final_Project.ipynb) runs the whole project from top to bottom:

1. **Data mining** from the YouTube Data API v3: topic searches, the leading creators' uploads, video and
   channel statistics and top comments, cleaned and saved to `data/youtube_mined_raw.csv`
2. **Raw data** and why it is not normalized
3. **Database**: splitting the raw table into seven tables in third normal form
4. **Inspection** of every table
5. **Analysis**: five questions answered in SQL, each verified independently in pandas, with charts
6. **Key findings**

The mining code was first developed and run in Google Colab, then moved into this project. The data was
mined on December 4, 2026; by default the notebook loads that saved dataset, so every result above is
reproduced exactly as of that date. It runs locally in Jupyter or VS Code (`pip install -r requirements.txt`),
or in Google Colab, where the dataset is downloaded from this repository automatically.

## Running the dashboard locally

Requires Python 3.11 or later.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

streamlit run streamlit_app.py   # Streamlit version, or:
python dashboard.py              # Dash version at http://127.0.0.1:8050
```

Both versions render the same charts, insights and video explorer from `core.py`.

## Deploying to Streamlit Community Cloud

1. Sign in at [share.streamlit.io](https://share.streamlit.io) with GitHub.
2. Click **Create app** → **Deploy a public app from GitHub**.
3. Repository: `shruti23-ui/EAS503_Final_Project`, branch: `main`, main file: `streamlit_app.py`.
4. Under **Advanced settings**, choose Python 3.12, then click **Deploy**.

## Mining fresh data (optional)

The included CSV reproduces every number above. To mine the API again, create a YouTube Data API v3
key in the [Google Cloud Console](https://console.cloud.google.com/), set it as the `YOUTUBE_API_KEY`
environment variable (or save it in `key.txt`, which is git-ignored), set `MINE_FRESH_DATA = True`
in the notebook and run all cells. A full run uses about 1,700 of the 10,000 free daily quota units.
Fresh data reflects current view counts, so the results will differ from the December 4 snapshot.

## Data model

The raw CSV has one row per video per topic search, which violates normal form:

- a video found by two topic searches appears twice;
- channel name and subscriber count repeat on every row for that channel;
- `hashtags` stores a comma-separated list in one cell;
- `top_comments` stores several comments in one cell, separated by ` ||| `.

The notebook splits it into seven tables so that every fact is stored once:

| Table | One row per | Source |
|---|---|---|
| `channels` | channel | channel columns, deduplicated |
| `videos` | video | video columns, deduplicated; duration in seconds; `content_type` classified from the title |
| `topics` | topic (8) | unique `sub_topic` values |
| `video_topics` | video–topic pair | links each video to every topic search that found it |
| `hashtags` | hashtag | unique tags after splitting the list |
| `video_hashtags` | video–hashtag pair | links each video to its tags |
| `comments` | comment | each comment after splitting on ` ||| ` |

## Methodology notes

- Every SQL result is recomputed independently in pandas, and the notebook reports whether they match.
- Video types are assigned by keyword rules on the title; the first matching rule wins.
- A "learning" comment contains *learn*, *understand*, *explain*, *thank* or *helpful*; only video types with at least 20 comments are included.
- In the dashboard's video explorer, ranking by engagement excludes videos with fewer than 10,000 views so small videos with inflated ratios don't dominate.
