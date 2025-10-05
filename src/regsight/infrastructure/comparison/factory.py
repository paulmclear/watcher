"""Factory for creating comparator instances."""

from regsight.domain.value_objects import ComparisonStrategy

from .base import Comparator
from .html_comparator import HTMLComparator
from .markdown_comparator import MarkdownComparator
from .text_comparator import TextComparator


class ComparatorFactory:
    """Factory for creating appropriate comparator based on strategy."""

    def get(
        self, strategy: ComparisonStrategy, ignore_patterns: list[str] | None = None
    ) -> Comparator:
        """
        Get comparator instance for the specified strategy.

        Args:
            strategy: Comparison strategy to use
            ignore_patterns: Optional list of regex patterns to ignore

        Returns:
            Comparator instance

        Raises:
            ValueError: If strategy is not recognized
        """
        if strategy == ComparisonStrategy.HTML:
            return HTMLComparator(ignore_patterns=ignore_patterns)
        elif strategy == ComparisonStrategy.MARKDOWN:
            return MarkdownComparator(ignore_patterns=ignore_patterns)
        elif strategy == ComparisonStrategy.TEXT:
            return TextComparator(ignore_patterns=ignore_patterns)
        else:
            raise ValueError(f'Unknown comparison strategy: {strategy}')
