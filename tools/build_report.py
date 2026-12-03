"""Build the report using the original DOCX title page and actual evidence."""
import json
import subprocess
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from PIL import Image, ImageDraw, ImageFont
from report_expansion import expand, STAGE_NOTES, STAGE_ACTIONS

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'artifacts'
OUT.mkdir(exist_ok=True)
source = Path(r'C:\Users\Алексей\Downloads\Лаб №2 ИСРПО Попова А.А. Т9-ИП-25-2 (4).docx')
d = Document(source)
body = d.element.body
for element in list(body)[14:]:
    if not element.tag.endswith('sectPr'):
        body.remove(element)
for p in d.paragraphs:
    if 'Лабораторная работа №2' in p.text:
        for r in p.runs:
            r.text = r.text.replace('№2', '№5')
    if p.text.startswith('На тему:'):
        p.text = 'На тему: «Хранилища данных и интеллектуальный интерфейс».'
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for r in p.runs:
            r.font.name = 'Times New Roman'
            r.font.size = Pt(14)
normal = d.styles['Normal']
normal.font.name = 'Times New Roman'
normal.font.size = Pt(12)
normal.paragraph_format.line_spacing = 1.15
normal.paragraph_format.space_after = Pt(6)
for name in ['Heading 1', 'Heading 2']:
    d.styles[name].font.name = 'Times New Roman'
    d.styles[name].font.size = Pt(14)


def p(text):
    return d.add_paragraph(text)


def h(text):
    d.add_heading(text, 1)


def table(headers, rows):
    t = d.add_table(rows=1, cols=len(headers))
    t.style = 'Table Grid'
    for cell, value in zip(t.rows[0].cells, headers):
        cell.text = value
    for row in rows:
        for cell, value in zip(t.add_row().cells, row):
            cell.text = str(value)
    for row in t.rows:
        for c in row.cells:
            for para in c.paragraphs:
                para.alignment = WD_ALIGN_PARAGRAPH.LEFT
                para.paragraph_format.first_line_indent = Pt(0)
                for r in para.runs:
                    r.font.size = Pt(10)


def code(text):
    para = p(text)
    para.alignment = WD_ALIGN_PARAGRAPH.LEFT
    para.paragraph_format.first_line_indent = Pt(0)
    para.paragraph_format.keep_together = True
    para.paragraph_format.line_spacing = 1
    for r in para.runs:
        r.font.name = 'Consolas'
        r.font.size = Pt(9)


STAGE_DETAILS = {}


def defer_expansion(section, targets):
    """Move detailed explanations next to the matching screenshots."""
    previous = set(d.element.body)
    expand(section, d, p, table, code, ROOT)
    added = [element for element in d.element.body if element not in previous]
    group = -1
    for element in added:
        styles = element.xpath('./w:pPr/w:pStyle/@w:val')
        if d.styles['Heading 2'].style_id in styles:
            group += 1
            # Subsections now belong to the illustrated workflow, not the introduction.
            for node in element.xpath('.//w:t'):
                node.text = node.text.split(' ', 1)[-1]
        d.element.body.remove(element)
        STAGE_DETAILS.setdefault(targets[max(group, 0)], []).append(element)


def shot(number, title, explanation):
    d.add_heading(f'Этап {number}. {title}', 2)
    p(explanation).paragraph_format.keep_with_next = True
    path = OUT / 'screenshots' / f'{number:02}.png'
    # Trim uniform border only; retain all terminal/browser content.
    image = Image.open(path).convert('RGB')
    if number not in (14, 15):
        import PIL.ImageChops
        bg = Image.new('RGB', image.size, (16, 32, 51))
        mask = PIL.ImageChops.difference(image, bg).convert('L').point(lambda x: 255 if x > 40 else 0)
        bbox = mask.getbbox()
        if bbox:
            x0, y0, x1, y1 = bbox
            image = image.crop((max(0, x0-8), max(0, y0-8), min(image.width, x1+8), min(image.height, y1+8)))
            image.save(path)
    d.add_picture(str(path), width=Cm(16.2))
    d.paragraphs[-1].paragraph_format.first_line_indent = Pt(0)
    d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    d.paragraphs[-1].paragraph_format.keep_with_next = True
    caption = p(f'Скриншот {number} — {title}')
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.first_line_indent = Pt(0)
    p(STAGE_NOTES[number])
    for text in STAGE_ACTIONS.get(number, []):
        p(text)
    for element in STAGE_DETAILS.get(number, []):
        d.element.body.insert(len(d.element.body) - 1, element)


