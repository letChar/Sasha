"""Compact factual output for the laboratory evidence terminal."""
import json
import subprocess
import sys
from pathlib import Path

from sqlalchemy import inspect, text

from storage.app import create_app

stage = sys.argv[1]
app = create_app()
engine = app.extensions['engine']
client = app.test_client()
if stage == 'schema':
    with engine.connect() as connection:
        print(connection.scalar(text('SELECT version()')).split(' on ')[0])
        print('Alembic revision:', connection.scalar(text('SELECT version_num FROM alembic_version')))
    for table in inspect(engine).get_table_names():
        print(table, ':', ', '.join(c['name'] for c in inspect(engine).get_columns(table)))
elif stage == 'models':
    lines = Path('storage/models.py').read_text(encoding='utf-8').splitlines()
    print('\n'.join(lines[19:37]))
elif stage == 'api':
    for rule in app.url_map.iter_rules():
        if rule.rule.startswith('/api'):
            print(','.join(sorted(rule.methods - {'OPTIONS', 'HEAD'})), rule.rule)
elif stage == 'invalid':
    print('POST /api/matrices  {"matrix": [[1], [2, 3]]}')
    r = client.post('/api/matrices', json={'matrix': [[1], [2, 3]]})
    print('HTTP', r.status_code, json.dumps(r.json, ensure_ascii=False))
    print('Corrective action: make rows equal in length.')
elif stage == 'corrected':
    print('POST /api/matrices {"title":"API verification","matrix":[[1,2],[9,4]]}')
    r = client.post('/api/matrices', json={'title': 'API verification', 'matrix': [[1, 2], [9, 4]]})
    print('HTTP', r.status_code, r.json)
    mid = r.json['id']
    for method, path, payload in [
        ('POST', f'/api/matrices/{mid}/operations', {}),
        ('GET', f'/api/matrices/{mid}', None),
        ('PUT', f'/api/matrices/{mid}', {'title': 'Verified'}),
        ('DELETE', f'/api/matrices/{mid}', None),
        ('GET', f'/api/matrices/{mid}', None),
    ]:
        r = client.open(path, method=method, json=payload)
        print(method, path, '->', r.status_code, r.json if r.is_json else '(empty)')
elif stage == 'analytics':
    print(Path('storage/analytics.py').read_text(encoding='utf-8'))
    print('GET /api/analytics:', json.dumps(client.get('/api/analytics').json, ensure_ascii=False))
elif stage == 'migration':
    for args in [('current',), ('downgrade', '001'), ('current',), ('upgrade', 'head'), ('current',)]:
        print('$ alembic', *args, flush=True)
        subprocess.run([str(Path(sys.executable).parent / 'alembic.exe'), *args], check=True)
    with engine.connect() as connection:
        print('Preserved operations:', connection.scalar(text('SELECT count(*) FROM operations')))
elif stage == 'workflow':
    print(Path('.github/workflows/database.yml').read_text(encoding='utf-8'))
