"""Read LR5 matrix records from a portable file or its PostgreSQL schema."""
import json
from pathlib import Path

from .engine import matrix_facts


def from_file(path):
    payload = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(payload, dict) or payload.get('schema_version') != 1:
        raise ValueError('Ожидается формат набора ЛР5, schema_version=1.')
    records = payload.get('matrices')
    if not isinstance(records, list) or not records:
        raise ValueError('Нет записей matrices.')
    seen = set()
    for record in records:
        if not isinstance(record, dict) or not {'id', 'title', 'matrix'} <= record.keys():
            raise ValueError('Неверная запись матрицы.')
        if type(record['id']) is not int or record['id'] <= 0 or record['id'] in seen:
            raise ValueError('Неверный или повторный ID.')
        seen.add(record['id'])
        if not isinstance(record['title'], str) or not record['title'].strip():
            raise ValueError('Требуется название записи.')
        matrix_facts(record['matrix'])
    return records


def from_database(url=None, user_id=1):
    """Read matrices + cells in one repeatable-read transaction; never seed/delete."""
    from sqlalchemy import select
    from sqlalchemy.orm import Session
    from storage.database import make_engine
    from storage.models import Cell, Matrix
    engine = make_engine(url)
    try:
        with engine.connect().execution_options(isolation_level='REPEATABLE READ') as conn:
            with Session(conn) as session, session.begin():
                result = []
                matrices = session.scalars(select(Matrix).where(
                    Matrix.user_id == user_id).order_by(Matrix.id)).all()
                for matrix in matrices:
                    cells = session.scalars(select(Cell).where(
                        Cell.matrix_id == matrix.id).order_by(Cell.row_no, Cell.col_no)).all()
                    positions = {(c.row_no, c.col_no) for c in cells}
                    expected = {(i, j) for i in range(matrix.rows)
                                for j in range(matrix.columns)}
                    if positions != expected:
                        raise ValueError(f'Неполная матрица {matrix.id}.')
                    values = [[0.0] * matrix.columns for _ in range(matrix.rows)]
                    for cell in cells:
                        values[cell.row_no][cell.col_no] = cell.value
                    matrix_facts(values)
                    result.append({'id': matrix.id, 'title': matrix.title, 'matrix': values})
                return result
    finally:
        engine.dispose()
