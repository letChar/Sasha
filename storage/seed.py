"""Idempotent sample data, through the same API as the browser."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from storage.app import create_app
from storage.models import User, Matrix


def main():
    app = create_app()
    with Session(app.extensions['engine']) as session, session.begin():
        if session.scalar(select(User.id)) is None:
            session.add_all([User(name='Попова Александра'), User(name='Гость')])
    with Session(app.extensions['engine']) as session:
        if session.scalar(select(Matrix.id)) is not None:
            print('Seed already present')
            return
    client = app.test_client()
    for title, values in [('Контрольный пример', [[1, 2], [9, 4]]),
                          ('Отрицательные числа', [[-9, 3], [7, -2]]),
                          ('Одна строка', [[1, 8, 3]]),
                          ('Матрица 3×4', [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]])]:
        response = client.post('/api/matrices', json={'title': title, 'matrix': values})
        assert response.status_code == 201
        response = client.post(f'/api/matrices/{response.json["id"]}/operations')
        assert response.status_code == 201
    print('PostgreSQL: 2 users, 4 matrices, 23 cells, 4 operations')


if __name__ == '__main__':
    main()
