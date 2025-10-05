import json


def main(config_file='config.json'):
    migrated_config = {}

    with open(config_file, 'r') as f:
        config = json.load(f)['web']

    for key, url in config.items():
        migrated_config[key] = {
            'title': key.replace('_', ' '),
            'url': url,
            'compare_strategy': 'MARKDOWN',
            'enabled': True,
        }

    migrated_name = config_file.replace('.json', '_migrated.json')
    with open(migrated_name, 'w') as f:
        json.dump({'web': migrated_config}, f, indent=4)


if __name__ == '__main__':
    main(config_file='config_backup.json')
