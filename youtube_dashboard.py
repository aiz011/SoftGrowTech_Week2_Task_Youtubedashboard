
import os

import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime

# --- SETTINGS ---
st.set_page_config(page_title="YouTube Data Dashboard", page_icon="📺", layout="wide")

# --- UI Sidebar ---
st.sidebar.header("Configuration")
# API key is never hardcoded: it comes from the YOUTUBE_API_KEY
# environment variable / Streamlit secrets, or the sidebar password field.
_default_key = os.environ.get("YOUTUBE_API_KEY", "")
if not _default_key:
    try:
        _default_key = st.secrets.get("YOUTUBE_API_KEY", "")
    except Exception:
        _default_key = ""
api_key = st.sidebar.text_input(
    "YouTube API Key", type="password", value=_default_key,
    help="Get a free key from Google Cloud Console (YouTube Data API v3). "
         "Your key stays in your session and is never stored.")
channel_id = st.sidebar.text_input("YouTube Channel ID", help="e.g., UC_x5XG1OV2P6uZZ5FSM9Ttw (Google Developers)")

# --- HELPER FUNCTIONS ---
@st.cache_data(ttl=3600)
def get_channel_stats(api_key, channel_id):
    url = f"https://www.googleapis.com/youtube/v3/channels?part=snippet,statistics&id={channel_id}&key={api_key}"
    response = requests.get(url)
    if response.status_code == 200:
        data = response.json()
        if 'items' in data and len(data['items']) > 0:
            item = data['items'][0]
            return {
                "Title": item["snippet"]["title"],
                "Description": item["snippet"]["description"],
                "PublishedAt": item["snippet"]["publishedAt"],
                "Subscribers": int(item["statistics"].get("subscriberCount", 0)),
                "TotalViews": int(item["statistics"].get("viewCount", 0)),
                "TotalVideos": int(item["statistics"].get("videoCount", 0))
            }
        else:
            return {"error": "Channel not found."}
    else:
        return {"error": f"API Error: {response.status_code} - {response.text}"}

@st.cache_data(ttl=3600)
def get_channel_videos(api_key, channel_id, max_results=50):
    # First get the uploads playlist ID
    url = f"https://www.googleapis.com/youtube/v3/channels?part=contentDetails&id={channel_id}&key={api_key}"
    response = requests.get(url)
    
    if response.status_code != 200:
        return pd.DataFrame(), f"Error fetching playlist ID: {response.text}"
        
    data = response.json()
    if 'items' not in data or len(data['items']) == 0:
         return pd.DataFrame(), "Could not find uploads playlist."
         
    uploads_playlist_id = data['items'][0]['contentDetails']['relatedPlaylists']['uploads']
    
    # Fetch videos from the playlist
    videos_url = f"https://www.googleapis.com/youtube/v3/playlistItems?part=snippet&playlistId={uploads_playlist_id}&maxResults={max_results}&key={api_key}"
    videos_response = requests.get(videos_url)
    
    if videos_response.status_code != 200:
        return pd.DataFrame(), f"Error fetching videos: {videos_response.text}"
        
    videos_data = videos_response.json()
    video_ids = []
    video_titles = []
    published_dates = []
    
    for item in videos_data.get('items', []):
        video_ids.append(item['snippet']['resourceId']['videoId'])
        video_titles.append(item['snippet']['title'])
        published_dates.append(item['snippet']['publishedAt'])
        
    if not video_ids:
        return pd.DataFrame(), "No videos found."
        
    # Fetch detailed video stats
    stats_url = f"https://www.googleapis.com/youtube/v3/videos?part=statistics&id={','.join(video_ids)}&key={api_key}"
    stats_response = requests.get(stats_url)
    
    if stats_response.status_code != 200:
         return pd.DataFrame(), f"Error fetching video statistics: {stats_response.text}"
         
    stats_data = stats_response.json()
    
    video_stats = []
    for i, item in enumerate(stats_data.get('items', [])):
        stats = item.get('statistics', {})
        video_stats.append({
            "Video ID": video_ids[i],
            "Title": video_titles[i],
            "Published At": pd.to_datetime(published_dates[i]),
            "Views": int(stats.get('viewCount', 0)),
            "Likes": int(stats.get('likeCount', 0)),
            "Comments": int(stats.get('commentCount', 0))
        })
        
    df = pd.DataFrame(video_stats)
    return df, None

