"""Flask REST API and personalized history panel (local educational app)."""
from flask import Flask, jsonify, render_template, request
from sqlalchemy import select
from sqlalchemy.orm import Session
from werkzeug.exceptions import HTTPException

from src.matrix_processor import swap_extreme_rows, _validated_copy
from storage.analytics import analyze
from storage.database import make_engine
from storage.models import Cell, Matrix, Operation, User


def create_app(url=None):
    app = Flask(__name__)
    app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024
    engine = make_engine(url)
    app.extensions['engine'] = engine

    @app.errorhandler(ValueError)
    def invalid(error):
        return jsonify(error=str(error)), 400

    @app.errorhandler(HTTPException)
    def http_error(error):
        return jsonify(error=error.description), error.code

    def body():
        data = request.get_json()
        if not isinstance(data, dict):
            raise ValueError('Ожидается JSON-объект')
        return data

    def user_id():
        value = request.args.get('user_id', '1')
        if not value.isdigit() or int(value) < 1:
            raise ValueError('Некорректный user_id')
        return int(value)

    def matrix_values(session, matrix):
        result = [[0.0] * matrix.columns for _ in range(matrix.rows)]
        for cell in session.scalars(select(Cell).where(Cell.matrix_id == matrix.id)):
            result[cell.row_no][cell.col_no] = cell.value
        return result

    @app.get('/')
    def index():
        return render_template('index.html')

    @app.get('/api/users')
    def users():
        with Session(engine) as session:
            return jsonify([{'id': u.id, 'name': u.name, 'sort_order': u.sort_order}
                            for u in session.scalars(select(User).order_by(User.id))])

    @app.put('/api/preferences')
    def preferences():
        order = body().get('sort_order')
        if order not in ('asc', 'desc'):
            raise ValueError('Допустимы asc и desc')
        with Session(engine) as session, session.begin():
            user = session.get(User, user_id())
            if user is None:
                return jsonify(error='Пользователь не найден'), 404
            user.sort_order = order
        return jsonify(sort_order=order)

    @app.post('/api/matrices')
    def create_matrix():
        data = body()
        values = _validated_copy(data.get('matrix'))
        if len(values) * len(values[0]) > 10000:
            raise ValueError('Максимум 10000 элементов')
        title = data.get('title', 'Матрица')
        if not isinstance(title, str) or not 1 <= len(title.strip()) <= 100:
            raise ValueError('Название: от 1 до 100 символов')
        with Session(engine) as session, session.begin():
            if session.get(User, user_id()) is None:
                return jsonify(error='Пользователь не найден'), 404
            matrix = Matrix(user_id=user_id(), title=title.strip(),
                            rows=len(values), columns=len(values[0]))
            session.add(matrix)
            session.flush()
            session.add_all([Cell(matrix_id=matrix.id, row_no=i, col_no=j, value=value)
                             for i, row in enumerate(values) for j, value in enumerate(row)])
            identifier = matrix.id
        return jsonify(id=identifier, matrix=values), 201

    @app.route('/api/matrices/<int:identifier>', methods=['GET', 'PUT', 'DELETE'])
    def matrix_item(identifier):
        with Session(engine) as session, session.begin():
            matrix = session.scalar(select(Matrix).where(
                Matrix.id == identifier, Matrix.user_id == user_id()).with_for_update())
            if matrix is None:
                return jsonify(error='Матрица не найдена'), 404
            if request.method == 'DELETE':
                session.delete(matrix)
                return '', 204
            if request.method == 'PUT':
                title = body().get('title')
                if not isinstance(title, str) or not 1 <= len(title.strip()) <= 100:
                    raise ValueError('Название: от 1 до 100 символов')
                matrix.title = title.strip()
            return jsonify(id=matrix.id, title=matrix.title,
                           matrix=matrix_values(session, matrix))

    @app.post('/api/matrices/<int:identifier>/operations')
    def run_operation(identifier):
        with Session(engine) as session, session.begin():
            matrix = session.scalar(select(Matrix).where(
                Matrix.id == identifier, Matrix.user_id == user_id()).with_for_update())
            if matrix is None:
                return jsonify(error='Матрица не найдена'), 404
            result, low, high = swap_extreme_rows(matrix_values(session, matrix))
            operation = Operation(matrix_id=identifier, min_row=low, max_row=high)
            session.add(operation)
            session.flush()
            return jsonify(id=operation.id, matrix=result, min_row=low, max_row=high), 201

    @app.get('/api/operations')
    def history():
        with Session(engine) as session:
            user = session.get(User, user_id())
            if user is None:
                return jsonify(error='Пользователь не найден'), 404
            query = select(Operation, Matrix).join(Matrix).where(Matrix.user_id == user.id)
            term = request.args.get('q', '').strip()
            if term:
                query = query.where(Matrix.title.icontains(term, autoescape=True))
            order = request.args.get('sort', user.sort_order)
            if order not in ('asc', 'desc'):
                raise ValueError('Допустимы asc и desc')
            query = query.order_by(Operation.id.asc() if order == 'asc' else Operation.id.desc())
            records = session.execute(query).all()
            return jsonify([
                {'id': op.id, 'matrix_id': m.id, 'title': m.title,
                 'shape': f'{m.rows} × {m.columns}', 'cells': m.rows * m.columns,
                 'min_row': op.min_row + 1, 'max_row': op.max_row + 1,
                 'created_at': op.created_at.isoformat()} for op, m in records])

    @app.get('/api/analytics')
    def statistics():
        with Session(engine) as session:
            records = session.execute(select(Matrix.rows, Matrix.columns).join(
                Operation, Operation.matrix_id == Matrix.id).where(Matrix.user_id == user_id()))
            return jsonify(analyze([rows * columns for rows, columns in records]))

    return app


if __name__ == '__main__':
    create_app().run(host='127.0.0.1', port=5055)
