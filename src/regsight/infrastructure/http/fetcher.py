"""HTTP fetching with timeout and retry logic."""

import time
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class HttpFetcher:
    """Fetches web pages with proper timeout and retry handling."""

    def __init__(
        self,
        timeout: int = 30,
        max_retries: int = 3,
        user_agent: str = 'RegSight-Watcher/3.0',
    ):
        """
        Initialize HTTP fetcher.

        Args:
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            user_agent: User-Agent header value
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self.user_agent = user_agent
        self._session: Optional[requests.Session] = None

    def _get_session(self) -> requests.Session:
        """
        Get or create requests session with retry configuration.

        Returns:
            Configured requests session
        """
        if self._session is None:
            self._session = requests.Session()

            # Configure retry strategy
            retry_strategy = Retry(
                total=self.max_retries,
                backoff_factor=1,  # Wait 1, 2, 4 seconds between retries
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=['GET', 'HEAD'],
            )

            adapter = HTTPAdapter(max_retries=retry_strategy)
            self._session.mount('http://', adapter)
            self._session.mount('https://', adapter)

            # Set default headers
            self._session.headers.update({'User-Agent': self.user_agent})

        return self._session

    def fetch(self, url: str) -> str:
        """
        Fetch content from URL.

        Supports both HTTP/HTTPS and file:// URLs for local testing.

        Args:
            url: URL to fetch

        Returns:
            HTML content as string

        Raises:
            requests.RequestException: If fetch fails after retries
            requests.Timeout: If request times out
            FileNotFoundError: If file:// URL points to non-existent file
        """
        parsed = urlparse(url)

        # Handle file:// URLs for local testing
        if parsed.scheme == 'file':
            file_path = Path(parsed.path)
            if not file_path.exists():
                raise FileNotFoundError(f'File not found: {file_path}')
            return file_path.read_text(encoding='utf-8')

        # Handle HTTP/HTTPS URLs
        session = self._get_session()
        response = session.get(url, timeout=self.timeout)
        response.raise_for_status()

        return response.text

    def fetch_with_status(self, url: str) -> tuple[str, int]:
        """
        Fetch content and return status code.

        Args:
            url: URL to fetch

        Returns:
            Tuple of (content, status_code)

        Raises:
            requests.RequestException: If fetch fails
        """
        session = self._get_session()

        response = session.get(url, timeout=self.timeout)
        response.raise_for_status()

        return response.text, response.status_code

    def close(self):
        """Close the session and cleanup resources."""
        if self._session:
            self._session.close()
            self._session = None

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
