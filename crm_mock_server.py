"""Локальный учебный HTTP-сервис для карточек 1С:CRM."""
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, render_template, request

app = Flask(__name__)
app.config['DB'] = 'artifacts/deals.db'


def connect():
    db = sqlite3.connect(app.config['DB'])
    db.row_factory = sqlite3.Row
    db.execute('CREATE TABLE IF NOT EXISTS deals ("order" INTEGER PRIMARY KEY,'
               'customer INTEGER, matrix INTEGER, calculation TEXT, payment TEXT)')
    return db


@app.route('/hs/matrix/v1/deals/<int:number>', methods=['GET', 'PUT'])
def deal(number):
    with closing(connect()) as db, db:
        if request.method == 'PUT':
            db.execute('BEGIN IMMEDIATE')
        row = db.execute('SELECT * FROM deals WHERE "order"=?', (number,)).fetchone()
        if request.method == 'GET':
            return dict(row) if row else ({'error': 'missing'}, 404)
        data = request.get_json(silent=True)
        ids = ('order', 'customer', 'matrix')
        if (not isinstance(data, dict) or set(data) != set(ids + ('calculation', 'payment'))
                or any(type(data[k]) is not int or not 0 < data[k] < 2**63 for k in ids)
                or data['order'] != number or data['calculation'] != 'done'
                or data['payment'] not in ('pending', 'paid')):
            return {'error': 'invalid'}, 422
        if row and (any(row[k] != data[k] for k in ids)
                    or row['payment'] == 'paid' and data['payment'] != 'paid'):
            return {'error': 'conflict'}, 409
        db.execute('INSERT INTO deals VALUES (:order,:customer,:matrix,:calculation,:payment) '
                   'ON CONFLICT("order") DO UPDATE SET payment=excluded.payment', data)
        return data, 200 if row else 201


@app.get('/')
def index():
    with closing(connect()) as db:
        return render_template('crm.html', deals=db.execute('SELECT * FROM deals').fetchall())


if __name__ == '__main__':
    Path('artifacts').mkdir(exist_ok=True)
    app.run('127.0.0.1', 8080)