h('1 Цель работы')
p('Получить практические навыки проектирования нормализованного хранилища данных, '
  'работы с PostgreSQL через SQLAlchemy, разработки REST API и интеллектуального '
  'веб-интерфейса, миграций и автоматизированной проверки качества.')
h('2 Задание и исходные данные')
p('Исполнитель: Попова Александра Александровна, группа Т9-ИП-25-2. Вариант 13. '
  'Выбран высокий уровень (93–100 баллов), включающий требования уровней 1–3. '
  'Применён способ 2 из методички: сохранена предметная область ЛР №1–4 — обработка '
  'вещественных матриц. Из варианта 13 взяты реляционное хранилище PostgreSQL, '
  'SQLAlchemy + Flask и веб-панель истории операций. Алгоритм переставляет строки '
  'с глобальными минимумом и максимумом; при совпадении строк матрица не меняется.')
table(['Средство', 'Применение'], [
    ['Windows / Python 3.10', 'Локальная разработка и тестирование'],
    ['PostgreSQL 17.7 / SQLAlchemy 2.0.58', 'Хранение и ORM'],
    ['Flask 3.1.3 / NumPy', 'API, веб-панель и статистика'],
    ['Alembic / pytest / flake8', 'Миграции и контроль качества'],
    ['GitHub Actions / Ubuntu / Python 3.12', 'Автоматические проверки PostgreSQL'],
    ['Репозиторий', 'https://github.com/letChar/Sasha'],
    ['Локальная копия', str(ROOT)],
])
defer_expansion('architecture', [1, 2])
h('3 Проектирование и ER-диаграмма')
p('Концептуальная модель включает профиль пользователя, матрицу, элемент матрицы '
  'и операцию обработки. Связи: пользователь 1:N матрицы; матрица 1:N элементы; '
  'матрица 1:N операции. Необязательные операции допускают матрицу без истории. '
  'Связи 1:1 и M:N здесь не требуются; их добавление без предметной необходимости '
  'усложнило бы модель.')
im = Image.new('RGB', (1400, 680), 'white')
draw = ImageDraw.Draw(im)
font = ImageFont.truetype('C:/Windows/Fonts/consola.ttf', 25)
bold = ImageFont.truetype('C:/Windows/Fonts/consolab.ttf', 28)
boxes = [(30, 180, 370, 430, 'USERS', ['PK id', 'UK name', 'sort_order']),
         (510, 160, 880, 450, 'MATRICES', ['PK id', 'FK user_id', 'title', 'rows, columns']),
         (1020, 30, 1380, 300, 'CELLS', ['PK/FK matrix_id', 'PK row_no', 'PK col_no', 'value']),
         (1020, 370, 1380, 650, 'OPERATIONS', ['PK id', 'FK matrix_id', 'min_row, max_row', 'created_at'])]
for x0,y0,x1,y1,title,lines in boxes:
    draw.rounded_rectangle((x0,y0,x1,y1), radius=12, fill='#eef5f8', outline='#20445b', width=3)
    draw.text((x0+15,y0+15),title,font=bold,fill='#124e61')
    for i,line in enumerate(lines):
        draw.text((x0+15,y0+65+i*38),line,font=font,fill='black')
