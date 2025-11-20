"""
YouTube Video Summarizer - Main Application
CLI tool for summarizing YouTube videos using LangChain and Gemini API
"""

import sys
import argparse
import logging
from pathlib import Path
from typing import List, Optional

from src.config import Config
from src.video_processor import VideoProcessor
from src.summarizer import VideoSummarizer
from src.formatters import OutputFormatter

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def setup_argparser() -> argparse.ArgumentParser:
    """Setup command line argument parser"""
    parser = argparse.ArgumentParser(
        description='YouTube Video Summarizer - Generate comprehensive summaries from YouTube videos',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Summarize a single video
  python main.py -u "https://www.youtube.com/watch?v=VIDEO_ID"

  # Summarize multiple videos
  python main.py -u "URL1" "URL2" "URL3"

  # Specify output format
  python main.py -u "URL" -f json

  # Export all formats
  python main.py -u "URL" -f all

  # Specify output directory
  python main.py -u "URL" -o custom_output/

  # Use specific language
  python main.py -u "URL" -l es
        """
    )

    parser.add_argument(
        '-u', '--url',
        nargs='+',
        required=True,
        help='YouTube video URL(s) to summarize'
    )

    parser.add_argument(
        '-f', '--format',
        choices=['markdown', 'json', 'pdf', 'newsletter', 'all'],
        default=Config.DEFAULT_OUTPUT_FORMAT,
        help='Output format (default: markdown)'
    )

    parser.add_argument(
        '-o', '--output',
        default=Config.OUTPUT_DIRECTORY,
        help='Output directory (default: outputs/)'
    )

    parser.add_argument(
        '-l', '--language',
        nargs='+',
        default=['en'],
        help='Preferred transcript language(s) (default: en)'
    )

    parser.add_argument(
        '--model',
        default=Config.GEMINI_MODEL,
        help=f'Gemini model to use (default: {Config.GEMINI_MODEL})'
    )

    parser.add_argument(
        '--temperature',
        type=float,
        default=Config.TEMPERATURE,
        help=f'Temperature for generation (default: {Config.TEMPERATURE})'
    )

    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    parser.add_argument(
        '--config',
        action='store_true',
        help='Display current configuration and exit'
    )

    return parser


def process_single_video(
    url: str,
    summarizer: VideoSummarizer,
    languages: List[str],
    output_format: str,
    output_dir: str
) -> bool:
    """
    Process a single video

    Args:
        url: YouTube video URL
        summarizer: VideoSummarizer instance
        languages: List of preferred languages
        output_format: Desired output format
        output_dir: Output directory

    Returns:
        True if successful, False otherwise
    """
    logger.info(f"Processing video: {url}")

    # Step 1: Extract transcript and metadata
    logger.info("Extracting video transcript and metadata...")
    metadata, transcript, transcript_with_timestamps = VideoProcessor.process_video(url, languages)

    if not transcript:
        logger.error("Failed to extract transcript")
        return False

    logger.info(f"Successfully extracted transcript ({len(transcript)} characters)")

    # Step 2: Generate summary
    logger.info("Generating summary with AI...")
    try:
        summary_data = summarizer.generate_complete_summary(
            transcript,
            metadata,
            transcript_with_timestamps
        )
    except Exception as e:
        logger.error(f"Failed to generate summary: {e}")
        return False

    # Step 3: Format and export
    logger.info(f"Exporting summary in {output_format} format...")

    video_title = metadata.get('title', 'video_summary')
    base_filename = OutputFormatter._clean_filename(video_title)

    try:
        if output_format == 'all':
            output_paths = OutputFormatter.export_all_formats(
                summary_data,
                base_filename,
                output_dir
            )
            logger.info(f"Successfully exported {len(output_paths)} files:")
            for format_type, path in output_paths.items():
                logger.info(f"  {format_type}: {path}")
        else:
            # Export single format
            if output_format == 'markdown':
                content = OutputFormatter.format_markdown(summary_data)
                output_path = Path(output_dir) / f"{base_filename}.md"
                OutputFormatter.save_to_file(content, str(output_path))

            elif output_format == 'json':
                content = OutputFormatter.format_json(summary_data)
                output_path = Path(output_dir) / f"{base_filename}.json"
                OutputFormatter.save_to_file(content, str(output_path))

            elif output_format == 'newsletter':
                content = OutputFormatter.format_newsletter(summary_data)
                output_path = Path(output_dir) / f"{base_filename}_newsletter.txt"
                OutputFormatter.save_to_file(content, str(output_path))

            elif output_format == 'pdf':
                output_path = Path(output_dir) / f"{base_filename}.pdf"
                OutputFormatter.generate_pdf(summary_data, str(output_path))

            logger.info(f"Successfully exported: {output_path}")

        return True

    except Exception as e:
        logger.error(f"Failed to export summary: {e}")
        return False


def main():
    """Main application entry point"""
    parser = setup_argparser()
    args = parser.parse_args()

    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Display config if requested
    if args.config:
        Config.display_config()
        return 0

    # Validate configuration
    if not Config.validate():
        logger.error("Configuration validation failed")
        logger.info("Please check your .env file and ensure GEMINI_API_KEY is set")
        return 1

    # Initialize summarizer
    try:
        summarizer = VideoSummarizer(
            api_key=Config.GEMINI_API_KEY,
            model_name=args.model,
            temperature=args.temperature,
            max_tokens=Config.MAX_OUTPUT_TOKENS
        )
    except Exception as e:
        logger.error(f"Failed to initialize summarizer: {e}")
        return 1

    # Process video(s)
    urls = args.url
    success_count = 0
    total_count = len(urls)

    logger.info(f"Starting to process {total_count} video(s)...")

    for i, url in enumerate(urls, 1):
        logger.info(f"\n{'='*60}")
        logger.info(f"Processing video {i}/{total_count}")
        logger.info(f"{'='*60}\n")

        if process_single_video(url, summarizer, args.language, args.format, args.output):
            success_count += 1
        else:
            logger.error(f"Failed to process video: {url}")

    # Summary
    logger.info(f"\n{'='*60}")
    logger.info(f"Processing complete!")
    logger.info(f"Successfully processed: {success_count}/{total_count} videos")
    logger.info(f"{'='*60}\n")

    return 0 if success_count == total_count else 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        logger.info("\nOperation cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)
