"""Tests for comparison strategies."""

import pytest

from regsight.domain.value_objects import ComparisonStrategy
from regsight.infrastructure.comparison.factory import ComparatorFactory
from regsight.infrastructure.comparison.html_comparator import HTMLComparator
from regsight.infrastructure.comparison.markdown_comparator import (
    MarkdownComparator,
)
from regsight.infrastructure.comparison.text_comparator import TextComparator


class TestHTMLComparator:
    """Tests for HTMLComparator."""

    @pytest.fixture
    def comparator(self):
        """Create HTMLComparator instance."""
        return HTMLComparator()

    def test_identical_content_not_different(self, comparator):
        """Test that identical HTML is not different."""
        html = '<html><body><p>Same content</p></body></html>'

        assert comparator.is_different(html, html) is False

    def test_different_content_is_different(self, comparator):
        """Test that different content is detected."""
        old_html = '<html><body><p>Old content</p></body></html>'
        new_html = '<html><body><p>New content</p></body></html>'

        assert comparator.is_different(old_html, new_html) is True

    def test_ignores_whitespace_differences(self, comparator):
        """Test that whitespace differences are ignored."""
        html1 = '<html><body><p>Content</p></body></html>'
        html2 = '<html>\n  <body>\n    <p>Content</p>\n  </body>\n</html>'

        assert comparator.is_different(html1, html2) is False

    def test_ignores_scripts(self, comparator):
        """Test that scripts are ignored."""
        html1 = '<html><body><p>Content</p></body></html>'
        html2 = (
            '<html><body><script>alert("test")</script>'
            '<p>Content</p></body></html>'
        )

        assert comparator.is_different(html1, html2) is False

    def test_ignores_styles(self, comparator):
        """Test that styles are ignored."""
        html1 = '<html><body><p>Content</p></body></html>'
        html2 = (
            '<html><body><style>p{color:red}</style>'
            '<p>Content</p></body></html>'
        )

        assert comparator.is_different(html1, html2) is False

    def test_ignore_patterns(self):
        """Test custom ignore patterns."""
        comparator = HTMLComparator(
            ignore_patterns=[r'last updated: \d{4}-\d{2}-\d{2}']
        )

        html1 = '<html><body>Content last updated: 2025-01-01</body></html>'
        html2 = '<html><body>Content last updated: 2025-01-15</body></html>'

        assert comparator.is_different(html1, html2) is False

    def test_normalize_removes_extra_whitespace(self, comparator):
        """Test that normalization removes extra whitespace."""
        html = '<html>\n\n  <body>  \n  Content  \t here  </body>\n</html>'
        normalized = comparator.normalize(html)

        assert normalized == 'Content here'


class TestMarkdownComparator:
    """Tests for MarkdownComparator."""

    @pytest.fixture
    def comparator(self):
        """Create MarkdownComparator instance."""
        return MarkdownComparator()

    def test_identical_content_not_different(self, comparator):
        """Test that identical HTML is not different."""
        html = '<html><body><h1>Title</h1><p>Paragraph</p></body></html>'

        assert comparator.is_different(html, html) is False

    def test_different_content_is_different(self, comparator):
        """Test that different content is detected."""
        old_html = '<html><body><p>Old paragraph</p></body></html>'
        new_html = '<html><body><p>New paragraph</p></body></html>'

        assert comparator.is_different(old_html, new_html) is True

    def test_preserves_structure_differences(self, comparator):
        """Test that structural changes are detected."""
        old_html = '<html><body><p>Text</p></body></html>'
        new_html = '<html><body><h1>Text</h1></body></html>'

        # Markdown will show this as different (paragraph vs heading)
        assert comparator.is_different(old_html, new_html) is True

    def test_normalizes_whitespace(self, comparator):
        """Test whitespace normalization."""
        html = '<html><body><p>Text   with    spaces</p></body></html>'
        normalized = comparator.normalize(html)

        # Markdown conversion should normalize whitespace
        assert '   ' not in normalized

    def test_ignore_patterns(self):
        """Test custom ignore patterns."""
        comparator = MarkdownComparator(ignore_patterns=[r'© \d{4}'])

        html1 = '<html><body><p>Content © 2024</p></body></html>'
        html2 = '<html><body><p>Content © 2025</p></body></html>'

        assert comparator.is_different(html1, html2) is False


