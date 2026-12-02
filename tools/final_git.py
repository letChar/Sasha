import subprocess

for command in [
    ['git', 'push', 'origin', 'main'],
    ['git', 'tag', '-a', 'v1.2.0', '-m', 'Хранилище данных и интерфейс'],
    ['git', 'push', 'origin', 'v1.2.0'],
    ['git', 'log', '--oneline', '--graph', '-6'],
]:
    print('$', ' '.join(command), flush=True)
    subprocess.run(command, check=True)
