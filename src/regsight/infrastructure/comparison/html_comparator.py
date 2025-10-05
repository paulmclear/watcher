"""HTML comparison strategy."""

import re

from bs4 import BeautifulSoup

from .base import Comparator


class HTMLComparator(Comparator):
    """Compares HTML by parsing and normalizing DOM structure."""

    def __init__(self, ignore_patterns: list[str] | None = None):
        """
        Initialize HTML comparator.

        Args:
            ignore_patterns: List of regex patterns to ignore in content
        """
        self.ignore_patterns = ignore_patterns or []

    def normalize(self, content: str) -> str:
        """
        Normalize HTML content by:
        1. Parsing with BeautifulSoup
        2. Removing scripts and styles
        3. Removing comments
        4. Normalizing whitespace
        5. Applying ignore patterns

        Args:
            content: Raw HTML content

        Returns:
            Normalized HTML string
        """
        # Parse HTML
        soup = BeautifulSoup(content, 'html.parser')

        # Remove scripts and styles
        for tag in soup(['script', 'style']):
            tag.decompose()

        # Remove comments
        for comment in soup.find_all(
            string=lambda text: isinstance(text, str) and text.startswith('<!--')
        ):
            comment.extract()

        # Get text content
        text = soup.get_text()

        # Normalize whitespace
        text = re.sub(r'\s+', ' ', text)
        text = text.strip()

        # Apply ignore patterns
        for pattern in self.ignore_patterns:
            text = re.sub(pattern, '', text, flags=re.IGNORECASE)

        return text

    def is_different(self, old_content: str, new_content: str) -> bool:
        """
        Compare HTML content after normalization.

        Args:
            old_content: Original HTML
            new_content: New HTML

        Returns:
            True if semantically different, False otherwise
        """
        old_normalized = self.normalize(old_content)
        new_normalized = self.normalize(new_content)

        return old_normalized != new_normalized
