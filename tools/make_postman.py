import json
from pathlib import Path

items = []
for name, method, path, body in [
    ('Profiles', 'GET', 'users', None),
    ('Create matrix', 'POST', 'matrices', {'title': 'Example', 'matrix': [[1, 2], [9, 4]]}),
    ('Read matrix', 'GET', 'matrices/{{matrix_id}}', None),
    ('Rename matrix', 'PUT', 'matrices/{{matrix_id}}', {'title': 'Renamed'}),
    ('Run operation', 'POST', 'matrices/{{matrix_id}}/operations', {}),
    ('History', 'GET', 'operations', None),
    ('Analytics', 'GET', 'analytics', None),
    ('Preferences', 'PUT', 'preferences', {'sort_order': 'desc'}),
    ('Delete matrix', 'DELETE', 'matrices/{{matrix_id}}', None),
]:
    request = {'method': method, 'header': [{'key': 'Content-Type', 'value': 'application/json'}],
               'url': '{{base_url}}/api/' + path}
    if body is not None:
        request['body'] = {'mode': 'raw', 'raw': json.dumps(body)}
    item = {'name': name, 'request': request}
    if name == 'Create matrix':
        item['event'] = [{'listen': 'test', 'script': {'type': 'text/javascript', 'exec': [
            'pm.test("Created", () => pm.response.to.have.status(201));',
            'pm.collectionVariables.set("matrix_id", pm.response.json().id);']}}]
    items.append(item)
collection = {'info': {'name': 'LR5 Matrix PostgreSQL API',
    'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'},
    'variable': [{'key': 'base_url', 'value': 'http://127.0.0.1:5055'},
                 {'key': 'matrix_id', 'value': '1'}], 'item': items}
Path('docs/matrix.postman_collection.json').write_text(
    json.dumps(collection, ensure_ascii=False, indent=2), encoding='utf-8')
