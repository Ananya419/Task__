"""
Playlist Processor Module (Bonus Feature)
Handles YouTube playlist processing and batch summarization
"""

import logging
from typing import List, Dict, Optional
from pytube import Playlist
from src.video_processor import VideoProcessor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PlaylistProcessor:
    """Handles YouTube playlist processing"""

    @staticmethod
    def extract_playlist_videos(playlist_url: str) -> Optional[List[str]]:
        """
        Extract all video URLs from a playlist

        Args:
            playlist_url: YouTube playlist URL

        Returns:
            List of video URLs or None if failed
        """
        try:
            playlist = Playlist(playlist_url)
            video_urls = list(playlist.video_urls)

            logger.info(f"Found {len(video_urls)} videos in playlist")
            return video_urls

        except Exception as e:
            logger.error(f"Error extracting playlist videos: {e}")
            return None

    @staticmethod
    def get_playlist_metadata(playlist_url: str) -> Optional[Dict[str, any]]:
        """
        Get playlist metadata

        Args:
            playlist_url: YouTube playlist URL

        Returns:
            Dictionary containing playlist metadata
        """
        try:
            playlist = Playlist(playlist_url)

            metadata = {
                'title': playlist.title,
                'owner': playlist.owner,
                'video_count': len(playlist.video_urls),
                'playlist_url': playlist_url
            }

            return metadata

        except Exception as e:
            logger.error(f"Error getting playlist metadata: {e}")
            return None

    @staticmethod
    def process_playlist(
        playlist_url: str,
        languages: List[str] = None,
        max_videos: int = None
    ) -> Dict[str, any]:
        """
        Process entire playlist

        Args:
            playlist_url: YouTube playlist URL
            languages: List of preferred language codes
            max_videos: Maximum number of videos to process (None for all)

        Returns:
            Dictionary containing playlist processing results
        """
        logger.info(f"Processing playlist: {playlist_url}")

        # Get playlist metadata
        playlist_metadata = PlaylistProcessor.get_playlist_metadata(playlist_url)
        if not playlist_metadata:
            logger.error("Failed to get playlist metadata")
            return {
                'success': False,
                'error': 'Failed to get playlist metadata'
            }

        # Extract video URLs
        video_urls = PlaylistProcessor.extract_playlist_videos(playlist_url)
        if not video_urls:
            logger.error("Failed to extract playlist videos")
            return {
                'success': False,
                'error': 'Failed to extract playlist videos'
            }

        # Limit number of videos if specified
        if max_videos:
            video_urls = video_urls[:max_videos]
            logger.info(f"Limited to first {max_videos} videos")

        # Process each video
        results = VideoProcessor.process_multiple_videos(video_urls, languages)

        # Compile results
        success_count = sum(1 for r in results if r['success'])
        failed_count = len(results) - success_count

        return {
            'success': True,
            'playlist_metadata': playlist_metadata,
            'total_videos': len(video_urls),
            'processed_videos': len(results),
            'successful': success_count,
            'failed': failed_count,
            'results': results
        }

    @staticmethod
    def generate_playlist_summary_report(
        playlist_results: Dict[str, any]
    ) -> str:
        """
        Generate a summary report for playlist processing

        Args:
            playlist_results: Results from process_playlist

        Returns:
            Formatted summary report
        """
        if not playlist_results.get('success'):
            return f"Playlist processing failed: {playlist_results.get('error', 'Unknown error')}"

        metadata = playlist_results.get('playlist_metadata', {})
        report = []

        report.append("="*70)
        report.append("PLAYLIST PROCESSING REPORT")
        report.append("="*70)
        report.append(f"Playlist: {metadata.get('title', 'Unknown')}")
        report.append(f"Owner: {metadata.get('owner', 'Unknown')}")
        report.append(f"Total Videos: {playlist_results.get('total_videos', 0)}")
        report.append("")
        report.append("Processing Results:")
        report.append(f"  Successfully processed: {playlist_results.get('successful', 0)}")
        report.append(f"  Failed: {playlist_results.get('failed', 0)}")
        report.append("")

        # List successful videos
        successful_videos = [r for r in playlist_results.get('results', []) if r['success']]
        if successful_videos:
            report.append("Successfully Processed Videos:")
            for i, result in enumerate(successful_videos, 1):
                title = result.get('metadata', {}).get('title', 'Unknown')
                report.append(f"  {i}. {title}")
            report.append("")

        # List failed videos
        failed_videos = [r for r in playlist_results.get('results', []) if not r['success']]
        if failed_videos:
            report.append("Failed Videos:")
            for i, result in enumerate(failed_videos, 1):
                url = result.get('url', 'Unknown')
                report.append(f"  {i}. {url}")
            report.append("")

        report.append("="*70)

        return '\n'.join(report)
