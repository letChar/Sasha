"""Замер 100 первичных отправок на временной базе эмулятора."""
import logging
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from time import perf_counter

from sqlalchemy.orm import Session
from werkzeug.serving import make_server

from crm_client import invoice, sync, make_engine, URL, Operation
from crm_mock_server import app, connect


def main(folder):
    app.config['DB'] = str(Path(folder) / 'benchmark.db')
    logging.basicConfig(filename='artifacts/benchmark.log', level=logging.INFO,
                        format='%(asctime)s %(message)s')
    engine = make_engine(URL)
    with Session(engine) as db:
        assert db.get(Operation, 4), 'Run crm_demo.py first'
    with make_server('127.0.0.1', 0, app) as server:
        url = f'http://127.0.0.1:{server.server_port}/hs/matrix/v1/deals'
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            start = perf_counter()
            for n in range(100):
                item = invoice(n % 4 + 1, 'paid', engine)
                # Только в замере каждому повтору присвоен отдельный номер.
                item['order'] = 1001 + n
                status = sync(url, item)
                if status != 'created':
                    raise RuntimeError(status)
            elapsed = perf_counter() - start
            with closing(connect()) as db:
                count = db.execute("SELECT count(*) FROM deals WHERE payment='paid'").fetchone()[0]
            assert count == 100
            print(f'paid={count}  total={elapsed:.3f} s  mean={elapsed*10:.2f} ms')
        finally:
            server.shutdown()


if __name__ == '__main__':
    with TemporaryDirectory(dir='artifacts') as folder:
        main(folder)
