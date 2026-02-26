"""
Reddit Scraper for Student Networking Pain Points Research
==========================================================

SETUP:
    pip install requests pandas

USAGE:
    python reddit_network_scraper.py

OUTPUT:
    CSV file with posts and comments tagged by pain point category
"""

import requests
import pandas as pd
from datetime import datetime, timezone
import time
import sys
import random

# ============================================================
# CONFIGURATION
# ============================================================

# Rotate user agents to avoid being blocked
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15",
]

# Subreddits to search
SUBREDDITS = [
    "cscareerquestions",
    "FinancialCareers",
    "college",
    "jobs",
    "careerguidance",
    "consulting",
    "LinkedInLunatics",
    "EngineeringStudents",
    "premed",
    "gradadmissions",
    "internships",
]

# Search queries targeting different angles of the problem
SEARCH_QUERIES = [
    "networking follow up",
    "lost touch connection",
    "career fair after",
    "keep track contacts",
    "networking spreadsheet",
    "forgot to follow up",
    "networking awkward",
    "cold email reconnect",
    "LinkedIn connections useless",
    "informational interview follow up",
    "maintain network",
    "networking tips college",
    "networking as a student",
    "professional connections manage",
    "how to network in college",
]

# How many posts to pull per query per subreddit (max 25 per request via .json)
POSTS_PER_QUERY = 25

# How many top comments to grab per post
COMMENTS_PER_POST = 5

# Minimum score (upvotes) to include
MIN_POST_SCORE = 2
MIN_COMMENT_SCORE = 2

# Delay between requests (seconds) — be respectful, don't get blocked
REQUEST_DELAY_MIN = 2.0
REQUEST_DELAY_MAX = 4.0

# ============================================================
# PAIN POINT AUTO-TAGGER
# ============================================================

PAIN_POINT_TAGS = {
    "forget_to_follow_up": [
        "forgot", "forget", "never followed up", "didn't follow up",
        "should have reached out", "never reached out", "ghosted them",
        "meant to email", "never emailed",
    ],
    "dont_know_what_to_say": [
        "don't know what to say", "what do I say", "what to write",
        "awkward message", "how to reach out", "what do you even say",
        "no idea what to write", "how to word",
    ],
    "lose_track_of_contacts": [
        "lose track", "lost track", "can't remember", "don't remember",
        "forgot who", "forgot their name", "pile of business cards",
        "so many connections", "lost their info", "can't find",
    ],
    "feels_awkward": [
        "awkward", "uncomfortable", "weird", "cringe", "forced",
        "unnatural", "feels fake", "disingenuous", "hate networking",
        "introverted", "social anxiety",
    ],
    "feels_transactional": [
        "transactional", "using people", "feels slimy", "manipulative",
        "only reach out when I need", "selfish", "ulterior motive",
        "networking feels gross",
    ],
    "no_time": [
        "no time", "don't have time", "too busy", "time consuming",
        "takes so long", "overwhelmed",
    ],
    "dont_know_who_matters": [
        "who to keep in touch with", "which connections matter",
        "worth maintaining", "prioritize", "who is important",
        "quality over quantity",
    ],
    "tool_or_system_mentioned": [
        "spreadsheet", "notion", "crm", "airtable", "excel",
        "google sheets", "app for", "tool for", "dex", "clay",
        "contacts app",
    ],
}


def auto_tag(text: str) -> list[str]:
    """Auto-tag text with pain point categories based on keyword matching."""
    text_lower = text.lower()
    tags = []
    for category, keywords in PAIN_POINT_TAGS.items():
        for keyword in keywords:
            if keyword in text_lower:
                tags.append(category)
                break
    return tags


# ============================================================
# HTTP HELPERS
# ============================================================

def get_random_headers() -> dict:
    """Return headers with a random user agent."""
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json",
    }


def make_request(url: str, params: dict = None, max_retries: int = 3) -> dict | None:
    """Make a GET request with retry logic and rate limiting."""
    for attempt in range(max_retries):
        try:
            response = requests.get(
                url,
                headers=get_random_headers(),
                params=params,
                timeout=15,
            )

            if response.status_code == 200:
                return response.json()
            elif response.status_code == 429:
                wait_time = 30 + (attempt * 15)
                print(f"    ⏳ Rate limited. Waiting {wait_time}s before retry...")
                time.sleep(wait_time)
            elif response.status_code == 403:
                print(f"    ⚠ Access denied (403). Skipping.")
                return None
            else:
                print(f"    ⚠ HTTP {response.status_code}. Retrying ({attempt + 1}/{max_retries})...")
                time.sleep(5)

        except requests.exceptions.RequestException as e:
            print(f"    ⚠ Request error: {e}. Retrying ({attempt + 1}/{max_retries})...")
            time.sleep(5)

    return None


def polite_delay():
    """Random delay between requests to avoid getting blocked."""
    delay = random.uniform(REQUEST_DELAY_MIN, REQUEST_DELAY_MAX)
    time.sleep(delay)


# ============================================================
# SCRAPER
# ============================================================

