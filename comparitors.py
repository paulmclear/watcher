import abc

from markdownify import markdownify
from bs4 import BeautifulSoup

from utils import has_changed, remove_tags


class AbstractComparitor(abc.ABC):
    @abc.abstractmethod
    def is_different(self, a, b) -> bool:
        pass

    @abc.abstractmethod
    def format_for_compare(self, content: str) -> str:
        pass

    def format_for_diff(self, content: str) -> str|list:
        return self.format_for_compare(content)


class BaseComparitor():
    def is_different(self, a, b) -> bool:
        changed = has_changed(
            self.format_for_compare(a),
            self.format_for_compare(b)
        )
        return changed

    def format_for_compare(self, content: str) -> str:
        return content


class HTMLComparitor(BaseComparitor, AbstractComparitor):
    def format_for_compare(self, content: str) -> str:
        return remove_tags(
            content,
            tags=['style', 'script', 'input', 'meta']
        )
    
    def format_for_diff(self, content: str) -> list[str]:
        return self.format_for_compare(content).splitlines()
    

class MarkdownComparitor(BaseComparitor, AbstractComparitor):
    def format_for_compare(self, content: str) -> str:
        content = str(BeautifulSoup(content, 'html.parser').prettify())
        return markdownify(content)

    def format_for_diff(self, content: str) -> list[str]:
        return self.format_for_compare(content).splitlines()


STRATEGY_MAP = {
    'HTML': HTMLComparitor,
    'MARKDOWN': MarkdownComparitor
}