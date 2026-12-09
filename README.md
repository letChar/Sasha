# Программа обработки вещественных матриц
Статус проекта: версия 1.2.1 — обновлённый дизайн и расширенный отчёт ЛР №5.

Консольное приложение на Python меняет местами строки, содержащие глобальный
минимальный и глобальный максимальный элементы вещественной матрицы.

## Возможности

- ввод прямоугольной матрицы произвольного размера;
- проверка количества строк и длины каждой строки;
- поиск глобальных минимума и максимума;
- перестановка соответствующих строк;
- сохранение матрицы без изменений, если оба экстремума находятся в одной строке.

## Требования

- Python 3.11 или новее;
- Git для работы с репозиторием;
- `pytest`, `flake8` и `coverage` для проверки качества.

## Запуск

```bash
python -m src.main
```

Программа запрашивает количество строк, затем принимает элементы каждой строки,
разделённые пробелами.

## Проверка

```bash
python -m pytest -q
coverage run --branch --source=src -m pytest
coverage report --show-missing --fail-under=75
flake8 src tests
```

## Структура репозитория

- `src/` — исходный код;
- `tests/` — модульные и интеграционные тесты;
- `docs/` — техническое задание и проектная документация;
- `.github/workflows/` — конфигурация непрерывной интеграции;
- `.github/ISSUE_TEMPLATE/` — шаблон сообщения об ошибке.

## Стратегия ветвления

Используется упрощённый Git Flow. Ветка `main` содержит проверенное состояние
проекта, а `develop` служит для объединения разрабатываемых изменений. Новые
функции можно создавать в короткоживущих ветках от `develop`. После успешных
тестов изменения сливаются в `main`, а готовая версия отмечается тегом.

## Удалённый репозиторий

Проект размещён на GitHub: <https://github.com/letChar/Sasha>.

GitHub выбран из-за знакомого интерфейса, поддержки Pull Request, GitHub Actions,
шаблонов Issue и развитых средств совместной работы. Сравнение с GitFlic приведено
в `docs/platform_comparison.md`.

## Документация интеграции

- `docs/integration.md` — схема модулей, протокол JSON и порядок интеграции;
- `docs/integration_test.md` — сценарии и результаты интеграционных тестов;
- `docs/code_review.md` — замечания ревью и выполненные исправления;
- `docs/integration_strategies.md` — сравнение стратегий интеграции.
- `docs/testing.md` — причинно-следственный анализ и план тестирования;
- `docs/testing_metrics.md` — итоговые метрики качества;
- `docs/testing_methods.md` — сравнение методов тестирования.

## Автор

## Лабораторная работа №5

Вариант 13, высокий уровень, способ 2: сохранён сквозной проект обработки матриц.
PostgreSQL + SQLAlchemy + Flask; история, фильтры, профили, аналитика NumPy,
миграции Alembic и автоматические проверки PostgreSQL/API в GitHub Actions.

- [Схема, запуск, API и миграции](docs/database.md)
- [Тестирование](docs/database_test.md)
- [Сравнение СУБД](docs/database_comparison.md)
- [Ревью](docs/database_review.md)
- Postman: `docs/matrix.postman_collection.json`

```bash
pip install -r requirements.txt -r requirements-dev.txt
# Задайте DATABASE_URL для PostgreSQL (см. docs/database.md)
alembic upgrade head
python -m storage.seed
python -m storage.app
```

Открыть http://127.0.0.1:5055. Для интеграционных тестов создать отдельную БД,
применить миграции и задать TEST_DATABASE_URL; выполнить `pytest tests tests_database -v`.

## Автор проекта

Попова А. А., группа Т9-ИП-25-2.
# Лабораторная работа №6 — экспертная система

Попова А. А., Т9-ИП-25-2; вариант 13; высокий уровень; способ 2 (матрицы).

```powershell
python expert_system.py
python expert_system.py --demo
```

Автономный запуск — Python 3.10+, без установки дополнительных пакетов.
Документация: [docs/expert_system.md](docs/expert_system.md).
Правила: [rules.json](rules.json). Обзор: [docs/expert_comparison.md](docs/expert_comparison.md).
Тесты: `python -m pytest tests_expert -v`. Версия ЛР6: `v1.3.0`.
