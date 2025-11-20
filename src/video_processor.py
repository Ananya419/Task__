"""
YouTube Video Processor Module
Handles video URL validation, transcript extraction, and batch processing
"""

import re
from typing import List, Dict, Optional, Tuple
from urllib.parse import urlparse, parse_qs
import logging

from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import (
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable
)
from pytube import YouTube

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VideoProcessor:
    """Handles YouTube video processing and transcript extraction"""

    @staticmethod
    def extract_video_id(url: str) -> Optional[str]:
        """
        Extract video ID from various YouTube URL formats

        Supported formats:
        - https://www.youtube.com/watch?v=VIDEO_ID
        - https://youtu.be/VIDEO_ID
        - https://www.youtube.com/embed/VIDEO_ID
        - https://www.youtube.com/v/VIDEO_ID

        Args:
            url: YouTube video URL

        Returns:
            Video ID or None if invalid
        """
        # Pattern 1: youtube.com/watch?v=VIDEO_ID
        pattern1 = r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/embed\/|youtube\.com\/v\/)([a-zA-Z0-9_-]{11})'
        match = re.search(pattern1, url)

        if match:
            return match.group(1)

        # Pattern 2: Using urlparse for query parameters
        try:
            parsed_url = urlparse(url)
            if parsed_url.hostname in ['www.youtube.com', 'youtube.com', 'm.youtube.com']:
                if parsed_url.path == '/watch':
                    query_params = parse_qs(parsed_url.query)
                    return query_params.get('v', [None])[0]
            elif parsed_url.hostname in ['youtu.be']:
                return parsed_url.path[1:]
        except Exception as e:
            logger.error(f"Error parsing URL: {e}")

        return None

    @staticmethod
    def validate_url(url: str) -> bool:
        """
        Validate if the URL is a valid YouTube URL

        Args:
            url: URL to validate

        Returns:
            True if valid, False otherwise
        """
        video_id = VideoProcessor.extract_video_id(url)
        return video_id is not None and len(video_id) == 11

    @staticmethod
    def get_video_metadata(url: str) -> Optional[Dict[str, str]]:
        """
        Get video metadata using pytube

        Args:
            url: YouTube video URL

        Returns:
            Dictionary containing video metadata
        """
        try:
            yt = YouTube(url)
            metadata = {
                'title': yt.title,
                'author': yt.author,
                'length': yt.length,
                'views': yt.views,
                'description': yt.description,
                'publish_date': str(yt.publish_date) if yt.publish_date else None,
                'thumbnail_url': yt.thumbnail_url
            }
            return metadata
        except Exception as e:
            logger.warning(f"Could not fetch metadata with pytube: {e}")
            # Return basic metadata with video ID
            video_id = VideoProcessor.extract_video_id(url)
            return {
                'title': f'YouTube Video {video_id}',
                'author': 'Unknown',
                'length': 0,
                'views': 0,
                'description': '',
                'publish_date': None,
                'thumbnail_url': f'https://img.youtube.com/vi/{video_id}/maxresdefault.jpg'
            }

    @staticmethod
    def get_transcript(video_id: str, languages: List[str] = None) -> Optional[List[Dict]]:
        """
        Get transcript for a YouTube video

        Args:
            video_id: YouTube video ID
            languages: List of preferred language codes (default: ['en'])

        Returns:
            List of transcript segments or None if unavailable
        """
        if languages is None:
            languages = ['en']

        try:
            # Create API instance and fetch transcript
            api = YouTubeTranscriptApi()
            transcript_data = api.fetch(video_id, languages=tuple(languages))

            # Convert snippets to list of dicts
            transcript = [
                {
                    'text': snippet.text,
                    'start': snippet.start,
                    'duration': snippet.duration
                }
                for snippet in transcript_data.snippets
            ]
            return transcript

        except NoTranscriptFound:
            logger.warning(f"No transcript found in languages: {languages}")
            # Try with default English
            try:
                api = YouTubeTranscriptApi()
                transcript_data = api.fetch(video_id, languages=('en',))
                transcript = [
                    {
                        'text': snippet.text,
                        'start': snippet.start,
                        'duration': snippet.duration
                    }
                    for snippet in transcript_data.snippets
                ]
                return transcript
            except Exception:
                pass

        except TranscriptsDisabled:
            logger.error(f"Transcripts are disabled for video: {video_id}")
        except VideoUnavailable:
            logger.error(f"Video is unavailable: {video_id}")
        except Exception as e:
            logger.error(f"Error fetching transcript: {e}")

        return None

    @staticmethod
    def format_transcript(transcript: List[Dict]) -> str:
        """
        Format transcript segments into readable text

        Args:
            transcript: List of transcript segments

        Returns:
            Formatted transcript text
        """
        if not transcript:
            return ""

        formatted_text = []
        for segment in transcript:
            text = segment.get('text', '').strip()
            if text:
                formatted_text.append(text)

        return ' '.join(formatted_text)

    @staticmethod
    def get_transcript_with_timestamps(transcript: List[Dict]) -> List[Dict[str, any]]:
        """
        Get transcript with formatted timestamps

        Args:
            transcript: List of transcript segments

        Returns:
            List of segments with formatted timestamps
        """
        if not transcript:
            return []

        formatted_segments = []
        for segment in transcript:
            start_time = segment.get('start', 0)
            duration = segment.get('duration', 0)
            text = segment.get('text', '').strip()

            # Format timestamp as HH:MM:SS
            hours = int(start_time // 3600)
            minutes = int((start_time % 3600) // 60)
            seconds = int(start_time % 60)

            timestamp = f"{hours:02d}:{minutes:02d}:{seconds:02d}"

            formatted_segments.append({
                'timestamp': timestamp,
                'start_seconds': start_time,
                'duration': duration,
                'text': text
            })

        return formatted_segments

    @staticmethod
    def process_video(url: str, languages: List[str] = None) -> Tuple[Optional[Dict], Optional[str], Optional[List[Dict]]]:
        """
        Complete video processing: validation, metadata, and transcript extraction

        Args:
            url: YouTube video URL
            languages: List of preferred language codes

        Returns:
            Tuple of (metadata, formatted_transcript, transcript_with_timestamps)
        """
        # Validate URL
        if not VideoProcessor.validate_url(url):
            logger.error(f"Invalid YouTube URL: {url}")
            return None, None, None

        # Extract video ID
        video_id = VideoProcessor.extract_video_id(url)
        if not video_id:
            logger.error("Could not extract video ID")
            return None, None, None

        # Get metadata
        metadata = VideoProcessor.get_video_metadata(url)
        if not metadata:
            logger.warning("Could not fetch video metadata")

        # Get transcript
        transcript = VideoProcessor.get_transcript(video_id, languages)
        if not transcript:
            logger.error("Could not fetch transcript")
            return metadata, None, None

        # Format transcript
        formatted_transcript = VideoProcessor.format_transcript(transcript)
        transcript_with_timestamps = VideoProcessor.get_transcript_with_timestamps(transcript)

        return metadata, formatted_transcript, transcript_with_timestamps

    @staticmethod
    def process_multiple_videos(urls: List[str], languages: List[str] = None) -> List[Dict]:
        """
        Process multiple videos in batch

        Args:
            urls: List of YouTube video URLs
            languages: List of preferred language codes

        Returns:
            List of processing results for each video
        """
        results = []

        for i, url in enumerate(urls, 1):
            logger.info(f"Processing video {i}/{len(urls)}: {url}")

            metadata, formatted_transcript, transcript_with_timestamps = VideoProcessor.process_video(url, languages)

            result = {
                'url': url,
                'success': formatted_transcript is not None,
                'metadata': metadata,
                'transcript': formatted_transcript,
                'transcript_with_timestamps': transcript_with_timestamps
            }

            results.append(result)

        return results

    @staticmethod
    def extract_playlist_id(url: str) -> Optional[str]:
        """
        Extract playlist ID from YouTube playlist URL

        Args:
            url: YouTube playlist URL

        Returns:
            Playlist ID or None if invalid
        """
        try:
            parsed_url = urlparse(url)
            if 'list' in parse_qs(parsed_url.query):
                return parse_qs(parsed_url.query)['list'][0]
        except Exception as e:
            logger.error(f"Error extracting playlist ID: {e}")

        return None
