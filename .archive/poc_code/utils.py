import datetime as dt
import hashlib
import os
import typing as t

import requests
from bs4 import BeautifulSoup


def create_get_data_dir(key: str, url: str) -> str:
    url_hashed = hashlib.md5(url.encode()).hexdigest()
    dir_key = '{}_{}'.format(key, url_hashed)
    try:
        os.mkdir(f'data/{dir_key}')
    except FileExistsError:
        pass
    return dir_key


def fetch_page(url: str) -> str:
    rv = requests.get(url)
    return rv.text


def remove_tags(html: str, tags: t.Optional[list[str]] = None) -> str:
    # parse html content
    soup = BeautifulSoup(html, 'html.parser')

    if not tags:
        tags = ['style', 'script', 'input']

    for descoped_tag in tags:
        for tag in soup.find_all(descoped_tag):
            tag.decompose()

    # return data by retrieving the tag content
    return str(soup)


def chunk_text(text: str, chunk_size: int) -> list:
    return [text[i : i + chunk_size] for i in range(0, len(text), chunk_size)]


def get_timestamp() -> int:
    return int(dt.datetime.now(dt.timezone.utc).timestamp())


def save_page(timestamp: int, page: str, data_dir: str):
    with open('data/{}/{}.html'.format(data_dir, timestamp), 'w') as f:
        f.write(page)


def get_page_hash(page: str) -> str:
    return hashlib.md5(page.encode()).hexdigest()


def has_changed(page_1: str, page_2: str) -> bool:
    return get_page_hash(page_1) != get_page_hash(page_2)


def open_read_file(file_path: str) -> str:
    with open(file_path, 'r') as f:
        return f.read()
