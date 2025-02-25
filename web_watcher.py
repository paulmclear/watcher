import os
from difflib import SequenceMatcher, HtmlDiff

from bs4 import BeautifulSoup

from utils import (
    create_get_data_dir,
    fetch_page,
    get_page_hash,
    get_timestamp,
    has_changed,
    open_read_file,
    remove_tags,
    save_page,
)
from hash_index import HashIndex


def run_web_watchers(urls: dict[str, str]) -> None:
    for key, url in urls.items():
        print(':: Checking {}'.format(key))

        data_dir = create_get_data_dir(url)
        index = HashIndex('data/{}'.format(data_dir))

        if input('Do you want to refresh the source data? (y/n)') == 'y':
            page = fetch_page(url)
            page_content = remove_tags(page)

            ts = get_timestamp()
            h = get_page_hash(page_content)

            # save the page
            save_page(url=url, timestamp=ts, page=page_content, data_dir=data_dir)

            # add the hash to the index
            index.add_entry(ts, h)
            index.save()

        files = [
            f
            for f in sorted(os.listdir('data/{}'.format(data_dir)))
            if f.endswith('.html')
        ]

        if len(files) == 0:
            print(' -- No files to check - try creating baseline first')

        elif len(files) == 1:
            print(' -- Baseline created')

        else:
            hash_1 = index.get_entry(-2)
            hash_2 = index.get_entry(-1)

            print(' -- Comparing {} with {}'.format(hash_1['ts'], hash_2['ts']))
            hashes_differ = hash_1['h'] != hash_2['h']
            print(' -- Hashes differ: {}'.format(hashes_differ))

            compare = input('Do you want to compare the pages? (y/n)')
            if compare == 'y':
                page_1 = open_read_file('data/{}/{}'.format(data_dir, files[-2]))
                page_2 = open_read_file('data/{}/{}'.format(data_dir, files[-1]))

                change = has_changed(page_1=page_1, page_2=page_2)

                if change:
                    print(' <!!!> Change detected')

                    page_1_soup = BeautifulSoup(page_1, 'html.parser')
                    page_2_soup = BeautifulSoup(page_2, 'html.parser')

                    # compare pretty versions of the pages
                    diff = SequenceMatcher(
                        lambda x: x == ' ',
                        page_1_soup.prettify(),
                        page_2_soup.prettify(),
                    )

                    differ = HtmlDiff()
                    diff = differ.make_file(
                        fromlines=page_1_soup.prettify().splitlines(),
                        tolines=page_2_soup.prettify().splitlines(),
                    )

                    with open(f'data/{data_dir}/diff.html', 'w') as f:
                        f.write(diff)

                else:
                    print(' <i> No change')
