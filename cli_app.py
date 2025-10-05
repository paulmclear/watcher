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
    for key, config in watchers.items():
        if config['enabled']:
            watcher = WebWatcher(key, config['url'], config['compare_strategy'])
            watcher.refresh_source_data()

@app.command()
def run_all(force: bool = True):
    with open('config.json') as f:
        config = json.load(f)

    run_web_watchers(
        watchers=config['web'],
        force_refresh=force,
        force_compare=force
    )

@app.command()
def run(key: str, force: bool = True):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        run_one_web_watcher(
            key=key,
            url=config['web'][key]['url'], 
            compare_strategy=config['web'][key]['compare_strategy'],
            force_refresh=force,
            force_compare=force
        )
    else:
        print('Key not found in config file')

@app.command()
def info(key: str):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        watcher = WebWatcher(
            key=key,
            url=config['web'][key]['url'],
            compare_strategy=config['web'][key]['compare_strategy']
        )
        print(watcher.get_info())
    else:
        print('Key not found in config file')

@app.command()
def compare(key: str, left: int = -2, right: int = -1, compare_strategy: str = 'MARKDOWN'):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        watcher = WebWatcher(
            key, 
            url=config['web'][key]['url'],
            compare_strategy=config['web'][key]['compare_strategy']
        )
        watcher.compare_pages(left, right)
    else:
        print('Key not found in config file')

@app.command()
def show_page(key: str, index: int = -1, compare_strategy: str = 'MARKDOWN'):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        watcher = WebWatcher(
            key, 
            url=config['web'][key]['url'],
            compare_strategy=config['web'][key]['compare_strategy']
        )
        watcher.show_page(index)
    else:
        print('Key not found in config file')

@app.command()
def remove_entry(key: str, entry_index: int):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        watcher = WebWatcher(
            key, 
            url=config['web'][key]['url'],
            compare_strategy=config['web'][key]['compare_strategy']
        )
        watcher.remove_entry(entry_index)
        print('Entry removed')
    else:
        print('Key not found in config file')

@app.command()
def print_files(key: str):
    with open('config.json') as f:
        config = json.load(f)

    if key in config['web']:
        watcher = WebWatcher(
            key, 
            url=config['web'][key]['url'],
            compare_strategy=config['web'][key]['compare_strategy']
        )
        print(watcher.files)
    else:
        print('Key not found in config file')


if __name__ == '__main__':
    app()