def search_subreddit(subreddit: str, query: str) -> list[dict]:
    """Search a subreddit using Reddit's public JSON endpoint."""
    results = []

    url = f"https://www.reddit.com/r/{subreddit}/search.json"
    params = {
        "q": query,
        "restrict_sr": "on",
        "sort": "relevance",
        "t": "year",
        "limit": POSTS_PER_QUERY,
    }

    data = make_request(url, params)
    if not data or "data" not in data:
        return results

    posts = data["data"].get("children", [])

    for post_wrapper in posts:
        post = post_wrapper.get("data", {})

        score = post.get("score", 0)
        if score < MIN_POST_SCORE:
            continue

        title = post.get("title", "")
        selftext = post.get("selftext", "")
        post_text = f"{title} {selftext}"
        tags = auto_tag(post_text)

        permalink = post.get("permalink", "")
        created_utc = post.get("created_utc", 0)

        post_data = {
            "type": "post",
            "subreddit": subreddit,
            "title": title,
            "text": selftext[:2000] if selftext else "",
            "score": score,
            "num_comments": post.get("num_comments", 0),
            "url": f"https://reddit.com{permalink}" if permalink else "",
            "created_utc": datetime.fromtimestamp(created_utc, tz=timezone.utc).strftime("%Y-%m-%d") if created_utc else "",
            "search_query": query,
            "auto_tags": "|".join(tags) if tags else "",
            "manual_tags": "",
            "notes": "",
        }
        results.append(post_data)

        # Fetch top comments for this post
        if permalink:
            comments = fetch_comments(permalink, title)
            results.extend(comments)
            polite_delay()

    return results


def fetch_comments(permalink: str, post_title: str) -> list[dict]:
    """Fetch top comments for a post using its permalink."""
    results = []

    url = f"https://www.reddit.com{permalink}.json"
    params = {"sort": "top", "limit": COMMENTS_PER_POST}

    data = make_request(url, params)
    if not data or not isinstance(data, list) or len(data) < 2:
        return results

    comments = data[1].get("data", {}).get("children", [])

    for comment_wrapper in comments[:COMMENTS_PER_POST]:
        if comment_wrapper.get("kind") != "t1":
            continue

        comment = comment_wrapper.get("data", {})
        score = comment.get("score", 0)

        if score < MIN_COMMENT_SCORE:
            continue

        body = comment.get("body", "")
        tags = auto_tag(body)
        created_utc = comment.get("created_utc", 0)
        comment_permalink = comment.get("permalink", "")

        comment_data = {
            "type": "comment",
            "subreddit": comment.get("subreddit", ""),
            "title": f"Re: {post_title}",
            "text": body[:2000] if body else "",
            "score": score,
            "num_comments": 0,
            "url": f"https://reddit.com{comment_permalink}" if comment_permalink else "",
            "created_utc": datetime.fromtimestamp(created_utc, tz=timezone.utc).strftime("%Y-%m-%d") if created_utc else "",
            "search_query": "",
            "auto_tags": "|".join(tags) if tags else "",
            "manual_tags": "",
            "notes": "",
        }
        results.append(comment_data)

    return results


def deduplicate(results: list[dict]) -> list[dict]:
    """Remove duplicate posts/comments based on URL."""
    seen_urls = set()
    unique = []
    for item in results:
        url = item.get("url", "")
        if url and url not in seen_urls:
            seen_urls.add(url)
            unique.append(item)
        elif not url:
            unique.append(item)
    return unique


# ============================================================
# MAIN
# ============================================================

def main():
    print("=" * 60)
    print("Reddit Networking Pain Points Scraper")
    print("No API credentials needed!")
    print("=" * 60)

    all_results = []
    total_searches = len(SUBREDDITS) * len(SEARCH_QUERIES)
    current = 0

    for subreddit in SUBREDDITS:
        print(f"\n📋 Scraping r/{subreddit}...")

        for query in SEARCH_QUERIES:
            current += 1
            print(f"  [{current}/{total_searches}] Searching: '{query}'")

            results = search_subreddit(subreddit, query)
            all_results.extend(results)

            polite_delay()

    # Deduplicate
    unique_results = deduplicate(all_results)
    print(f"\n📊 Total results: {len(all_results)} → {len(unique_results)} after dedup")

    # Sort by score
    unique_results.sort(key=lambda x: x["score"], reverse=True)

    # Save to CSV
    df = pd.DataFrame(unique_results)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"reddit_networking_research_{timestamp}.csv"
    df.to_csv(filename, index=False, encoding="utf-8-sig")

    print(f"\n✅ Saved to {filename}")

    # Summary stats
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total unique posts/comments: {len(unique_results)}")
    print(f"Posts: {len([r for r in unique_results if r['type'] == 'post'])}")
    print(f"Comments: {len([r for r in unique_results if r['type'] == 'comment'])}")

    print(f"\nBy subreddit:")
    sub_counts = {}
    for r in unique_results:
        sub_counts[r["subreddit"]] = sub_counts.get(r["subreddit"], 0) + 1
    for sub, count in sorted(sub_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  r/{sub}: {count}")

    print(f"\nAuto-tagged pain points:")
    tag_counts = {}
    for r in unique_results:
        if r["auto_tags"]:
            for tag in r["auto_tags"].split("|"):
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
    for tag, count in sorted(tag_counts.items(), key=lambda x: x[1], reverse=True):
        print(f"  {tag}: {count}")

    print(f"\nTop 10 highest-scored results:")
    for r in unique_results[:10]:
        print(f"  [{r['score']:>4} pts] r/{r['subreddit']}: {r['title'][:70]}")

    print(f"\n💡 Next steps:")
    print(f"  1. Open {filename} in Google Sheets or Excel")
    print(f"  2. Review the auto_tags column — correct any mis-tags")
    print(f"  3. Add your own tags in the manual_tags column")
    print(f"  4. Add observations in the notes column")
    print(f"  5. Filter by auto_tags to see pain point clusters")


if __name__ == "__main__":
    main()