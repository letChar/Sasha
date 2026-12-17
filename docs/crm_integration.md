# ЛР 7 · Вариант 13 · 1С:CRM · v1.4.0

Учебный контракт HTTP-сервиса 1С реализован локальным эмулятором. Для подключения базы 1С потребуется публикация обработчиков GET и PUT, сопоставление реквизитов с полями сделки, HTTPS и авторизация. Эмулятор предназначен только для loopback.

## Первый запуск в PowerShell из корня проекта

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-crm.txt
Copy-Item config.example.json config.json
.\.venv\Scripts\python.exe crm_demo.py
.\.venv\Scripts\python.exe crm_mock_server.py
```

В конфигурации `crm_url` задаёт адрес коллекции без завершающего слеша. `config.json`, `*.log` и `artifacts/` исключены из Git. Для демонстрации `storage.seed` заполняет таблицы ЛР 5 через исходное Flask API. Встроенная надпись PostgreSQL в seed фиксирована. Фактическая СУБД демонстрации — SQLite, файл `artifacts/lab5.db`. Для чтения существующей схемы ЛР 5 задаётся `CRM_STORAGE_URL` в окружении (формат SQLAlchemy). Номера операций должны относиться к одной базе для каждой коллекции сделок.

Во втором окне при пустой `artifacts/deals.db` выполняется серия команд.

```powershell
.\.venv\Scripts\python.exe crm_client.py 1 pending
.\.venv\Scripts\python.exe crm_client.py 1 paid
.\.venv\Scripts\python.exe crm_client.py 1 paid
.\.venv\Scripts\python.exe crm_client.py 2 pending
.\.venv\Scripts\python.exe crm_client.py 1 pending
Get-Content crm_sync.log
```

Ожидаются created, updated, unchanged, created и отказ HTTP 409 с ненулевым кодом выхода. На http://127.0.0.1:8080/ после обновления страницы видны два счёта. Повтор серии с сохранённой базой начнётся с конфликта для уже оплаченного счёта.

## Ресурс `/hs/matrix/v1/deals/{order}`

GET возвращает карточку (200) или `{"error":"missing"}` (404). Только такой 404 разрешает создание. При точном совпадении объекта PUT пропускается. PUT принимает и возвращает полный объект `application/json`.

```json
{"order":1,"customer":1,"matrix":1,"calculation":"done","payment":"paid"}
```

Положительные целые `order`, `customer`, `matrix` получены из `Operation.id`, `Matrix.user_id`, `Operation.matrix_id`. Запись Operation создаётся после расчёта, поэтому `calculation` равен `done`. Состояние `payment` передаётся из учебного события командной строки (`pending` или `paid`). Реальные платежи не проводятся.

|Код|Смысл и реакция|
|---|---|
|201 / 200 PUT|Создание / сохранение существующей сделки. Ответ сверяется с отправленным объектом.|
|409 conflict|Меняется привязка либо оплаченный счёт возвращается в ожидание. Проверить источник.|
|422 invalid|Некорректный JSON, типы, поля либо несовпадение номера с URL. Исправить запрос.|
|5xx, сбой связи|Проверить доступность сервиса и повторить с GET. Тайм-аут подключения и чтения 5 с.|

Транзакция `BEGIN IMMEDIATE` защищает чтение перед записью. Уникальность `order` обеспечена первичным ключом. Локальный журнал `crm_sync.log` содержит время, метод, номер, HTTP-код либо класс ошибки. Тело запроса и URL не записываются.

## Воспроизведение проверки

```powershell
.\.venv\Scripts\pytest.exe -q tests_crm
.\.venv\Scripts\python.exe crm_benchmark.py
```

Пять mock-тестов выполняются без сети. Для замера после crm_demo.py запущен отдельный сервер на свободном порту. Для 100 заявок использованы операции 1–4 по кругу и номера 1001–1100. Время включает чтение ORM, GET, PUT и логирование. Временная база удаляется, журнал сохраняется в `artifacts/benchmark.log`. При замере получено 1,840 с. При расчётных 45 с ручного ввода экономия составляет 4498,16 с на 100 заявок. Время получения подтверждения банка в сравнение не входит.
