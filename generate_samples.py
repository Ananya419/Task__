"""
Sample Generation Script
Generates sample summaries for testing and demonstration
"""

import os
import sys
import logging
from pathlib import Path

from src.config import Config
from src.video_processor import VideoProcessor
from src.summarizer import VideoSummarizer
from src.formatters import OutputFormatter

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Sample videos covering different categories
SAMPLE_VIDEOS = {
    'educational': [
        {
            'url': 'https://www.youtube.com/watch?v=aircAruvnKk',
            'title': 'Neural Networks Explained',
            'description': 'Educational video about neural networks by 3Blue1Brown'
        },
        {
            'url': 'https://www.youtube.com/watch?v=Ilg3gGewQ5U',
            'title': 'What is Consciousness?',
            'description': 'Educational philosophy video by Kurzgesagt'
        },
        {
            'url': 'https://www.youtube.com/watch?v=azRndSY0m_8',
            'title': 'How Computers Work',
            'description': 'Technical educational content about computer fundamentals'
        }
    ],
    'technical': [
        {
            'url': 'https://www.youtube.com/watch?v=PkZNo7MFNFg',
            'title': 'Python Tutorial for Beginners',
            'description': 'Programming tutorial by freeCodeCamp'
        },
        {
            'url': 'https://www.youtube.com/watch?v=YYXdXT2l-Gg',
            'title': 'Git and GitHub',
            'description': 'Version control tutorial'
        },
        {
            'url': 'https://www.youtube.com/watch?v=Q33KBiDriJY',
            'title': 'React Tutorial',
            'description': 'Web development framework tutorial'
        }
    ],
    'entertainment': [
        {
            'url': 'https://www.youtube.com/watch?v=BgGcuoqVbzU',
            'title': 'TED Talk - Innovation',
            'description': 'Inspirational TED talk'
        },
        {
            'url': 'https://www.youtube.com/watch?v=20Vy7YtLoKc',
            'title': 'Documentary Short',
            'description': 'Short documentary format'
        }
    ],
    'business': [
        {
            'url': 'https://www.youtube.com/watch?v=gElfIo6uw4g',
            'title': 'Business Strategy',
            'description': 'Business and entrepreneurship content'
        },
        {
            'url': 'https://www.youtube.com/watch?v=WO99aVbg9F0',
            'title': 'Productivity Tips',
            'description': 'Personal development and productivity'
        }
    ]
}


def generate_category_samples(
    category: str,
    videos: list,
    summarizer: VideoSummarizer,
    output_dir: str = 'samples'
):
    """Generate samples for a specific category"""
    category_dir = os.path.join(output_dir, category)
    Path(category_dir).mkdir(parents=True, exist_ok=True)

    logger.info(f"\n{'='*70}")
    logger.info(f"Generating {category.upper()} samples")
    logger.info(f"{'='*70}\n")

    success_count = 0

    for i, video_info in enumerate(videos, 1):
        logger.info(f"Processing {i}/{len(videos)}: {video_info['title']}")

        url = video_info['url']

        try:
            # Extract transcript and metadata
            metadata, transcript, transcript_with_timestamps = VideoProcessor.process_video(url)

            if not transcript:
                logger.error(f"Failed to extract transcript for: {video_info['title']}")
                continue

            # Generate summary
            summary_data = summarizer.generate_complete_summary(
                transcript,
                metadata,
                transcript_with_timestamps
            )

            # Export in all formats
            base_filename = f"{category}_{i}_{OutputFormatter._clean_filename(video_info['title'])}"
            output_paths = OutputFormatter.export_all_formats(
                summary_data,
                base_filename,
                category_dir
            )

            logger.info(f"Generated {len(output_paths)} files:")
            for format_type, path in output_paths.items():
                logger.info(f"  {format_type}: {path}")

            success_count += 1

        except Exception as e:
            logger.error(f"Error processing {video_info['title']}: {e}")
            continue

    logger.info(f"\nCategory complete: {success_count}/{len(videos)} successful\n")
    return success_count