draw.line((370,300,510,300),fill='#20445b',width=4)
draw.text((385,260),'1 : N',font=font,fill='black')
draw.line((880,250,950,250,950,170,1020,170),fill='#20445b',width=4)
draw.text((900,115),'1 : N',font=font,fill='black')
draw.line((880,370,950,370,950,500,1020,500),fill='#20445b',width=4)
draw.text((905,530),'1 : N',font=font,fill='black')
im.save(OUT/'er.png')
d.add_picture(str(OUT/'er.png'), width=Cm(16.2))
d.paragraphs[-1].paragraph_format.first_line_indent = Pt(0)
d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
p('Схема 1 — ER-модель. Схема является диаграммой, а не дополнительным скриншотом.')
h('4 Нормализация и структура базы данных')
p('1НФ: элементы не хранятся списком в одной ячейке БД; каждый элемент атомарен. '
  '2НФ: value зависит от всего составного ключа (matrix_id, row_no, col_no); '
  'остальные таблицы имеют простой ключ. 3НФ: имя и настройки пользователя '
  'не повторяются в матрицах; размер и название матрицы не повторяются в операциях. '
  'Транзитивные зависимости между неключевыми атрибутами устранены.')
table(['Таблица', 'Атрибуты и ограничения'], [
    ['users', 'id PK; name UNIQUE, NOT NULL; sort_order CHECK asc/desc'],
    ['matrices', 'id PK; user_id FK; title varchar(100); rows, columns > 0'],
    ['cells', 'Составной PK: matrix_id, row_no, col_no; value double precision; FK CASCADE'],
    ['operations', 'id PK; matrix_id FK CASCADE; min_row, max_row integer; created_at timestamptz'],
])
p('Физическая модель создана Alembic. Индексируются внешние ключи и время операций. '
  'Полнота координат и прямоугольность проверяются на уровне сервиса. '
  'Изменение названия не меняет элементы, поэтому результаты истории воспроизводимы. '
  'Удаление матрицы каскадно удаляет её элементы и операции.')
code((ROOT/'storage/models.py').read_text(encoding='utf-8'))
defer_expansion('schema', [3, 3, 4])
h('5 API и интеллектуальный интерфейс')
table(['Метод', 'Маршрут', 'Результат'], [
    ['GET', '/api/users', 'Профили'], ['POST', '/api/matrices', 'Создание, 201'],
    ['GET/PUT/DELETE', '/api/matrices/{id}', 'Чтение / название / удаление'],
    ['POST', '/api/matrices/{id}/operations', 'Обработка, 201'],
    ['GET', '/api/operations?q=...&sort=asc', 'Поиск и порядок истории'],
    ['PUT', '/api/preferences', 'Сохранение sort_order'],
    ['GET', '/api/analytics', 'Количество, среднее, отклонение, совет'],
])
p('Запросы содержат JSON; ошибки возвращают объект error и HTTP 400/404/415/413. '
  'Параметр user_id выбирает демонстрационный профиль. Приложение локальное, '
  'профили не заменяют аутентификацию. SQLAlchemy параметризует запросы, '
  'поиск экранирует специальные символы LIKE, изменения выполняются транзакционно. '
  'Проверяемая коллекция Postman находится в docs/matrix.postman_collection.json.')
code('POST /api/matrices\n{"title":"Пример","matrix":[[1,2],[9,4]]}\n'
     '201 {"id":1,"matrix":[[1.0,2.0],[9.0,4.0]]}\n'
     'POST /api/matrices/1/operations\n'
     '201 {"id":1,"matrix":[[9.0,4.0],[1.0,2.0]],"min_row":0,"max_row":1}')
p('Веб-панель включает форму, таблицу, поиск, сортировку и выбор профиля. '
  'Настройка порядка записана в PostgreSQL, выбранный профиль — в localStorage. '
  'Контекст пользователя ограничивает историю и аналитику; обратная связь '
  'показывает ошибку или результат. Названия выводятся через textContent.')
defer_expansion('api', [8, 7, 15])
h('6 Анализ данных и контрольный расчёт')
p('Модуль storage/analytics.py использует NumPy. Для каждого выполненного действия '
  'размер матрицы x = rows·columns входит в выборку. Вычисляются N, среднее '
  'μ = Σx/N и генеральное отклонение σ = √(Σ(x−μ)²/N). Для [4,4,3,12] '
  'получены N=4, μ=5,75, σ≈3,63. Пустая история возвращает null для среднего '
  'и отклонения. Среднее >100 вызывает рекомендацию пакетной обработки, иначе '
  'рекомендуется интерактивный режим. Это описательная статистика и прозрачное '
  'правило, а не прогноз или обученная нейросеть.')
