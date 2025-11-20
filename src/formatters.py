"""
Output Formatters Module
Handles conversion of summaries to different output formats
"""

import os
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

from fpdf import FPDF
from jinja2 import Template

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OutputFormatter:
    """Handles formatting and exporting summaries to various formats"""

    @staticmethod
    def format_markdown(summary_data: Dict[str, Any], template_path: str = None) -> str:
        """
        Format summary as Markdown

        Args:
            summary_data: Complete summary dictionary
            template_path: Optional path to custom Markdown template

        Returns:
            Markdown formatted string
        """
        metadata = summary_data.get('metadata', {})

        # Build markdown document
        md_content = []

        # Header
        md_content.append(f"# {metadata.get('title', 'Video Summary')}")
        md_content.append("")
        md_content.append(f"**Author:** {metadata.get('author', 'Unknown')}")
        md_content.append(f"**Duration:** {OutputFormatter._format_duration(metadata.get('length', 0))}")
        if metadata.get('publish_date'):
            md_content.append(f"**Published:** {metadata.get('publish_date')}")
        md_content.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        md_content.append("")
        md_content.append("---")
        md_content.append("")

        # Summary
        if summary_data.get('summary'):
            md_content.append("## Summary")
            md_content.append("")
            md_content.append(summary_data.get('summary'))
            md_content.append("")

        # Chapters
        if summary_data.get('chapters'):
            md_content.append("## Chapters")
            md_content.append("")
            md_content.append(summary_data.get('chapters'))
            md_content.append("")

        # Key Points
        if summary_data.get('key_points'):
            md_content.append("## Key Points")
            md_content.append("")
            md_content.append(summary_data.get('key_points'))
            md_content.append("")

        # Action Items
        if summary_data.get('action_items'):
            md_content.append("## Action Items & Takeaways")
            md_content.append("")
            md_content.append(summary_data.get('action_items'))
            md_content.append("")

        # Quotes
        if summary_data.get('quotes'):
            md_content.append("## Notable Quotes")
            md_content.append("")
            md_content.append(summary_data.get('quotes'))
            md_content.append("")

        # Footer
        md_content.append("---")
        md_content.append("")
        md_content.append("*Summary generated with YouTube Video Summarizer*")

        return '\n'.join(md_content)

    @staticmethod
    def format_json(summary_data: Dict[str, Any], pretty: bool = True) -> str:
        """
        Format summary as JSON

        Args:
            summary_data: Complete summary dictionary
            pretty: Whether to pretty-print JSON

        Returns:
            JSON formatted string
        """
        # Add generation timestamp
        output_data = {
            **summary_data,
            'generated_at': datetime.now().isoformat()
        }

        if pretty:
            return json.dumps(output_data, indent=2, ensure_ascii=False)
        return json.dumps(output_data, ensure_ascii=False)

    @staticmethod
    def format_newsletter(summary_data: Dict[str, Any]) -> str:
        """
        Format summary as newsletter/email

        Args:
            summary_data: Complete summary dictionary

        Returns:
            Newsletter formatted string
        """
        metadata = summary_data.get('metadata', {})

        newsletter = []

        # Subject line suggestion
        newsletter.append(f"Subject: Video Summary - {metadata.get('title', 'Unknown')}")
        newsletter.append("")
        newsletter.append("=" * 70)
        newsletter.append("")

        # Introduction
        newsletter.append(f"VIDEO: {metadata.get('title', 'Unknown')}")
        newsletter.append(f"BY: {metadata.get('author', 'Unknown')}")
        newsletter.append(f"DURATION: {OutputFormatter._format_duration(metadata.get('length', 0))}")
        newsletter.append("")
        newsletter.append("=" * 70)
        newsletter.append("")

        # Quick Summary
        newsletter.append("QUICK SUMMARY")
        newsletter.append("-" * 70)
        if summary_data.get('summary'):
            # Extract just the overview if available
            summary_text = summary_data.get('summary', '')
            if 'OVERVIEW:' in summary_text:
                overview = summary_text.split('OVERVIEW:')[1].split('\n\n')[0].strip()
                newsletter.append(overview)
            else:
                # Take first 300 characters
                newsletter.append(summary_text[:300] + "...")
        newsletter.append("")

        # Key Takeaways
        newsletter.append("KEY TAKEAWAYS")
        newsletter.append("-" * 70)
        if summary_data.get('key_points'):
            newsletter.append(summary_data.get('key_points'))
        newsletter.append("")

        # Action Items
        if summary_data.get('action_items'):
            newsletter.append("WHAT YOU CAN DO")
            newsletter.append("-" * 70)
            newsletter.append(summary_data.get('action_items'))
            newsletter.append("")

        # Best Quote
        if summary_data.get('quotes'):
            newsletter.append("MEMORABLE QUOTE")
            newsletter.append("-" * 70)
            quotes_text = summary_data.get('quotes', '')
            # Extract first quote
            if '"' in quotes_text:
                first_quote = quotes_text.split('"')[1] if len(quotes_text.split('"')) > 1 else ""
                if first_quote:
                    newsletter.append(f'"{first_quote}"')
                    newsletter.append(f"  - {metadata.get('author', 'Unknown')}")
            newsletter.append("")

        # Footer
        newsletter.append("=" * 70)
        newsletter.append(f"Summary generated on {datetime.now().strftime('%B %d, %Y')}")
        newsletter.append("YouTube Video Summarizer")

        return '\n'.join(newsletter)

    @staticmethod
    def generate_pdf(summary_data: Dict[str, Any], output_path: str) -> bool:
        """
        Generate PDF from summary

        Args:
            summary_data: Complete summary dictionary
            output_path: Path to save PDF file

        Returns:
            True if successful, False otherwise
        """
        try:
            pdf = FPDF()
            pdf.add_page()
            pdf.set_auto_page_break(auto=True, margin=15)

            metadata = summary_data.get('metadata', {})

            # Title
            pdf.set_font('Arial', 'B', 16)
            pdf.multi_cell(0, 10, metadata.get('title', 'Video Summary'))
            pdf.ln(5)

            # Metadata
            pdf.set_font('Arial', '', 10)
            pdf.cell(0, 5, f"Author: {metadata.get('author', 'Unknown')}", ln=True)
            pdf.cell(0, 5, f"Duration: {OutputFormatter._format_duration(metadata.get('length', 0))}", ln=True)
            pdf.cell(0, 5, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", ln=True)
            pdf.ln(5)

            # Add a line separator
            pdf.set_draw_color(200, 200, 200)
            pdf.line(10, pdf.get_y(), 200, pdf.get_y())
            pdf.ln(5)

            # Summary
            if summary_data.get('summary'):
                pdf.set_font('Arial', 'B', 14)
                pdf.cell(0, 10, 'Summary', ln=True)
                pdf.set_font('Arial', '', 10)
                pdf.multi_cell(0, 5, OutputFormatter._clean_text_for_pdf(summary_data.get('summary')))
                pdf.ln(5)

            # Chapters
            if summary_data.get('chapters'):
                pdf.set_font('Arial', 'B', 14)
                pdf.cell(0, 10, 'Chapters', ln=True)
                pdf.set_font('Arial', '', 10)
                pdf.multi_cell(0, 5, OutputFormatter._clean_text_for_pdf(summary_data.get('chapters')))
                pdf.ln(5)

            # Key Points
            if summary_data.get('key_points'):
                pdf.set_font('Arial', 'B', 14)
                pdf.cell(0, 10, 'Key Points', ln=True)
                pdf.set_font('Arial', '', 10)
                pdf.multi_cell(0, 5, OutputFormatter._clean_text_for_pdf(summary_data.get('key_points')))
                pdf.ln(5)

            # Action Items
            if summary_data.get('action_items'):
                pdf.set_font('Arial', 'B', 14)
                pdf.cell(0, 10, 'Action Items & Takeaways', ln=True)
                pdf.set_font('Arial', '', 10)
                pdf.multi_cell(0, 5, OutputFormatter._clean_text_for_pdf(summary_data.get('action_items')))
                pdf.ln(5)

            # Quotes
            if summary_data.get('quotes'):
                pdf.set_font('Arial', 'B', 14)
                pdf.cell(0, 10, 'Notable Quotes', ln=True)
                pdf.set_font('Arial', '', 10)
                pdf.multi_cell(0, 5, OutputFormatter._clean_text_for_pdf(summary_data.get('quotes')))
                pdf.ln(5)

            # Save PDF
            pdf.output(output_path)
            logger.info(f"PDF generated: {output_path}")
            return True

        except Exception as e:
            logger.error(f"Error generating PDF: {e}")
            return False

    @staticmethod
    def save_to_file(content: str, output_path: str, encoding: str = 'utf-8') -> bool:
        """
        Save content to file

        Args:
            content: Content to save
            output_path: Path to save file
            encoding: File encoding

        Returns:
            True if successful, False otherwise
        """
        try:
            # Create directory if it doesn't exist
            Path(output_path).parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', encoding=encoding) as f:
                f.write(content)

            logger.info(f"File saved: {output_path}")
            return True

        except Exception as e:
            logger.error(f"Error saving file: {e}")
            return False

    @staticmethod
    def export_all_formats(
        summary_data: Dict[str, Any],
        base_filename: str,
        output_dir: str = 'outputs'
    ) -> Dict[str, str]:
        """
        Export summary in all available formats

        Args:
            summary_data: Complete summary dictionary
            base_filename: Base filename without extension
            output_dir: Output directory

        Returns:
            Dictionary mapping format to output path
        """
        # Clean filename
        base_filename = OutputFormatter._clean_filename(base_filename)

        # Create output directory
        Path(output_dir).mkdir(parents=True, exist_ok=True)

        output_paths = {}

        # Markdown
        md_content = OutputFormatter.format_markdown(summary_data)
        md_path = os.path.join(output_dir, f"{base_filename}.md")
        if OutputFormatter.save_to_file(md_content, md_path):
            output_paths['markdown'] = md_path

        # JSON
        json_content = OutputFormatter.format_json(summary_data)
        json_path = os.path.join(output_dir, f"{base_filename}.json")
        if OutputFormatter.save_to_file(json_content, json_path):
            output_paths['json'] = json_path

        # Newsletter
        newsletter_content = OutputFormatter.format_newsletter(summary_data)
        newsletter_path = os.path.join(output_dir, f"{base_filename}_newsletter.txt")
        if OutputFormatter.save_to_file(newsletter_content, newsletter_path):
            output_paths['newsletter'] = newsletter_path

        # PDF
        pdf_path = os.path.join(output_dir, f"{base_filename}.pdf")
        if OutputFormatter.generate_pdf(summary_data, pdf_path):
            output_paths['pdf'] = pdf_path

        return output_paths

    @staticmethod
    def _format_duration(seconds: int) -> str:
        """Format duration in seconds to readable format"""
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        secs = seconds % 60

        if hours > 0:
            return f"{hours}h {minutes}m {secs}s"
        elif minutes > 0:
            return f"{minutes}m {secs}s"
        else:
            return f"{secs}s"

    @staticmethod
    def _clean_filename(filename: str) -> str:
        """Clean filename to be filesystem-safe"""
        # Remove invalid characters
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '')

        # Limit length
        if len(filename) > 100:
            filename = filename[:100]

        return filename.strip()

    @staticmethod
    def _clean_text_for_pdf(text: str) -> str:
        """Clean text for PDF generation (handle special characters)"""
        # Replace problematic Unicode characters
        replacements = {
            '\u2018': "'", '\u2019': "'",  # Smart quotes
            '\u201c': '"', '\u201d': '"',  # Smart double quotes
            '\u2013': '-', '\u2014': '-',  # En/em dashes
            '\u2026': '...',  # Ellipsis
        }

        for old, new in replacements.items():
            text = text.replace(old, new)

        # Remove any remaining non-ASCII characters that might cause issues
        text = text.encode('latin-1', 'ignore').decode('latin-1')

        return text