def generate_all_samples():
    """Generate all sample summaries"""
    logger.info("YouTube Video Summarizer - Sample Generation")
    logger.info("="*70)

    # Validate configuration
    if not Config.validate():
        logger.error("Configuration validation failed")
        logger.error("Please set up your .env file with a valid GEMINI_API_KEY")
        return 1

    # Initialize summarizer
    try:
        summarizer = VideoSummarizer(
            api_key=Config.GEMINI_API_KEY,
            model_name=Config.GEMINI_MODEL,
            temperature=Config.TEMPERATURE,
            max_tokens=Config.MAX_OUTPUT_TOKENS
        )
        logger.info("Summarizer initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize summarizer: {e}")
        return 1

    # Generate samples for each category
    total_success = 0
    total_videos = sum(len(videos) for videos in SAMPLE_VIDEOS.values())

    for category, videos in SAMPLE_VIDEOS.items():
        success = generate_category_samples(category, videos, summarizer)
        total_success += success

    # Final summary
    logger.info("="*70)
    logger.info("SAMPLE GENERATION COMPLETE")
    logger.info("="*70)
    logger.info(f"Total videos processed: {total_success}/{total_videos}")
    logger.info(f"Samples saved in: samples/")
    logger.info("="*70)

    return 0 if total_success > 0 else 1


def list_sample_videos():
    """List all available sample videos"""
    print("\nAvailable Sample Videos:")
    print("="*70)

    for category, videos in SAMPLE_VIDEOS.items():
        print(f"\n{category.upper()}:")
        for i, video in enumerate(videos, 1):
            print(f"  {i}. {video['title']}")
            print(f"     {video['description']}")
            print(f"     URL: {video['url']}")


def generate_custom_samples(urls: list):
    """Generate samples from custom URLs"""
    logger.info("Generating samples from custom URLs")

    # Validate configuration
    if not Config.validate():
        logger.error("Configuration validation failed")
        return 1

    # Initialize summarizer
    try:
        summarizer = VideoSummarizer(
            api_key=Config.GEMINI_API_KEY,
            model_name=Config.GEMINI_MODEL
        )
    except Exception as e:
        logger.error(f"Failed to initialize summarizer: {e}")
        return 1

    # Process each URL
    success_count = 0
    for i, url in enumerate(urls, 1):
        logger.info(f"\nProcessing {i}/{len(urls)}: {url}")

        try:
            metadata, transcript, transcript_with_timestamps = VideoProcessor.process_video(url)

            if not transcript:
                logger.error("Failed to extract transcript")
                continue

            summary_data = summarizer.generate_complete_summary(
                transcript,
                metadata,
                transcript_with_timestamps
            )

            base_filename = f"custom_{i}_{OutputFormatter._clean_filename(metadata.get('title', 'video'))}"
            output_paths = OutputFormatter.export_all_formats(
                summary_data,
                base_filename,
                'samples/custom'
            )

            logger.info(f"Generated {len(output_paths)} files")
            success_count += 1

        except Exception as e:
            logger.error(f"Error: {e}")

    logger.info(f"\nGenerated {success_count}/{len(urls)} samples")
    return 0 if success_count > 0 else 1


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Generate sample video summaries')
    parser.add_argument(
        '--list',
        action='store_true',
        help='List available sample videos'
    )
    parser.add_argument(
        '--custom',
        nargs='+',
        help='Generate samples from custom URLs'
    )
    parser.add_argument(
        '--category',
        choices=list(SAMPLE_VIDEOS.keys()),
        help='Generate samples for specific category only'
    )

    args = parser.parse_args()

    if args.list:
        list_sample_videos()
        sys.exit(0)

    if args.custom:
        sys.exit(generate_custom_samples(args.custom))

    if args.category:
        if not Config.validate():
            sys.exit(1)
        summarizer = VideoSummarizer()
        success = generate_category_samples(
            args.category,
            SAMPLE_VIDEOS[args.category],
            summarizer
        )
        sys.exit(0 if success > 0 else 1)

    # Generate all samples
    sys.exit(generate_all_samples())
