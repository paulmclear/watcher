import os
import datetime as dt
from difflib import HtmlDiff, SequenceMatcher

from bs4 import BeautifulSoup
from markdownify import markdownify as md

from hash_index import HashIndex
from utils import (create_get_data_dir, fetch_page, get_page_hash,
                   get_timestamp, has_changed, open_read_file, remove_tags,
                   save_page, chunk_text)
from comparitors import STRATEGY_MAP, AbstractComparitor


class WebWatcher:
    def __init__(self, key: str, url: str):
        self.key = key
        self.url = url
        self.data_dir = create_get_data_dir(key, url)
        self.index = HashIndex('data/{}'.format(self.data_dir))

    def get_info(self):
        return {
            'key': self.key,
            'url': self.url,
            'data_dir': self.data_dir,
            'baseline_timestamp': dt.datetime.fromtimestamp(self.index.get_entry(0)['ts']),
            'last_checked': dt.datetime.fromtimestamp(self.index.get_entry(-1)['ts']),
        }

    def remove_entry(self, index: int):
        self.index.delete_entry(index)

    @property
    def files(self):
        return [
            f'{item["ts"]}.html'
            for item in self.index.index
        ]

    def refresh_source_data(self):
        page = fetch_page(self.url)
        page_content = str(remove_tags(page))

        ts = get_timestamp()
        h = get_page_hash(page_content)

        # save the page
        save_page(page=page_content, timestamp=ts, data_dir=self.data_dir)

        # add the hash to the index
        self.index.add_entry(ts, h)
        self.index.save()

    def compare_hashes(self, left: int = -2, right: int = -1) -> bool:
        files = self.files

        if len(files) == 0:
            print(' -- No files to check - try creating baseline first')
            return False

        if len(files) == 1:
            print(' -- Only baseline exists - try creating a new entry first')
            return False

        hash_left = self.index.get_entry(left)
        hash_right = self.index.get_entry(right)

        print(' -- Comparing {} with {}'.format(hash_left['ts'], hash_right['ts']))
        hashes_differ = hash_left['h'] != hash_right['h']
        print(' -- Hashes differ: {}'.format(hashes_differ))

        return hashes_differ

    def show_page(self, index: int):
        files = self.files

        page = open_read_file('data/{}/{}'.format(self.data_dir, files[index]))
        page_soup = BeautifulSoup(page, 'html.parser')

        with open('data/{}/{}.html'.format(self.data_dir, index), 'w') as f:
            f.write(page_soup.prettify())

    def compare_pages(
        self,
        left: int = -2,
        right: int = -1,
        compare_strategy: str = 'HTML'
    ) -> bool:
        files = self.files

        page_left = open_read_file('data/{}/{}'.format(self.data_dir, files[left]))
        page_right = open_read_file('data/{}/{}'.format(self.data_dir, files[right]))

        comparitor: AbstractComparitor = STRATEGY_MAP[compare_strategy]()
        change = comparitor.is_different(page_left, page_right)

        # if no change, return
        if not change:
            print(' <i> No change detected')
            return False

        left_comp = comparitor.format_for_compare(page_left)
        right_comp = comparitor.format_for_compare(page_right)

        # create a diff file
        print(' <!!!> Change detected ... creating diff file')
        differ = HtmlDiff(wrapcolumn=80)
        diff = differ.make_file(
            fromlines=left_comp,
            tolines=right_comp
        )
        with open(f'data/{self.data_dir}/diff.html', 'w') as f:
            f.write(diff)

        return True


def run_one_web_watcher(
    key: str,
    url: str,
    force_refresh: bool = False,
    force_compare: bool = False,
    compare_strategy: str = 'MARKDOWN'
) -> None:
    print(':: Checking {}'.format(key))

    watcher = WebWatcher(key, url)

    if force_refresh or input('Do you want to refresh the source data? (y/n)') == 'y':
        watcher.refresh_source_data()

    if force_compare or input('Do you want to compare the pages? (y/n)') == 'y':
        watcher.compare_hashes()
        watcher.compare_pages(compare_strategy=compare_strategy)


def run_web_watchers(urls: dict[str, str], force_refresh: bool = False, force_compare: bool = False) -> None:
    for key, url in urls.items():
        run_one_web_watcher(key, url, force_refresh, force_compare)
