from unittest.mock import patch

import pytest
import requests

from crm_client import sync

ITEM = dict(order=1, customer=1, matrix=1, calculation='done', payment='paid')


def response(status, body):
    r = requests.Response()
    r.status_code = status
    r._content = requests.models.complexjson.dumps(body).encode()
    return r


@patch('crm_client.requests.request')
def test_create(http):
    http.side_effect = [response(404, {'error': 'missing'}), response(201, ITEM)]
    assert sync('api', ITEM) == 'created'
    http.assert_called_with('PUT', 'api/1', json=ITEM, timeout=5, allow_redirects=False)


@patch('crm_client.requests.request')
def test_payment(http):
    http.side_effect = [response(200, dict(ITEM, payment='pending')), response(200, ITEM)]
    assert sync('api', ITEM) == 'updated'
    assert [c.args[0] for c in http.call_args_list] == ['GET', 'PUT']


@patch('crm_client.requests.request')
def test_repeat(http):
    http.return_value = response(200, ITEM)
    assert sync('api', ITEM) == 'unchanged'
    http.assert_called_once_with('GET', 'api/1', json=None, timeout=5, allow_redirects=False)


@patch('crm_client.requests.request')
def test_timeout(http):
    http.side_effect = requests.Timeout()
    with pytest.raises(RuntimeError, match='Timeout'):
        sync('api', ITEM)
    assert http.call_count == 1


@patch('crm_client.requests.request')
def test_http_error(http):
    http.return_value = response(503, {'error': 'busy'})
    with pytest.raises(RuntimeError, match='HTTPError'):
        sync('api', ITEM)
    assert http.call_count == 1
