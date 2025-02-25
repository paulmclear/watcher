import os
import datetime as dt
import hashlib

from bs4 import BeautifulSoup
import requests


def create_get_data_dir(url: str) -> str:
    url_hashed = hashlib.md5(url.encode()).hexdigest()
    try:
        os.mkdir('data/{}'.format(url_hashed))
    except FileExistsError:
        pass
    return url_hashed


def fetch_page(url: str) -> str:
    rv = requests.get(url)
    return rv.text


def remove_tags(html: str) -> str:
    # parse html content
    soup = BeautifulSoup(html, 'html.parser')

    for data in soup(['style', 'script', 'input']):
        # Remove tags
        data.decompose()

    # return data by retrieving the tag content
    return ' '.join(soup.stripped_strings)


def get_timestamp() -> int:
    return int(dt.datetime.now(dt.timezone.utc).timestamp())


def save_page(url: str, timestamp: int, page: str, data_dir: str):
    with open('data/{}/{}.html'.format(data_dir, timestamp), 'w') as f:
        f.write(page)


def get_page_hash(page: str) -> str:
    return hashlib.md5(page.encode()).hexdigest()


def has_changed(page_1: str, page_2: str) -> bool:
    return get_page_hash(page_1) != get_page_hash(page_2)


def open_read_file(file_path: str) -> str:
    with open(file_path, 'r') as f:
        return f.read()
