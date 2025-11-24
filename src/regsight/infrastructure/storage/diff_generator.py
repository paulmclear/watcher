"""Diff generation for comparing HTML snapshots."""

import difflib
from pathlib import Path


class DiffGenerator:
    """Generates HTML diffs between snapshots."""

    def __init__(self, base_path: str):
        """
        Initialize diff generator.

        Args:
            base_path: Root directory for diff storage
        """
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    def generate_html_diff(
        self, old_content: str, new_content: str, alert_uuid: str
    ) -> str:
        """
        Generate side-by-side HTML diff.

        Args:
            old_content: Old HTML content
            new_content: New HTML content
            alert_uuid: UUID of the alert

        Returns:
            Path to generated diff file
        """
        # Split content into lines for diffing
        old_lines = old_content.splitlines(keepends=True)
        new_lines = new_content.splitlines(keepends=True)

        # Generate HTML diff using difflib without column headers
        differ = difflib.HtmlDiff(wrapcolumn=80)
        diff_table = differ.make_table(
            old_lines,
            new_lines,
            fromdesc='',  # Empty to avoid duplicate headers
            todesc='',
            context=True,
            numlines=3,
        )

        # Add custom header row to the table
        # Insert after the opening <table> tag
        diff_table = diff_table.replace(
            '<table class="diff"',
            '''<table class="diff"'''
        ).replace(
            '<tbody>',
            '''<thead>
                <tr>
                    <th class="diff_next"></th>
                    <th colspan="2" class="diff_header">Old Version</th>
                    <th class="diff_next"></th>
                    <th colspan="2" class="diff_header">New Version</th>
                </tr>
            </thead>
            <tbody>''',
            1  # Only replace first occurrence
        )

        # Wrap table in a container - styles are in base.html to prevent injection issues
        diff_html = f'''<div class="diff-container">
    <div class="legend">
        <div class="legend-title">Legend</div>
        <div class="legend-items">
            <div class="legend-item">
                <div class="legend-color added"></div>
                <span>Added</span>
            </div>
            <div class="legend-item">
                <div class="legend-color changed"></div>
                <span>Changed</span>
            </div>
            <div class="legend-item">
                <div class="legend-color deleted"></div>
                <span>Deleted</span>
            </div>
        </div>
    </div>
    {diff_table}
</div>'''

        # Save diff to file
        diff_file = self.base_path / f'alert_{alert_uuid}.html'
        diff_file.write_text(diff_html, encoding='utf-8')

        return str(diff_file)

    def generate_unified_diff(self, old_content: str, new_content: str) -> str:
        """
        Generate unified diff (like git diff).

        Args:
            old_content: Old content
            new_content: New content

        Returns:
            Unified diff as string
        """
        old_lines = old_content.splitlines(keepends=True)
        new_lines = new_content.splitlines(keepends=True)

        diff = difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile='previous',
            tofile='current',
            lineterm='',
        )

        return ''.join(diff)

    def load_diff(self, file_path: str) -> str:
        """
        Load a generated diff file.

        Args:
            file_path: Path to the diff file

        Returns:
            Diff HTML content

        Raises:
            FileNotFoundError: If diff file doesn't exist
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f'Diff file not found: {file_path}')

        return path.read_text(encoding='utf-8')

    def diff_exists(self, alert_uuid: str) -> bool:
        """
        Check if a diff exists for an alert.

        Args:
            alert_uuid: UUID of the alert

        Returns:
            True if diff exists, False otherwise
        """
        diff_file = self.base_path / f'alert_{alert_uuid}.html'
        return diff_file.exists()

    def delete_diff(self, alert_uuid: str) -> bool:
        """
        Delete a diff file.

        Args:
            alert_uuid: UUID of the alert

        Returns:
            True if file was deleted, False if it didn't exist
        """
        diff_file = self.base_path / f'alert_{alert_uuid}.html'
        if diff_file.exists():
            diff_file.unlink()
            return True
        return False
