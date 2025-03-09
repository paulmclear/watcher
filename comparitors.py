import abc

from markdownify import markdownify as md

from utils import has_changed, remove_tags


class AbstractComparitor(abc.ABC):
    @abc.abstractmethod
    def is_different(self, a, b) -> bool:
        pass

    @abc.abstractmethod
    def format_for_compare(self, content: str) -> str:
        pass


class BaseComparitor(AbstractComparitor):
    def is_different(self, a, b) -> bool:
        changed = has_changed(
            self.format_for_compare(a),
            self.format_for_compare(b)
        )
        return changed

    @abc.abstractmethod
    def format_for_compare(self, content: str) -> str:
        pass


class HTMLComparitor(BaseComparitor, AbstractComparitor):
    def format_for_compare(self, content: str) -> str:
        # left_comp = BeautifulSoup(page_left, 'html.parser').prettify().splitlines()
        # right_comp = BeautifulSoup(page_right, 'html.parser').prettify().splitlines()
        return remove_tags(
            content,
            tags=['style', 'script', 'input', 'meta']
        )


class MarkdownComparitor(BaseComparitor, AbstractComparitor):
    def format_for_compare(self, content: str) -> str:
        return md(content)


STRATEGY_MAP = {
    'HTML': HTMLComparitor,
    'MARKDOWN': MarkdownComparitor
}