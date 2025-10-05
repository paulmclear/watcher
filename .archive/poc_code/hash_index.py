import json
import os


class HashIndex:
    def __init__(self, path: str):
        self.path = path
        self.index_file = path + '/index.json'
        self.index = []

        if os.path.exists(self.index_file):
            with open(self.index_file, 'r') as f:
                self.index = sorted(json.load(f), key=lambda x: x['ts'])

    def add_entry(self, timestamp: int, h_value: str) -> None:
        self.index.append({'ts': timestamp, 'h': h_value})

    def delete_entry(self, index: int) -> None:
        self.index.pop(index)
        self.save()

    def get_entry(self, index: int) -> dict:
        return self.index[index]

    def save(self) -> None:
        with open(self.index_file, 'w') as f:
            json.dump(self.index, f, indent=4)
