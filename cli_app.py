import json

import typer
from rich import print

from web_watcher import run_web_watchers, run_one_web_watcher, WebWatcher

app = typer.Typer()


@app.command()
def baseline_all():
    with open('config.json') as f:
        config = json.load(f)

    watchers = config['web']
    for key, url in watchers.items():
        watcher = WebWatcher(key, url)
        watcher.refresh_source_data()

@app.command()
def run_all():
    with open('config.json') as f:
        config = json.load(f)

    run_web_watchers(config['web'])

@app.command()
def run(key: str, compare_strategy: str = 'MARKDOWN'):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        run_one_web_watcher(key, config['web'][key], compare_strategy=compare_strategy)
    else:
        print('Key not found in config file')

@app.command()
def info(key: str):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        watcher = WebWatcher(key, config['web'][key])
        print(watcher.get_info())
    else:
        print('Key not found in config file')

@app.command()
def compare(key: str, left: int = -2, right: int = -1):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        watcher = WebWatcher(key, config['web'][key])
        watcher.compare_pages(left, right, 'HTML')
    else:
        print('Key not found in config file')

@app.command()
def show_page(key: str, index: int = -1):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        watcher = WebWatcher(key, config['web'][key])
        watcher.show_page(index)
    else:
        print('Key not found in config file')

@app.command()
def remove_entry(key: str, entry_index: int):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        watcher = WebWatcher(key, config['web'][key])
        watcher.remove_entry(entry_index)
        print('Entry removed')
    else:
        print('Key not found in config file')

@app.command()
def print_files(key: str):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        watcher = WebWatcher(key, config['web'][key])
        print(watcher.files)
    else:
        print('Key not found in config file')


if __name__ == '__main__':
    app()
