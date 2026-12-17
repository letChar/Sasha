"""Изолированная копия схемы ЛР 5 для учебных заказов."""
import os
from pathlib import Path

from storage.database import make_engine
from storage.models import Base
from storage.seed import main

URL = 'sqlite:///artifacts/lab5.db'

if __name__ == '__main__':
    Path('artifacts').mkdir(exist_ok=True)
    os.environ['DATABASE_URL'] = URL
    Base.metadata.create_all(make_engine())
    main()
    print('Storage: SQLite / artifacts/lab5.db')
