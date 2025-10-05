"""Base comparator interface for content comparison strategies."""

from abc import ABC, abstractmethod


class Comparator(ABC):
    """Abstract base class for content comparison strategies."""

    @abstractmethod
    def is_different(self, old_content: str, new_content: str) -> bool:
        """
        Compare two content strings and determine if they are semantically different.

        Args:
            old_content: Original content
            new_content: New content to compare

        Returns:
            True if content is semantically different, False otherwise
        """
        pass

    @abstractmethod
    def normalize(self, content: str) -> str:
        """
        Normalize content for comparison.

        Args:
            content: Raw content

        Returns:
            Normalized content ready for comparison
        """
        pass
