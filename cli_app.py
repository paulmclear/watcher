import json

import typer

from web_watcher import run_web_watchers

app = typer.Typer()


@app.command()
def run_watchers():
    with open('config.json') as f:
        config = json.load(f)

    urls = config['web']

    run_web_watchers(urls)


if __name__ == '__main__':
    app()
