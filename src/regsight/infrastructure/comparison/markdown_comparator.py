"""Markdown comparison strategy."""

import re

from markdownify import markdownify as md

from .base import Comparator


class MarkdownComparator(Comparator):
    """Compares HTML by converting to Markdown first."""

    def __init__(self, ignore_patterns: list[str] | None = None):
        """
        Initialize Markdown comparator.

        Args:
            ignore_patterns: List of regex patterns to ignore in content
        """
        self.ignore_patterns = ignore_patterns or []

    def normalize(self, content: str) -> str:
        """
        Normalize content by:
        1. Converting HTML to Markdown
        2. Normalizing whitespace
        3. Removing extra blank lines
        4. Applying ignore patterns

        Args:
            content: Raw HTML content

        Returns:
            Normalized Markdown string
        """
        # Convert to Markdown
        markdown = md(content, strip=['script', 'style'])

        # Normalize whitespace
        markdown = re.sub(r'[ \t]+', ' ', markdown)

        # Remove excessive blank lines (more than 2 consecutive)
        markdown = re.sub(r'\n{3,}', '\n\n', markdown)

        # Strip leading/trailing whitespace
        markdown = markdown.strip()

        # Apply ignore patterns
        for pattern in self.ignore_patterns:
            markdown = re.sub(pattern, '', markdown, flags=re.IGNORECASE)

        return markdown

    def is_different(self, old_content: str, new_content: str) -> bool:
        """
        Compare content after converting to Markdown.

        Args:
            old_content: Original HTML
            new_content: New HTML

        Returns:
            True if semantically different, False otherwise
        """
        old_normalized = self.normalize(old_content)
        new_normalized = self.normalize(new_content)

        return old_normalized != new_normalized