defer_expansion('analytics', [9])
h('7 Миграции, тестирование и ревью')
p('Миграция 001 создаёт схему, 002 — индекс created_at. Выполнены upgrade head, '
  'downgrade 001, повторный upgrade head; четыре исходные операции сохранились. '
  'Файлы миграций фиксируют DDL независимо от будущих изменений ORM.')
code('alembic upgrade head\nalembic current\nalembic downgrade 001\nalembic upgrade head\n'
     'python -m pytest tests tests_database -q\nflake8 src tests storage tests_database')
p('Фактически пройден 81 тест: 66 тестов прежнего проекта и 15 проверок хранилища/API '
  'с параметризацией. Проверены CRUD, каскадное удаление, FK и откат, невалидные '
  'матрицы, профили, сортировка, экранирование поиска и статистика. База matrix_test '
  'изолирована от matrix_lab. В Chromium проверены форма, ошибка ввода и исправление, '
  'поиск, сортировка после перезагрузки и переключение профилей; JavaScript-ошибок нет.')
p('Первый GitHub CI (46955864152) выявил ModuleNotFoundError при сборе тестов на Linux. '
  'Исправлены команда запуска на python -m pytest и pythonpath = . в pytest.ini. '
  'Ошибка не скрыта: журнал и скриншот включены в отчёт, повторная проверка приведена ниже. '
  'Самостоятельное ревью дополнительно проверило транзакции, SELECT FOR UPDATE, '
  'параметризацию SQL, вывод HTML и документирование ограничений.')
code((ROOT/'.github/workflows/database.yml').read_text(encoding='utf-8'))
defer_expansion('quality', [11, 17, 10, 18])
h('8 Сравнительный анализ СУБД')
table(['Тип', 'Преимущества', 'Ограничения / применение'], [
    ['Реляционные — PostgreSQL', 'SQL, JOIN, FK, транзакции, 3НФ', 'Миграции и администрирование; учёт и история'],
    ['Документные — MongoDB', 'Гибкая схема и вложенные документы', 'Дублирование и связи в приложении; каталоги'],
    ['Ключ–значение — Redis', 'Быстрый доступ, TTL и счётчики', 'Ограниченные связи; кэш и сессии'],
])
p('PostgreSQL соответствует варианту и обеспечивает целостность связанных сущностей. '
  'SQLite проще для автономной программы, но не соответствует варианту 13. '
  'MongoDB удобна для вложенной матрицы, Redis — для кэша, однако основная '
  'история с отношениями и транзакциями лучше соответствует реляционной модели.')
expand('comparison', d, p, table, code, ROOT)
h('9 Фотоотчёт: 19 скриншотов')
p('Ниже приведено ровно 19 скриншотов. Терминальные иллюстрации — снимки окна '
  'с фактическим выводом исполненных команд; при повторном кадрировании открывались '
  'сохранённые журналы без изменения содержания. Веб-панель снята в Chromium. '
  'Внешний рабочий стол исключён, поля обрезаны по содержимому. '
  'ER-диаграмма отдельно обозначена как схема.')
p('При переработке отчёта заменены снимки сайта 14 и 15, добавлены подробные '
  'пояснения непосредственно к иллюстрируемым этапам. Короткие этапы размещены '
  'последовательно без обязательного перехода на новую страницу. Остальные снимки сохраняют исторические '
  'свидетельства первоначального выполнения и исправления CI. Для расширения '
  'текста использован предоставленный образец ЛР №5; сведения о реализации '
  'относятся к собственному проекту PostgreSQL, варианту 13.')