class TestTextComparator:
    """Tests for TextComparator."""

    @pytest.fixture
    def comparator(self):
        """Create TextComparator instance."""
        return TextComparator()

    def test_identical_content_not_different(self, comparator):
        """Test that identical content is not different."""
        html = '<html><body><p>Same text</p></body></html>'

        assert comparator.is_different(html, html) is False

    def test_different_content_is_different(self, comparator):
        """Test that different content is detected."""
        old_html = '<html><body><p>Old text</p></body></html>'
        new_html = '<html><body><p>New text</p></body></html>'

        assert comparator.is_different(old_html, new_html) is True

    def test_case_insensitive(self, comparator):
        """Test that comparison is case-insensitive."""
        html1 = '<html><body><p>UPPER CASE</p></body></html>'
        html2 = '<html><body><p>upper case</p></body></html>'

        assert comparator.is_different(html1, html2) is False

    def test_ignores_html_tags(self, comparator):
        """Test that HTML tags are ignored."""
        html1 = '<html><body><p>Text content</p></body></html>'
        html2 = '<html><body><div>Text content</div></body></html>'

        # Both should extract same text
        assert comparator.is_different(html1, html2) is False

    def test_normalizes_whitespace(self, comparator):
        """Test that whitespace is normalized."""
        html1 = '<html><body>Text\n\nwith\n\nlines</body></html>'
        html2 = '<html><body>Text with lines</body></html>'

        assert comparator.is_different(html1, html2) is False

    def test_normalize_output(self, comparator):
        """Test normalize output format."""
        html = '<html><body><p>TEST Content</p></body></html>'
        normalized = comparator.normalize(html)

        assert normalized == 'test content'  # Lowercase, single space

    def test_ignore_patterns(self):
        """Test custom ignore patterns."""
        comparator = TextComparator(ignore_patterns=[r'version \d+\.\d+'])

        html1 = '<html><body>App version 1.0</body></html>'
        html2 = '<html><body>App version 2.0</body></html>'

        assert comparator.is_different(html1, html2) is False


class TestComparatorFactory:
    """Tests for ComparatorFactory."""

    @pytest.fixture
    def factory(self):
        """Create ComparatorFactory instance."""
        return ComparatorFactory()

    def test_get_html_comparator(self, factory):
        """Test getting HTML comparator."""
        comparator = factory.get(ComparisonStrategy.HTML)
        assert isinstance(comparator, HTMLComparator)

    def test_get_markdown_comparator(self, factory):
        """Test getting Markdown comparator."""
        comparator = factory.get(ComparisonStrategy.MARKDOWN)
        assert isinstance(comparator, MarkdownComparator)

    def test_get_text_comparator(self, factory):
        """Test getting Text comparator."""
        comparator = factory.get(ComparisonStrategy.TEXT)
        assert isinstance(comparator, TextComparator)

    def test_get_with_ignore_patterns(self, factory):
        """Test getting comparator with ignore patterns."""
        patterns = [r'pattern1', r'pattern2']
        comparator = factory.get(ComparisonStrategy.HTML, ignore_patterns=patterns)

        assert isinstance(comparator, HTMLComparator)
        assert comparator.ignore_patterns == patterns

    def test_unknown_strategy_raises_error(self, factory):
        """Test that unknown strategy raises ValueError."""
        with pytest.raises(ValueError, match='Unknown comparison strategy'):
            factory.get('unknown')  # type: ignore
