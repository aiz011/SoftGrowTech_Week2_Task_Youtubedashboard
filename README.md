# YouTube Data Dashboard

A Streamlit-based dashboard that analyses any YouTube channel in real time
using the **YouTube Data API v3**. Enter an API key and a Channel ID to see
key metrics and interactive charts.

## Features
- Channel statistics: subscribers, total views, video count
- Video-level metrics such as views and engagement
- Interactive Plotly charts for channel insights
- Cached API responses (1 hour) to save quota

## Tech stack
Python - Streamlit - Pandas - Plotly - Requests - YouTube Data API v3

## How to run
```bash
pip install streamlit pandas plotly requests
streamlit run youtube_dashboard.py
```
You need a free YouTube Data API v3 key from the
[Google Cloud Console](https://console.cloud.google.com/).

> Security: keep your API key private. Prefer entering it in the sidebar or
> loading it from an environment variable / Streamlit secrets - never commit
> a real key to GitHub.

## Author
**Muhammad Aiz** ([@aiz011](https://github.com/aiz011)) - BS Data Science

## Licence
MIT - see [LICENSE](LICENSE).
