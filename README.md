# Reddit Networking Research Scraper — Setup Guide

## No API credentials needed!

This scraper uses Reddit's public `.json` endpoints. No app registration, no approval process, no waiting.

## Quick Start

### 1. Install dependencies
```bash
pip install requests pandas
```

### 2. Run it
```bash
python reddit_network_scraper.py
```

That's it. The script will take roughly 30–45 minutes to run through all 11 subreddits × 15 search queries (it intentionally adds delays between requests to avoid getting rate-limited).

## What you get

A CSV file with these columns:

| Column | What it is |
|--------|-----------|
| type | "post" or "comment" |
| subreddit | Which subreddit it came from |
| title | Post title (comments show "Re: [title]") |
| text | The actual content |
| score | Upvotes — higher = more people resonated with it |
| num_comments | Comment count (for posts) |
| url | Direct link to the post/comment |
| created_utc | When it was posted |
| search_query | Which search query found this result |
| auto_tags | Automatically detected pain point categories |
| manual_tags | Empty — for you to add your own tags |
| notes | Empty — for your observations |

## Auto-tag categories

The scraper automatically tags content with these pain point categories:

- **forget_to_follow_up** — mentions of forgetting or not following up
- **dont_know_what_to_say** — uncertainty about messaging
- **lose_track_of_contacts** — losing contact info or forgetting people
- **feels_awkward** — social discomfort with networking
- **feels_transactional** — networking feeling slimy or selfish
- **no_time** — too busy to maintain connections
- **dont_know_who_matters** — unsure who to prioritize
- **tool_or_system_mentioned** — references to spreadsheets, CRMs, apps, etc.

## How to analyze the results

1. **Open the CSV in Google Sheets**
2. **Sort by auto_tags** to see clusters of similar pain points
3. **Sort by score (descending)** to find the most resonant posts — high upvotes mean lots of people relate
4. **Filter by subreddit** to see if pain points differ across demographics (CS students vs finance vs general)
5. **Read the tool_or_system_mentioned** tagged posts carefully — these tell you what students are currently trying and where it fails
6. **Add your own manual_tags and notes** as you read through

## Customization

You can adjust these settings near the top of the script:

- `SUBREDDITS` — add or remove subreddits to search
- `SEARCH_QUERIES` — add new search terms
- `POSTS_PER_QUERY` — max 25 per request (Reddit's limit for .json endpoints)
- `COMMENTS_PER_POST` — grab more or fewer comments per post
- `MIN_POST_SCORE` / `MIN_COMMENT_SCORE` — raise to filter out low-quality content
- `REQUEST_DELAY_MIN` / `REQUEST_DELAY_MAX` — increase if you're getting rate-limited (429 errors)
- `PAIN_POINT_TAGS` — add new keyword patterns for auto-tagging

## Troubleshooting

**Getting lots of 429 (rate limited) errors?**
Increase `REQUEST_DELAY_MIN` and `REQUEST_DELAY_MAX` (try 4.0 and 7.0).

**Getting 403 (forbidden) errors on certain subreddits?**
Some subreddits block non-authenticated scraping. The script will skip these automatically.

**Script is too slow?**
Reduce the number of subreddits or search queries. You can also set `COMMENTS_PER_POST = 0` to skip comment fetching (much faster but you lose comment data).

## How it works

Reddit serves JSON data when you append `.json` to any URL:
- `https://www.reddit.com/r/cscareerquestions/search.json?q=networking` — search results
- `https://www.reddit.com/r/cscareerquestions/comments/abc123.json` — post + comments

The script hits these endpoints with polite delays between requests, parses the JSON, auto-tags for pain points, and exports everything to CSV.