shots = [
('Исходная история репозитория','Клонирована Sasha; зафиксированы исходные коммиты ЛР №4.'),
('Схема PostgreSQL','Проверены версия PostgreSQL 17.7, ревизия 002 и реальные таблицы.'),
('Код основных ORM-сущностей','Показаны ключи, ограничения и атомарное хранение элементов.'),
('Заполнение тестовыми данными','Сохранены два профиля, четыре матрицы, 23 элемента и четыре операции.'),
('Первая инспекция стиля','flake8 для новых модулей завершился с кодом 0.'),
('Маршруты REST API','Выведены зарегистрированные методы GET, POST, PUT, DELETE.'),
('Ошибка пользовательского ввода','Рваная матрица отклонена с HTTP 400 без записи в БД.'),
('Исправление ввода и проверка CRUD','Исправленная матрица создана; выполнены обработка, чтение, переименование и удаление.'),
('Аналитика NumPy','Показан исходный модуль и статистика начальных четырёх операций.'),
('Откат и повторное применение миграции','Ревизия 002→001→002; четыре записи истории сохранены.'),
('Полный запуск тестов','81 тест прошёл на настоящем PostgreSQL и прежнем алгоритме.'),
('Повторная инспекция всего кода','flake8 проверяет исходный проект и новое хранилище, exit 0.'),
('Коммит хранилища и интерфейса','Схема, миграции, API, интерфейс и аналитика зафиксированы в Git.'),
('Веб-панель: обновлённое оформление','Новая сливово-фиолетовая палитра, начальные записи, профиль и статистика.'),
('Фильтр и настройки: новый дизайн','Крупный фрагмент журнала: поиск оставляет одну строку, порядок сохраняется для профиля.'),
('Отправка коммитов на GitHub','Подтверждена отправка основной ветки в letChar/Sasha.'),
('Реальная ошибка первого CI','Сохранён вывод GitHub: четыре ModuleNotFoundError; указано исправление.'),
('Повторная проверка GitHub Actions','Фактические статусы рабочих процессов после исправления импортов.'),
('История и тег v1.2.0','Аннотированный тег опубликован; показана итоговая история коммитов.'),
]
for i, (title, description) in enumerate(shots, 1):
    shot(i, title, description)
d.add_page_break()
h('10 Итоговая история Git и выполнение требований')
code(subprocess.check_output(['git','log','--oneline','--graph','-7'], cwd=ROOT).decode('utf-8'))
table(['Требование', 'Реализация'], [
    ['Уровень 1', '4 сущности; ER; 3НФ; PostgreSQL; ORM; тестовые данные; Git'],
    ['Уровень 2', 'CRUD API; Postman; веб-панель; профили; тесты; инспекция; документация'],
    ['Уровень 3', 'NumPy; CI PostgreSQL; Alembic; v1.2.0; сравнение СУБД; ревью'],
])
if (ROOT/'docs/evidence_ci.json').exists():
    for row in json.loads((ROOT/'docs/evidence_ci.json').read_text())[:4]:
        p(f"{row['name']}: {row['conclusion']}. {row['url']}")
