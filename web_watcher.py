import datetime as dt
from difflib import HtmlDiff

from comparitors import STRATEGY_MAP, AbstractComparitor
from hash_index import HashIndex
from utils import (create_get_data_dir, fetch_page, get_page_hash,
                   get_timestamp, open_read_file, remove_tags, save_page)


class WebWatcher:
    def __init__(
        self,
        key: str,
        url: str,
        compare_strategy: str = 'MARKDOWN'
    ):
        self.key = key
        self.url = url
        self.data_dir = create_get_data_dir(key, url)
        self.index = HashIndex(f'data/{self.data_dir}')
        self.compare_strategy = compare_strategy

    @property
    def files(self):
        return [
            f'{item["ts"]}.html'
            for item in self.index.index
        ]

    def get_info(self):
        return {
            'key': self.key,
            'url': self.url,
            'compare_strategy': self.compare_strategy,
            'data_dir': self.data_dir,
            'baseline_timestamp': dt.datetime.fromtimestamp(self.index.get_entry(0)['ts']),
            'last_checked': dt.datetime.fromtimestamp(self.index.get_entry(-1)['ts']),
        }

    def remove_entry(self, index: int):
        self.index.delete_entry(index)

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
        # page_soup = BeautifulSoup(page, 'html.parser')
        comparitor: AbstractComparitor = STRATEGY_MAP[self.compare_strategy]()
        page_formatted = comparitor.format_for_diff(page)

        with open('data/{}/{}.page'.format(self.data_dir, index), 'w') as f:
            try:
                f.write(page_formatted)
            except TypeError:
                f.write(str(page_formatted))

    def compare_pages(
        self,
        left: int = -2,
        right: int = -1,
    ) -> bool:
        files = self.files

        page_left = open_read_file('data/{}/{}'.format(self.data_dir, files[left]))
        page_right = open_read_file('data/{}/{}'.format(self.data_dir, files[right]))

        comparitor: AbstractComparitor = STRATEGY_MAP[self.compare_strategy]()
        change = comparitor.is_different(page_left, page_right)

        # if no change, return
        if not change:
            print(' <i> No change detected')
            return False

        left_comp = comparitor.format_for_diff(page_left)
        right_comp = comparitor.format_for_diff(page_right)
        
        # import pdb; pdb.set_trace()
        
        # assert isinstance(left_comp, list)
        # assert isinstance(right_comp, list)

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
    print(f':: Checking {key}')

    watcher = WebWatcher(key, url, compare_strategy=compare_strategy)

    if force_refresh or input('Do you want to refresh the source data? (y/n)') == 'y':
        watcher.refresh_source_data()

    if force_compare or input('Do you want to compare the pages? (y/n)') == 'y':
        watcher.compare_hashes()
        watcher.compare_pages()


def run_web_watchers(watchers: dict[str, dict], force_refresh: bool = False, force_compare: bool = False) -> None:
    for key, config in watchers.items():
        if config['enabled']:
            run_one_web_watcher(
                key, config['url'], force_refresh, 
                force_compare,
                compare_strategy=config['compare_strategy'])
