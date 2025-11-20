"""
Configuration Management Module
Handles application settings and environment variables
"""

import os
from typing import Optional
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Config:
    """Application configuration class"""

    # API Configuration
    GEMINI_API_KEY: str = os.getenv('GEMINI_API_KEY', '')
    GEMINI_MODEL: str = os.getenv('GEMINI_MODEL', 'gemini-pro')
    TEMPERATURE: float = float(os.getenv('TEMPERATURE', '0.7'))
    MAX_OUTPUT_TOKENS: int = int(os.getenv('MAX_OUTPUT_TOKENS', '2048'))

    # Output Configuration
    DEFAULT_OUTPUT_FORMAT: str = os.getenv('DEFAULT_OUTPUT_FORMAT', 'markdown')
    OUTPUT_DIRECTORY: str = os.getenv('OUTPUT_DIRECTORY', 'outputs')
    SAMPLES_DIRECTORY: str = 'samples'
    TEMPLATES_DIRECTORY: str = 'templates'

    # Processing Configuration
    DEFAULT_LANGUAGES: list = ['en']
    MAX_TRANSCRIPT_LENGTH: int = 50000
    CHUNK_SIZE: int = 15000
    CHUNK_OVERLAP: int = 500

    # Logging Configuration
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE: Optional[str] = os.getenv('LOG_FILE', None)

    @classmethod
    def validate(cls) -> bool:
        """
        Validate configuration

        Returns:
            True if configuration is valid, False otherwise
        """
        errors = []

        # Check required API key
        if not cls.GEMINI_API_KEY:
            errors.append("GEMINI_API_KEY is not set")

        # Validate temperature range
        if not 0.0 <= cls.TEMPERATURE <= 1.0:
            errors.append(f"TEMPERATURE must be between 0.0 and 1.0, got {cls.TEMPERATURE}")

        # Validate max tokens
        if cls.MAX_OUTPUT_TOKENS <= 0:
            errors.append(f"MAX_OUTPUT_TOKENS must be positive, got {cls.MAX_OUTPUT_TOKENS}")

        # Validate output format
        valid_formats = ['markdown', 'json', 'pdf', 'newsletter', 'all']
        if cls.DEFAULT_OUTPUT_FORMAT not in valid_formats:
            errors.append(f"DEFAULT_OUTPUT_FORMAT must be one of {valid_formats}, got {cls.DEFAULT_OUTPUT_FORMAT}")

        if errors:
            print("Configuration errors:")
            for error in errors:
                print(f"  - {error}")
            return False

        return True

    @classmethod
    def get_output_path(cls, filename: str, format_type: str = None) -> str:
        """
        Get full output path for a file

        Args:
            filename: Base filename
            format_type: Output format type

        Returns:
            Full output path
        """
        if format_type is None:
            format_type = cls.DEFAULT_OUTPUT_FORMAT

        # Ensure output directory exists
        Path(cls.OUTPUT_DIRECTORY).mkdir(parents=True, exist_ok=True)

        return os.path.join(cls.OUTPUT_DIRECTORY, filename)

    @classmethod
    def get_template_path(cls, template_name: str) -> str:
        """
        Get full template path

        Args:
            template_name: Template filename

        Returns:
            Full template path
        """
        return os.path.join(cls.TEMPLATES_DIRECTORY, template_name)

    @classmethod
    def display_config(cls):
        """Display current configuration (hiding sensitive data)"""
        print("Current Configuration:")
        print(f"  Gemini Model: {cls.GEMINI_MODEL}")
        print(f"  Temperature: {cls.TEMPERATURE}")
        print(f"  Max Output Tokens: {cls.MAX_OUTPUT_TOKENS}")
        print(f"  Default Output Format: {cls.DEFAULT_OUTPUT_FORMAT}")
        print(f"  Output Directory: {cls.OUTPUT_DIRECTORY}")
        print(f"  API Key: {'Set' if cls.GEMINI_API_KEY else 'Not Set'}")


# Export constants for easy access
API_KEY = Config.GEMINI_API_KEY
MODEL_NAME = Config.GEMINI_MODEL
TEMPERATURE = Config.TEMPERATURE
MAX_TOKENS = Config.MAX_OUTPUT_TOKENS
OUTPUT_DIR = Config.OUTPUT_DIRECTORY
DEFAULT_FORMAT = Config.DEFAULT_OUTPUT_FORMAT
