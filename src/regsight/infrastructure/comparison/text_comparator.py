"""Text comparison strategy."""

import re

from bs4 import BeautifulSoup

from .base import Comparator


class TextComparator(Comparator):
    """Compares plain text content extracted from HTML."""

    def __init__(self, ignore_patterns: list[str] | None = None):
        """
        Initialize Text comparator.

        Args:
            ignore_patterns: List of regex patterns to ignore in content
        """
        self.ignore_patterns = ignore_patterns or []

    def normalize(self, content: str) -> str:
        """
        Normalize content by:
        1. Extracting plain text from HTML
        2. Converting to lowercase
        3. Normalizing all whitespace to single spaces
        4. Applying ignore patterns

        Args:
            content: Raw HTML content

        Returns:
            Normalized plain text string
        """
        # Parse HTML and extract text
        soup = BeautifulSoup(content, 'html.parser')

        # Remove scripts and styles
        for tag in soup(['script', 'style']):
            tag.decompose()

        # Get text
        text = soup.get_text()

        # Convert to lowercase
        text = text.lower()

        # Normalize all whitespace to single spaces
        text = re.sub(r'\s+', ' ', text)

        # Strip leading/trailing whitespace
        text = text.strip()

        # Apply ignore patterns
        for pattern in self.ignore_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)

        return text

    def is_different(self, old_content: str, new_content: str) -> bool:
        """
        Compare plain text content.

        Args:
            old_content: Original HTML
            new_content: New HTML

        Returns:
            True if semantically different, False otherwise
        """
        old_normalized = self.normalize(old_content)
        new_normalized = self.normalize(new_content)

        return old_normalized != new_normalized
