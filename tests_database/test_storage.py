"""Integration tests run against an isolated PostgreSQL database, never SQLite."""
import os

import pytest
from sqlalchemy import text

from storage.app import create_app
from storage.models import User
from sqlalchemy.orm import Session


@pytest.fixture()
def client():
    app = create_app(os.environ['TEST_DATABASE_URL'])
    app.config['TESTING'] = True
    engine = app.extensions['engine']
    with engine.begin() as conn:
        conn.execute(text('TRUNCATE users, matrices, cells, operations RESTART IDENTITY CASCADE'))
    with Session(engine) as session, session.begin():
        session.add_all([User(name='Test'), User(name='Other')])
    yield app.test_client()
    engine.dispose()


def create(client):
    r = client.post('/api/matrices', json={'title': 'Example', 'matrix': [[1, 2], [9, 4]]})
    assert r.status_code == 201
    return r.json['id']


def test_crud_and_cascade(client):
    mid = create(client)
    assert client.get(f'/api/matrices/{mid}').json['matrix'] == [[1, 2], [9, 4]]
    assert client.put(f'/api/matrices/{mid}', json={'title': 'Renamed'}).json['title'] == 'Renamed'
    result = client.post(f'/api/matrices/{mid}/operations')
    assert result.status_code == 201
    assert result.json['matrix'] == [[9, 4], [1, 2]]
    assert len(client.get('/api/operations').json) == 1
    assert client.delete(f'/api/matrices/{mid}').status_code == 204
    assert client.get('/api/operations').json == []
    assert client.get(f'/api/matrices/{mid}').status_code == 404


@pytest.mark.parametrize('matrix', [[], [[1], [2, 3]], [[True]], [['bad']], [[float('nan')]]])
def test_invalid_matrix(client, matrix):
    assert client.post('/api/matrices', json={'matrix': matrix}).status_code == 400


def test_profiles_filter_preferences(client):
    mid = create(client)
    client.post(f'/api/matrices/{mid}/operations')
    assert client.get('/api/operations?user_id=2').json == []
    assert client.get(f'/api/matrices/{mid}?user_id=2').status_code == 404
    assert client.get('/api/operations?q=Example').json[0]['title'] == 'Example'
    assert client.get('/api/operations?q=%27%20OR%201=1--').json == []
    assert client.put('/api/preferences', json={'sort_order': 'asc'}).status_code == 200
    assert client.get('/api/users').json[0]['sort_order'] == 'asc'
    assert client.put('/api/preferences', json={'sort_order': 'DROP'}).status_code == 400


def test_statistics(client):
    assert client.get('/api/analytics').json['count'] == 0
    mid = create(client)
    client.post(f'/api/matrices/{mid}/operations')
    a = client.get('/api/analytics').json
    assert (a['count'], a['mean'], a['std']) == (1, 4.0, 0.0)


@pytest.mark.parametrize('payload', [[], None, {'title': ''}, {'title': 123}])
def test_invalid_update(client, payload):
    mid = create(client)
    assert client.put(f'/api/matrices/{mid}', json=payload).status_code in (400, 415)
    assert client.get(f'/api/matrices/{mid}').json['title'] == 'Example'


def test_constraints_and_rollback(client):
    engine = client.application.extensions['engine']
    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError), engine.begin() as conn:
        conn.execute(text("INSERT INTO matrices(user_id,title,rows,columns) VALUES(999,'bad',2,2)"))
    with engine.connect() as conn:
        assert conn.scalar(text('SELECT count(*) FROM matrices')) == 0


def test_missing_and_bad_requests(client):
    assert client.post('/api/matrices/999/operations').status_code == 404
    assert client.get('/api/operations?user_id=no').status_code == 400
    assert client.get('/api/operations?sort=no').status_code == 400
    assert client.get('/api/operations?user_id=999').status_code == 404
    assert client.get('/').status_code == 200


def test_sort_and_literal_wildcard(client):
    mid = create(client)
    for _ in range(2):
        client.post(f'/api/matrices/{mid}/operations')
    assert [r['id'] for r in client.get('/api/operations?sort=asc').json] == [1, 2]
    assert [r['id'] for r in client.get('/api/operations?sort=desc').json] == [2, 1]
    assert client.get('/api/operations?q=%25').json == []


def test_expert_reads_real_postgresql(client):
    from expert.sources import from_database
    from expert.engine import evaluate
    mid = create(client)
    records = from_database(os.environ['TEST_DATABASE_URL'])
    assert len(records) == 1
    assert records[0]['id'] == mid
    assert records[0]['matrix'] == [[1, 2], [9, 4]]
    assert evaluate(records[0]['matrix'])['facts']['action'] == 'swap'
    assert client.get(f'/api/matrices/{mid}').json['matrix'] == [[1, 2], [9, 4]]
    assert client.get('/api/operations').json == []
