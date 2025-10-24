import pandas as pd
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from datetime import datetime
import os
import nltk
nltk.download('stopwords')
from dotenv import load_dotenv
import requests
import json
from configparser import ConfigParser
import re

load_dotenv()
api_key = os.getenv("YOUTUBE_API_KEY")
channel_id = ["Fireship"]
base_url = "https://youtube.googleapis.com/youtube/v3/channels"
VIDEOS_FILE = "videos.csv"
COMMENTS_FILE = "comments.csv"
CREDENTIALS_FILE = 'credentials.ini'
START_DATE = datetime(2020, 1, 1)
END_DATE = datetime(2025, 10, 22)
KEYWORDS =["Software"]
    # You can use functin get_channel_info() to extract the channel ID of a sample video from a news publisher ...
CHANNELS = {
    'UCsBjURrPoezykLs9EqgamOA' : 'Fireship'
}
MAX_VIDEOS = 50 # the maximum number of video that should be returned for each request. Acceptable values are 0 to 50
QUERY= f"intitle:{','.join(KEYWORDS)}"
# def get_playlist_id(channel_id):
#     try:
#         response = requests.get(base_url, params=params)
#         response.raise_for_status()  
#         data = response.json()
#         print("API Response:")
#         print(json.dumps(data, indent=4))
#         return data['items'][0]['contentDetails']['relatedPlaylists']['uploads']
#     except requests.exceptions.RequestException as e:
#         print(f"Error making API request: {e}")
#         if hasattr(e, 'response') and e.response is not None:
#             print(f"Status code: {e.response.status_code}")
#             print(f"Response: {e.response.text}")
#         return None

def load_credentials():
    try:
        config = ConfigParser(interpolation=None)
        config.read(CREDENTIALS_FILE)
        developer_key = config.get('credentials_youtube', 'developer_key', fallback=None)
        service_name = config.get('credentials_youtube', 'youtube_api_service_name', fallback=None)
        service_version = config.get('credentials_youtube', 'youtube_api_version', fallback=None)
        if not developer_key or not service_name or not service_version:
            raise ValueError("Invalid credentials file")

        return {
            'developer_key' : developer_key,
            'service_name' : service_name,
            'service_version' : service_version
        }
    except Exception as e:
        raise ValueError("Failed to load credentials: {}".format(str(e)))

def get_channel_videos(channel_ids, start_date, end_date, query, video_categories={}, max_videos=10):
    df_list = []
    for channel_id in channel_ids: 
        print(f"-> collecting videos for channel: {CHANNELS[channel_id]}")
        try:
            request = youtube.search().list(
                part="snippet",
                type='video',
                channelId=channel_id,
                maxResults=max_videos,
                q=query,
                publishedAfter=start_date.strftime("%Y-%m-%dT%H:%M:%SZ"),
                publishedBefore=end_date.strftime("%Y-%m-%dT%H:%M:%SZ")
            )
            response = request.execute()
            videos = response['items']
            data = []
            for video in videos:
                video_id = video['id']['videoId']
                video_details = youtube.videos().list(
                    part="snippet,statistics,contentDetails",
                    id=video_id
                ).execute()
                video_data = {
                    'video_id' : video_id,
                    'channel_id' : channel_id,
                    'video_title': video_details['items'][0]['snippet']['title'],
                    'channel_title': video_details['items'][0]['snippet']['channelTitle'],
                    'category_name': video_categories.get(str(video_details['items'][0]['snippet']['categoryId']), 'Unknown'),
                    'live_upcoming_none' : video_details['items'][0]['snippet']['liveBroadcastContent'],
                    'view_count': video_details['items'][0]['statistics'].get('viewCount', 0),
                    'like_count': video_details['items'][0]['statistics'].get('likeCount', 0),
                    'dislike_count': video_details['items'][0]['statistics'].get('dislikeCount', 0),
                    'comment_count': video_details['items'][0]['statistics'].get('commentCount', 0),
                    'published_at': video_details['items'][0]['snippet']['publishedAt'],
                    'tags': ','.join(video_details['items'][0]['snippet'].get('tags', [])),
                    'duration': video_details['items'][0]['contentDetails'].get('duration', ''),
                    'definition': video_details['items'][0]['contentDetails'].get('definition', 'unknown'),
                    'caption': video_details['items'][0]['contentDetails'].get('caption', 'false'),
                    'thumbnail' : video_details['items'][0]['snippet']['thumbnails']['default'].get('url'),
                    'url': 'https://www.youtube.com/watch?v={}'.format(video_id)
                }
                data.append(video_data)
            df = pd.DataFrame(data)
            df_list.append(df)
        except HttpError as e:
            print(f'An HTTP error {e.resp.status} occurred:\n{e.content}')
        except Exception as e:
            print(f'An error occurred:\n{str(e)}')
    df_concatenated = pd.concat(df_list, axis=0)
    df_concatenated.to_csv(VIDEOS_FILE, mode='w', index=False)
    return df_concatenated


def save_to_json(df, filename):
    date_str = datetime.today().strftime("%Y-%m-%d")
    output_dir = os.path.join(os.path.dirname(__file__), "data", date_str)
    os.makedirs(output_dir, exist_ok=True)
    file_path = os.path.join(output_dir, f"{filename}.json")
    df.to_json(file_path, orient='records', indent=2)
    print(f"Data saved to: {file_path}")
    return file_path

def clean_data(VIDEOS_FILE):
    # Load videos data
    videos = pd.read_csv(VIDEOS_FILE)

    # Clean videos data
    videos['video_title'] = videos['video_title'].apply(lambda x: re.sub(r'[^\w\s]', '', x) if isinstance(x, str) else x) # remove punctuation
    videos['video_title'] = videos['video_title'].apply(lambda x: re.sub(r'\d+', '', x) if isinstance(x, str) else x) # remove digits
    videos['video_title'] = videos['video_title'].apply(lambda x: x.lower() if isinstance(x, str) else x) # convert to lowercase

    # Save cleaned videos data to new CSV file, replacing the existing file
    videos.to_csv(VIDEOS_FILE, index=False)
    return videos

if __name__ == "__main__":
    try:
        credentials = load_credentials()
        youtube = build(credentials['service_name'], credentials['service_version'],developerKey=credentials['developer_key'])
        response = youtube.videoCategories().list(part='snippet', regionCode='US').execute()
        VIDEO_CATEGORIES = {category['id']: category['snippet']['title'] for category in response['items']}
        print("Getting videos...")
        df_concatenated = get_channel_videos(CHANNELS, START_DATE, END_DATE, QUERY, VIDEO_CATEGORIES)
        print("Saving to JSON...")
        save_to_json(df_concatenated, "videos")
        print("Cleaning data...")
        clean_data(VIDEOS_FILE)
    except Exception as e:
        print(f"Error: {e}")