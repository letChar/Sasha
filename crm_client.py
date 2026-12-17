"""Синхронизация счёта за одну операцию над матрицей."""
import argparse
import json
import logging
import os
from pathlib import Path

import requests
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from storage.models import Matrix, Operation
from storage.database import make_engine
from crm_demo import URL


def invoice(number, payment, engine):
    # Счёт привязан к запуску, поскольку матрицу можно обработать повторно.
    with Session(engine) as db:
        op = db.get(Operation, number)
        if not op:
            raise ValueError('Unknown operation')
        matrix = db.get(Matrix, op.matrix_id)
        return dict(order=number, customer=matrix.user_id,
                    matrix=matrix.id, calculation='done', payment=payment)


def call(method, url, item):
    number = item['order']
    try:
        body = item if method == 'PUT' else None
        r = requests.request(method, f'{url}/{number}', json=body,
                             timeout=5, allow_redirects=False)
        logging.info('%s order=%s HTTP %s', method, number, r.status_code)
        if method == 'GET' and r.status_code == 404:
            if r.json() == {'error': 'missing'}:
                return None
        r.raise_for_status()
        result = r.json()
        if r.status_code not in (200, 201) or not isinstance(result, dict):
            raise ValueError('Unexpected response')
        if result.get('order') != number:
            raise ValueError('Wrong order')
        return result
    except (requests.RequestException, ValueError) as exc:
        logging.error('%s order=%s %s', method, number, type(exc).__name__)
        raise RuntimeError(type(exc).__name__) from exc


def sync(url, item):
    # Повтор события не требует записи.
    old = call('GET', url, item)
    if old == item:
        return 'unchanged'
    if call('PUT', url, item) != item:
        raise RuntimeError('Write mismatch')
    return 'created' if old is None else 'updated'


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('order', type=int)
    parser.add_argument('payment', choices=['pending', 'paid'])
    args = parser.parse_args()
    logging.basicConfig(filename='crm_sync.log', level=logging.INFO,
                        format='%(asctime)s %(levelname)s %(message)s')
    try:
        config = json.loads(Path('config.json').read_text('utf-8-sig'))
        engine = make_engine(os.getenv('CRM_STORAGE_URL', URL))
        deal = invoice(args.order, args.payment, engine)
        print(sync(config['crm_url'].rstrip('/'), deal), deal)
    except (OSError, KeyError, ValueError, RuntimeError, SQLAlchemyError) as e:
        logging.error('order=%s %s', args.order, type(e).__name__)
        raise SystemExit(f'Sync failed: {e if isinstance(e, RuntimeError) else type(e).__name__}')