# --- MAIN APP ---
st.title("📺 YouTube Data Dashboard")
st.markdown("Analyze YouTube channel metrics and video performance.")

if not api_key:
    st.info("Please enter your YouTube API Key in the sidebar to get started.")
elif not channel_id:
    st.info("Please enter a YouTube Channel ID to fetch data.")
else:
    with st.spinner("Fetching data from YouTube API..."):
        # Fetch Channel Stats
        channel_stats = get_channel_stats(api_key, channel_id)
        
        if "error" in channel_stats:
            st.error(channel_stats["error"])
        else:
            # Display Channel Info
            st.subheader(f"Dashboard for: {channel_stats['Title']}")
            
            # KPIs
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Total Subscribers", f"{channel_stats['Subscribers']:,}")
            with col2:
                st.metric("Total Views", f"{channel_stats['TotalViews']:,}")
            with col3:
                st.metric("Total Videos", f"{channel_stats['TotalVideos']:,}")
                
            st.divider()
            
            # Fetch Videos
            max_vids = st.sidebar.slider("Number of recent videos to analyze", min_value=10, max_value=50, value=25)
            df_videos, error = get_channel_videos(api_key, channel_id, max_results=max_vids)
            
            if error:
                st.error(error)
            elif not df_videos.empty:
                # Video Analysis Section
                st.subheader("Recent Video Performance Insights")
                
                # --- Top Videos Bar Chart ---
                st.markdown("### Top Videos by Views")
                top_n = st.slider("Select Top N Videos to View", min_value=5, max_value=max_vids, value=10)
                df_top = df_videos.nlargest(top_n, "Views").sort_values("Views", ascending=True) # Sort to display largest on top in horizontal bar
                fig_bar = px.bar(
                    df_top, x="Views", y="Title", orientation='h',
                    hover_data=["Likes", "Comments"],
                    title=f"Top {top_n} Most Viewed Videos (Recent {max_vids})",
                    color="Views", color_continuous_scale="Viridis"
                )
                fig_bar.update_layout(yaxis={'categoryorder':'total ascending'}, showlegend=False)
                st.plotly_chart(fig_bar, use_container_width=True)
                
                # --- Trend Line Graph ---
                st.markdown("### View Trends Over Time")
                # Sort by date for chronological line plot
                df_chronological = df_videos.sort_values("Published At")
                fig_line = px.line(
                    df_chronological, x="Published At", y="Views",
                    hover_data=["Title"], markers=True,
                    title="Video Views by Publish Date",
                    labels={"Published At": "Publish Date", "Views": "View Count"}
                )
                st.plotly_chart(fig_line, use_container_width=True)
                
                # --- Engagement Scatter Plot ---
                st.markdown("### Engagement vs. Views")
                metric_y = st.radio("Select Engagement Metric", ["Likes", "Comments"], horizontal=True)
                fig_scatter = px.scatter(
                    df_videos, x="Views", y=metric_y,
                    size="Views", color="Views", hover_name="Title",
                    title=f"Views vs. {metric_y}",
                    log_x=True, log_y=True # Use log scale for better distribution visualization
                )
                st.plotly_chart(fig_scatter, use_container_width=True)
                
                # --- Raw Data Table ---
                st.markdown("### Raw Video Data")
                st.dataframe(
                    df_videos.style.format({
                        "Views": "{:,}",
                        "Likes": "{:,}",
                        "Comments": "{:,}"
                    }),
                    use_container_width=True,
                    hide_index=True
                )
            else:
                 st.warning("No video data could be retrieved or processed.")
