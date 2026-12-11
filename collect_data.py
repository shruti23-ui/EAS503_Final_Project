"""Collect tech-video data from the YouTube Data API v3 and save it to data/youtube_mined_raw.csv.

The API key is read from the YOUTUBE_API_KEY environment variable, or from key.txt
in the project root. A full run uses about 2,000 of the 10,000 free daily quota units.
"""
import os
import re

import pandas as pd
import requests

from config import API_KEY_FILE, DATA_DIR, RAW_CSV

API_URL = "https://www.googleapis.com/youtube/v3/"
BATCH_SIZE = 50  # maximum IDs per API request

TOPIC_QUERIES = {
    "Machine Learning": "machine learning explained",
    "Deep Learning": "neural networks deep learning",
    "LLMs & Generative AI": "large language models explained",
    "Data Science": "data science tutorial",
    "Statistics": "statistics explained",
    "Algorithms & Data Structures": "data structures and algorithms",
    "Python for Data": "python data analysis tutorial",
    "CS Fundamentals": "computer science explained",
}
# Per topic: the 25 most-viewed videos, plus 12 relevant Shorts.
SEARCH_PASSES = [("viewCount", 25, "any"), ("relevance", 12, "short")]

TOP_CREATORS = ["@3blue1brown", "@TwoMinutePapers", "@AndrejKarpathy", "@statquest", "@codebasics"]
UPLOADS_PER_CREATOR = 25

COMMENTED_VIDEOS = 80
COMMENTS_PER_VIDEO = 6
MAX_HASHTAGS = 10


def load_api_key():
    key = os.environ.get("YOUTUBE_API_KEY")
    if key:
        return key.strip()
    if API_KEY_FILE.exists():
        return API_KEY_FILE.read_text().strip()
    raise SystemExit("No API key found. Set YOUTUBE_API_KEY or create key.txt (see README).")


def call_api(endpoint, params, api_key):
    response = requests.get(API_URL + endpoint, params={**params, "key": api_key}, timeout=30)
    payload = response.json()
    if "error" in payload:
        print(f"  API error ({endpoint}): {payload['error']['message']}")
    return payload


def batches(items, size=BATCH_SIZE):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def iso_duration_to_hms(iso):
    """Convert an ISO 8601 duration such as PT1H2M3S to 01:02:03."""
    parts = []
    for unit in ("H", "M", "S"):
        match = re.search(rf"(\d+){unit}", iso)
        parts.append(int(match.group(1)) if match else 0)
    return "{:02d}:{:02d}:{:02d}".format(*parts)


def search_topics(api_key):
    found = []
    for topic, query in TOPIC_QUERIES.items():
        print("Searching:", topic)
        for order, max_results, duration in SEARCH_PASSES:
            data = call_api("search", {
                "part": "id", "q": query, "type": "video", "order": order,
                "maxResults": max_results, "videoDuration": duration, "relevanceLanguage": "en",
            }, api_key)
            found += [[item["id"]["videoId"], topic] for item in data.get("items", [])]
    return found


def creator_uploads(api_key):
    found, channel_ids = [], []
    for handle in TOP_CREATORS:
        print("Top creator:", handle)
        channel = call_api("channels", {"part": "contentDetails", "forHandle": handle}, api_key)["items"][0]
        channel_ids.append(channel["id"])
        playlist = channel["contentDetails"]["relatedPlaylists"]["uploads"]
        data = call_api("playlistItems", {"part": "contentDetails", "playlistId": playlist,
                                          "maxResults": UPLOADS_PER_CREATOR}, api_key)
        found += [[item["contentDetails"]["videoId"], None] for item in data["items"]]
    return found, channel_ids


def video_details(video_ids, api_key):
    rows = []
    for batch in batches(video_ids):
        data = call_api("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(batch)}, api_key)
        for video in data.get("items", []):
            snippet, stats = video["snippet"], video["statistics"]
            rows.append({
                "video_id": video["id"],
                "title": snippet["title"],
                "description": snippet.get("description", ""),
                "published_at": snippet["publishedAt"],
                "duration": iso_duration_to_hms(video["contentDetails"]["duration"]),
                "view_count": int(stats.get("viewCount", 0)),
                "like_count": int(stats.get("likeCount", 0)),
                "comment_count": int(stats.get("commentCount", 0)),
                "channel_id": snippet["channelId"],
                "channel_name": snippet["channelTitle"],
            })
    return pd.DataFrame(rows)


def channel_subscribers(channel_ids, api_key):
    rows = []
    for batch in batches(channel_ids):
        data = call_api("channels", {"part": "statistics", "id": ",".join(batch)}, api_key)
        rows += [{"channel_id": c["id"], "channel_subscribers": int(c["statistics"].get("subscriberCount", 0))}
                 for c in data.get("items", [])]
    return pd.DataFrame(rows)


def top_comments(video_ids, api_key):
    comments = {}
    for video_id in video_ids:
        data = call_api("commentThreads", {"part": "snippet", "videoId": video_id,
                                           "maxResults": COMMENTS_PER_VIDEO, "order": "relevance"}, api_key)
        texts = [c["snippet"]["topLevelComment"]["snippet"]["textOriginal"] for c in data.get("items", [])]
        comments[video_id] = " ||| ".join(texts)
    return comments


def main():
    api_key = load_api_key()

    topic_hits = search_topics(api_key)
    creator_hits, creator_ids = creator_uploads(api_key)
    found = pd.DataFrame(topic_hits + creator_hits, columns=["video_id", "sub_topic"])
    print("Unique videos found:", found["video_id"].nunique())

    raw = found.merge(video_details(list(found["video_id"].unique()), api_key), on="video_id")
    raw = raw[raw["view_count"] > 0]

    raw = raw.merge(channel_subscribers(list(raw["channel_id"].unique()), api_key), on="channel_id", how="left")
    raw["is_top_creator"] = raw["channel_id"].isin(creator_ids).astype(int)

    raw["hashtags"] = raw["description"].apply(
        lambda text: ",".join("#" + tag for tag in re.findall(r"#(\w+)", text)[:MAX_HASHTAGS]))

    most_viewed = raw.sort_values("view_count", ascending=False)["video_id"].unique()[:COMMENTED_VIDEOS]
    raw["top_comments"] = raw["video_id"].map(top_comments(most_viewed, api_key)).fillna("")

    DATA_DIR.mkdir(exist_ok=True)
    raw.to_csv(RAW_CSV, index=False)
    print(f"Saved {len(raw)} rows to {RAW_CSV}")


if __name__ == "__main__":
    main()
