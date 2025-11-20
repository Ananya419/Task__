"""
LangChain Summarization Pipeline with Gemini API
Handles chapter detection, key points, action items, and quote extraction
"""

import os
import logging
from typing import Dict, List, Optional, Any
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.text_splitter import RecursiveCharacterTextSplitter

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VideoSummarizer:
    """Handles video transcript summarization using LangChain and Gemini"""

    def __init__(
        self,
        api_key: str = None,
        model_name: str = "gemini-pro",
        temperature: float = 0.7,
        max_tokens: int = 2048
    ):
        """
        Initialize the summarizer

        Args:
            api_key: Gemini API key (uses env variable if not provided)
            model_name: Name of the Gemini model to use
            temperature: Temperature for generation (0.0 to 1.0)
            max_tokens: Maximum tokens for generation
        """
        self.api_key = api_key or os.getenv('GEMINI_API_KEY')
        if not self.api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")

        self.llm = ChatGoogleGenerativeAI(
            model=model_name,
            google_api_key=self.api_key,
            temperature=temperature,
            max_output_tokens=max_tokens
        )

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=15000,
            chunk_overlap=500,
            length_function=len,
        )

    def _create_summary_chain(self) -> LLMChain:
        """Create the main summary generation chain"""
        template = """
You are an expert at analyzing and summarizing video content. Given a video transcript, create a comprehensive summary.

VIDEO TRANSCRIPT:
{transcript}

VIDEO METADATA:
Title: {title}
Author: {author}
Duration: {duration} seconds

Please provide a detailed summary with the following structure:

1. OVERVIEW: A brief 2-3 sentence summary of the main topic and purpose

2. KEY POINTS: List 5-10 main points discussed in the video, with brief explanations

3. DETAILED SUMMARY: A comprehensive paragraph-form summary of the content

Format your response clearly and concisely.
"""
        prompt = PromptTemplate(
            input_variables=["transcript", "title", "author", "duration"],
            template=template
        )

        return LLMChain(llm=self.llm, prompt=prompt)

    def _create_chapter_chain(self) -> LLMChain:
        """Create chain for chapter/section detection"""
        template = """
Analyze this video transcript and identify distinct chapters or sections based on topic changes.

TRANSCRIPT WITH TIMESTAMPS:
{transcript_with_timestamps}

Create a chapter breakdown with:
- Chapter number
- Timestamp (in HH:MM:SS format)
- Chapter title (concise, descriptive)
- Brief description (1-2 sentences)

Format each chapter as:
Chapter X: [HH:MM:SS] - Title
Description: Brief description

Identify 5-8 major chapters/sections.
"""
        prompt = PromptTemplate(
            input_variables=["transcript_with_timestamps"],
            template=template
        )

        return LLMChain(llm=self.llm, prompt=prompt)

    def _create_keypoints_chain(self) -> LLMChain:
        """Create chain for extracting key points"""
        template = """
Extract the key points and main ideas from this video transcript.

TRANSCRIPT:
{transcript}

For each key point, provide:
1. A clear, concise statement of the point
2. A brief explanation or context (1-2 sentences)
3. Why it's important or relevant

Format as a numbered list with sub-points.
Identify 8-12 key points.
"""
        prompt = PromptTemplate(
            input_variables=["transcript"],
            template=template
        )

        return LLMChain(llm=self.llm, prompt=prompt)

    def _create_action_items_chain(self) -> LLMChain:
        """Create chain for identifying action items"""
        template = """
Identify actionable insights, recommendations, and takeaways from this video transcript.

TRANSCRIPT:
{transcript}

VIDEO TOPIC: {title}

Extract:
1. ACTION ITEMS: Specific steps or actions the viewer should take
2. RECOMMENDATIONS: Best practices or suggestions mentioned
3. KEY TAKEAWAYS: Important lessons or insights to remember
4. PRACTICAL TIPS: Useful tips that can be immediately applied

Format each as a clear, actionable statement.
Provide 5-10 items across these categories.
"""
        prompt = PromptTemplate(
            input_variables=["transcript", "title"],
            template=template
        )

        return LLMChain(llm=self.llm, prompt=prompt)

    def _create_quotes_chain(self) -> LLMChain:
        """Create chain for extracting notable quotes"""
        template = """
Extract memorable and impactful quotes from this video transcript.

TRANSCRIPT:
{transcript}

SPEAKER: {author}

Identify 5-8 notable quotes that:
- Capture key insights or main ideas
- Are memorable or thought-provoking
- Represent the speaker's main message
- Could be used for social media or highlights

Format each quote as:
"[Quote text]"
Context: Brief context about when/why this was said
"""
        prompt = PromptTemplate(
            input_variables=["transcript", "author"],
            template=template
        )

        return LLMChain(llm=self.llm, prompt=prompt)

    def _format_timestamps_for_prompt(self, transcript_with_timestamps: List[Dict]) -> str:
        """Format transcript with timestamps for prompt"""
        if not transcript_with_timestamps:
            return ""

        formatted = []
        for segment in transcript_with_timestamps[:100]:  # Limit to first 100 segments
            timestamp = segment.get('timestamp', '00:00:00')
            text = segment.get('text', '')
            formatted.append(f"[{timestamp}] {text}")

        return '\n'.join(formatted)

    def generate_summary(
        self,
        transcript: str,
        metadata: Dict[str, Any],
        transcript_with_timestamps: List[Dict] = None
    ) -> Dict[str, str]:
        """
        Generate main summary of the video

        Args:
            transcript: Full transcript text
            metadata: Video metadata dictionary
            transcript_with_timestamps: Optional timestamped transcript

        Returns:
            Dictionary containing summary information
        """
        try:
            chain = self._create_summary_chain()

            # Split transcript if too long
            if len(transcript) > 15000:
                chunks = self.text_splitter.split_text(transcript)
                transcript = chunks[0]  # Use first chunk for summary
                logger.warning("Transcript truncated for summary generation")

            result = chain.invoke({
                "transcript": transcript,
                "title": metadata.get('title', 'Unknown'),
                "author": metadata.get('author', 'Unknown'),
                "duration": metadata.get('length', 0)
            })

            return {
                "summary": result.get('text', '') if isinstance(result, dict) else str(result)
            }

        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return {"summary": f"Error: {str(e)}"}

    def detect_chapters(
        self,
        transcript_with_timestamps: List[Dict]
    ) -> Dict[str, str]:
        """
        Detect chapters/sections in the video

        Args:
            transcript_with_timestamps: Timestamped transcript

        Returns:
            Dictionary containing chapter information
        """
        try:
            chain = self._create_chapter_chain()

            formatted_transcript = self._format_timestamps_for_prompt(transcript_with_timestamps)

            if not formatted_transcript:
                return {"chapters": "No timestamped transcript available"}

            result = chain.invoke({
                "transcript_with_timestamps": formatted_transcript
            })

            return {
                "chapters": result.get('text', '') if isinstance(result, dict) else str(result)
            }

        except Exception as e:
            logger.error(f"Error detecting chapters: {e}")
            return {"chapters": f"Error: {str(e)}"}

    def extract_key_points(self, transcript: str) -> Dict[str, str]:
        """
        Extract key points from the transcript

        Args:
            transcript: Full transcript text

        Returns:
            Dictionary containing key points
        """
        try:
            chain = self._create_keypoints_chain()

            # Split transcript if too long
            if len(transcript) > 15000:
                chunks = self.text_splitter.split_text(transcript)
                transcript = chunks[0]
                logger.warning("Transcript truncated for key points extraction")

            result = chain.invoke({
                "transcript": transcript
            })

            return {
                "key_points": result.get('text', '') if isinstance(result, dict) else str(result)
            }

        except Exception as e:
            logger.error(f"Error extracting key points: {e}")
            return {"key_points": f"Error: {str(e)}"}

    def identify_action_items(
        self,
        transcript: str,
        title: str
    ) -> Dict[str, str]:
        """
        Identify action items and takeaways

        Args:
            transcript: Full transcript text
            title: Video title

        Returns:
            Dictionary containing action items
        """
        try:
            chain = self._create_action_items_chain()

            # Split transcript if too long
            if len(transcript) > 15000:
                chunks = self.text_splitter.split_text(transcript)
                transcript = chunks[0]
                logger.warning("Transcript truncated for action items")

            result = chain.invoke({
                "transcript": transcript,
                "title": title
            })

            return {
                "action_items": result.get('text', '') if isinstance(result, dict) else str(result)
            }

        except Exception as e:
            logger.error(f"Error identifying action items: {e}")
            return {"action_items": f"Error: {str(e)}"}

    def extract_quotes(
        self,
        transcript: str,
        author: str
    ) -> Dict[str, str]:
        """
        Extract notable quotes

        Args:
            transcript: Full transcript text
            author: Video author/speaker

        Returns:
            Dictionary containing quotes
        """
        try:
            chain = self._create_quotes_chain()

            # Split transcript if too long
            if len(transcript) > 15000:
                chunks = self.text_splitter.split_text(transcript)
                transcript = chunks[0]
                logger.warning("Transcript truncated for quote extraction")

            result = chain.invoke({
                "transcript": transcript,
                "author": author
            })

            return {
                "quotes": result.get('text', '') if isinstance(result, dict) else str(result)
            }

        except Exception as e:
            logger.error(f"Error extracting quotes: {e}")
            return {"quotes": f"Error: {str(e)}"}

    def generate_complete_summary(
        self,
        transcript: str,
        metadata: Dict[str, Any],
        transcript_with_timestamps: List[Dict] = None
    ) -> Dict[str, Any]:
        """
        Generate complete summary with all components

        Args:
            transcript: Full transcript text
            metadata: Video metadata
            transcript_with_timestamps: Optional timestamped transcript

        Returns:
            Complete summary dictionary
        """
        logger.info("Generating complete summary...")

        # Generate all components
        summary = self.generate_summary(transcript, metadata, transcript_with_timestamps)
        key_points = self.extract_key_points(transcript)
        action_items = self.identify_action_items(transcript, metadata.get('title', 'Unknown'))
        quotes = self.extract_quotes(transcript, metadata.get('author', 'Unknown'))

        # Generate chapters if timestamps available
        chapters = {}
        if transcript_with_timestamps:
            chapters = self.detect_chapters(transcript_with_timestamps)

        complete_summary = {
            "metadata": metadata,
            "summary": summary.get("summary", ""),
            "chapters": chapters.get("chapters", ""),
            "key_points": key_points.get("key_points", ""),
            "action_items": action_items.get("action_items", ""),
            "quotes": quotes.get("quotes", ""),
        }

        logger.info("Complete summary generated successfully")
        return complete_summary
