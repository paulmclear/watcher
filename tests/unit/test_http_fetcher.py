"""Tests for HTTP fetcher."""

import pytest
import responses

from regsight.infrastructure.http.fetcher import HttpFetcher


class TestHttpFetcher:
    """Tests for HttpFetcher."""

    @pytest.fixture
    def fetcher(self):
        """Create HttpFetcher instance."""
        return HttpFetcher(timeout=5, max_retries=2)

    @responses.activate
    def test_fetch_successful(self, fetcher):
        """Test successful fetch."""
        url = 'https://example.com/test'
        expected_content = '<html><body>Test content</body></html>'

        responses.add(
            responses.GET, url, body=expected_content, status=200
        )

        content = fetcher.fetch(url)

        assert content == expected_content

    @responses.activate
    def test_fetch_with_status(self, fetcher):
        """Test fetch with status code."""
        url = 'https://example.com/test'
        expected_content = '<html>Test</html>'

        responses.add(responses.GET, url, body=expected_content, status=200)

        content, status = fetcher.fetch_with_status(url)

        assert content == expected_content
        assert status == 200

    @responses.activate
    def test_fetch_404_raises_error(self, fetcher):
        """Test that 404 raises HTTPError."""
        url = 'https://example.com/notfound'

        responses.add(responses.GET, url, status=404)

        with pytest.raises(Exception):  # requests.HTTPError
            fetcher.fetch(url)

    @responses.activate
    def test_fetch_500_retries(self, fetcher):
        """Test that 500 errors trigger retry."""
        url = 'https://example.com/test'

        # First two calls fail, third succeeds
        responses.add(responses.GET, url, status=500)
        responses.add(responses.GET, url, status=500)
        responses.add(
            responses.GET, url, body='<html>Success</html>', status=200
        )

        content = fetcher.fetch(url)

        assert content == '<html>Success</html>'
        assert len(responses.calls) == 3  # Verify retries happened

    @responses.activate
    def test_user_agent_header(self, fetcher):
        """Test that User-Agent header is set."""
        url = 'https://example.com/test'

        responses.add(responses.GET, url, body='<html>Test</html>', status=200)

        fetcher.fetch(url)

        assert len(responses.calls) == 1
        assert 'User-Agent' in responses.calls[0].request.headers
        assert (
            responses.calls[0].request.headers['User-Agent']
            == 'RegSight-Watcher/3.0'
        )

    @responses.activate
    def test_custom_user_agent(self):
        """Test custom user agent."""
        fetcher = HttpFetcher(user_agent='CustomBot/1.0')
        url = 'https://example.com/test'

        responses.add(responses.GET, url, body='<html>Test</html>', status=200)

        fetcher.fetch(url)

        assert (
            responses.calls[0].request.headers['User-Agent'] == 'CustomBot/1.0'
        )

    def test_context_manager(self):
        """Test using fetcher as context manager."""
        with HttpFetcher() as fetcher:
            assert fetcher is not None
            assert fetcher._session is None  # Not created until first use

    @responses.activate
    def test_context_manager_closes_session(self):
        """Test that context manager closes session."""
        url = 'https://example.com/test'
        responses.add(responses.GET, url, body='<html>Test</html>', status=200)

        with HttpFetcher() as fetcher:
            fetcher.fetch(url)
            assert fetcher._session is not None

        # Session should be closed after exiting context
        assert fetcher._session is None

    def test_close(self, fetcher):
        """Test explicit close."""
        fetcher._get_session()  # Create session
        assert fetcher._session is not None

        fetcher.close()
        assert fetcher._session is None
