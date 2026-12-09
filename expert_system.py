"""Console UI: python expert_system.py; JSON rules never execute Python code."""
import argparse
import json

from expert.engine import DEFAULT_RULES, ROOT, add_rule, evaluate, load_rules
from expert.sources import from_database, from_file


def show(record, rules):
    answer = evaluate(record['matrix'], rules)
    facts = answer['facts']
    print(f"\n{record['title']} | {facts['rows']} x {facts['columns']}")
    print('Решение:', 'ПЕРЕСТАВИТЬ СТРОКИ' if facts['action'] == 'swap'
          else 'ОСТАВИТЬ БЕЗ ИЗМЕНЕНИЙ')
    print(f"Строка минимума: {answer['min_row']}; максимума: {answer['max_row']}")
    print('Режим:', facts['mode'])
    for step in answer['trace']:
        observed = '; '.join(f"{c['fact']}={c['actual']} {c['op']} {c['value']}"
                             for c in step['conditions'])
        print(f"  {step['id']}: {observed} -> {step['explanation']}")
    for conflict in answer['conflicts']:
        print('Конфликт:', conflict['id'], conflict['reason'])
    return answer


def menu(rules_path, source):
    while True:
        print('\nЭС обработки матриц — Попова А. А., вариант 13, ЛР6')
        print('1. Ввести матрицу JSON\n2. Записи файла ЛР5\n3. Правила базы знаний')
        print('4. Добавить правило (JSON)\n5. Прочитать PostgreSQL ЛР5\n0. Выход')
        try:
            choice = input('Выбор: ').strip()
            if choice == '0':
                return
            if choice == '1':
                matrix = json.loads(input('Матрица, например [[1,2],[9,4]]: '))
                show({'title': 'Ручной ввод', 'matrix': matrix}, load_rules(rules_path))
            elif choice in ('2', '5'):
                records = from_file(source) if choice == '2' else from_database()
                if not records:
                    print('У выбранного профиля нет матриц.')
                for record in records:
                    show(record, load_rules(rules_path))
            elif choice == '3':
                for rule in load_rules(rules_path):
                    print(rule['id'], rule['priority'], rule['explanation'])
            elif choice == '4':
                rule = json.loads(input('Правило (id, priority, when, then, explanation): '))
                print('Правил сохранено:', add_rule(rules_path, rule))
            else:
                print('Выберите пункт 0–5.')
        except EOFError:
            return
        except (ValueError, OSError, KeyError) as error:
            print('Ошибка:', error)
        except Exception as error:
            # Database errors must not expose connection URLs or credentials.
            print('Ошибка подключения/чтения:', type(error).__name__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rules', default=str(DEFAULT_RULES))
    parser.add_argument('--file', default=str(ROOT / 'data' / 'lab5_matrices.json'))
    parser.add_argument('--demo', action='store_true')
    parser.add_argument('--database', action='store_true')
    parser.add_argument('--matrix', help='Матрица JSON для одного запуска')
    args = parser.parse_args()
    if args.demo or args.database or args.matrix:
        rules = load_rules(args.rules)
        if args.matrix:
            records = [{'title': 'Ручной ввод', 'matrix': json.loads(args.matrix)}]
        else:
            records = from_database() if args.database else from_file(args.file)
        for record in records:
            show(record, rules)
    else:
        menu(args.rules, args.file)


if __name__ == '__main__':
    main()