h('11 Ответы на контрольные вопросы')
answers = [
('Что такое база данных и СУБД?', 'БД — организованные взаимосвязанные данные; СУБД — программная система хранения, запросов, изменения, обеспечения целостности и управления доступом.'),
('Какие типы СУБД существуют?', 'Реляционные хранят таблицы и связи; документные — документы; ключ–значение — пары ключей и значений; графовые — вершины и рёбра; колоночные оптимизированы для аналитического чтения столбцов.'),
('Что такое нормализация?', 'Устранение избыточности и аномалий: 1НФ — атомарность, 2НФ — отсутствие частичных зависимостей от составного ключа, 3НФ — отсутствие транзитивных зависимостей, НФБК — каждый детерминант является потенциальным ключом.'),
('Что такое ER-диаграмма?', 'Модель сущностей, атрибутов, ключей, отношений и их кардинальности. Помогает согласовать предметную область и структуру БД.'),
('Какие типы связей известны?', '1:1, 1:N и M:N. Последняя реализуется связующей таблицей; в данной модели все отношения 1:N.'),
('Что такое первичный и внешний ключ?', 'PK однозначно идентифицирует строку и не допускает NULL. FK ссылается на ключ другой или той же таблицы и обеспечивает ссылочную целостность.'),
('Какие группы команд SQL существуют?', 'DDL: CREATE, ALTER, DROP; DML: SELECT, INSERT, UPDATE, DELETE; DCL: GRANT, REVOKE; TCL: COMMIT, ROLLBACK.'),
('Что такое ORM?', 'Отображение объектов программы на таблицы. Упрощает CRUD, параметры запросов и транзакции. Не исключает необходимость понимать SQL и избегать небезопасного сырого SQL.'),
('Что такое API и какие виды бывают?', 'Контракт взаимодействия компонентов. Бывает библиотечным, системным и сетевым; сетевые варианты включают REST, RPC/gRPC, SOAP и GraphQL.'),
('Что такое REST API?', 'Ресурсный интерфейс с независимыми запросами. GET читает, POST создаёт или запускает действие, PUT заменяет/обновляет, PATCH частично изменяет, DELETE удаляет.'),
('Чем JSON отличается от XML?', 'JSON использует объекты, массивы и простые типы, обычно компактнее для веб-API. XML имеет теги, атрибуты, пространства имён и схемы; удобен для сложных документных форматов.'),
('Что такое интеллектуальный интерфейс?', 'Интерфейс, использующий данные и контекст для полезной обратной связи, персонализации и рекомендаций. В проекте это профиль, сохранённый порядок, статистика и рекомендация режима обработки.'),
('Каковы его принципы?', 'Адаптивность, контекстность, персонализация и интерактивность; рекомендации должны быть объяснимыми, а ошибки — понятными.'),
('Какие российские СУБД указаны в реестре?', 'В методичке перечислены Postgres Pro, Линтер Бастион, Ред База Данных и Tantor. Актуальную редакцию продукта и запись следует сверять с reestr.digital.gov.ru.'),
('Как CI/CD помогает тестировать хранилище?', 'Автоматически поднимает изолированную СУБД, применяет миграции и запускает тесты CRUD/API и качества после push. Статус проверок обнаруживает регрессии; CD доставляет проверенную версию.'),
]
for i,(question,answer) in enumerate(answers,1):
    para=p(f'{i}. {question}')
    para.runs[0].bold=True
    p(answer)
h('12 Вывод')
p('Разработано расширение сквозного проекта: нормализованное хранилище PostgreSQL, '
  'ORM SQLAlchemy, Flask API и персонализированная панель истории. NumPy даёт '
  'проверяемую статистику; Alembic обеспечивает версионирование схемы. '
  'Локально пройден 81 тест, интерфейс проверен в Chromium, устранена фактическая '
  'ошибка Linux CI. Изменения и тег v1.2.0 опубликованы в GitHub. '
  'Подготовлены требования высокого уровня и 19 подтверждающих скриншотов.')
p('Переработанная редакция дополняет описание архитектуры, нормализации, '
  'транзакций, тестовых сценариев и миграций. Обновлённый интерфейс использует '
  'единую сливово-фиолетовую палитру и более явные пояснения к показателям. '
  'Визуальные изменения проверены на настольном и узком экране Chromium; '
  'история и вычислительная логика сохраняют прежний контракт. Тег v1.2.0 '
  'остаётся исторической точкой первоначальной реализации; новая редакция '
  'оформления и отчёта публикуется как v1.2.1.')
h('13 Источники')
for text in ['Методические указания «Лабораторная работа №5». Предоставленный файл ЛР5.pdf.',
             'Образец оформления: Лаб №2 ИСРПО Попова А.А. Т9-ИП-25-2 (4).docx.',
             'Образец расширенного изложения: Лаб. 5 Ввр. 4 ИСПРО Боцман А.А. Т9-ИП-25-2.docx.',
             'https://www.postgresql.org/docs/ ; https://docs.sqlalchemy.org/',
             'https://flask.palletsprojects.com/ ; https://alembic.sqlalchemy.org/',
             'https://numpy.org/doc/ ; https://docs.github.com/actions']:
    p(text)
d.save(OUT/'№13(Высокий).docx')
print(OUT/'№13(Высокий).docx')
