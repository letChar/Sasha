"""Validated JSON productions and deterministic, monotonic forward chaining."""
import json
import operator
import re
from pathlib import Path

from src.matrix_processor import _validated_copy, swap_extreme_rows


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RULES = ROOT / 'rules.json'
OPS = {'eq': operator.eq, 'ne': operator.ne, 'gt': operator.gt,
       'ge': operator.ge, 'lt': operator.lt, 'le': operator.le}
INPUTS = {'rows': int, 'columns': int, 'size': int, 'same_row': bool,
          'constant': bool, 'has_negative': bool, 'has_fraction': bool,
          'repeated_extreme': bool}
OUTPUTS = {'action': {'swap', 'keep'}, 'mode': {'interactive', 'batch'},
           'large': {True}, 'negative_note': {True}, 'fraction_note': {True},
           'tie_note': {True}, 'constant_note': {True}, 'single_note': {True}}


def matrix_facts(matrix):
    """Derive facts using the algorithm and first-extremum convention of LR5."""
    try:
        values = _validated_copy(matrix)
    except OverflowError as error:
        raise ValueError('Число выходит за пределы float.') from error
    if len(values) * len(values[0]) > 10000:
        raise ValueError('Допускается не более 10000 элементов, как в ЛР5.')
    result, low, high = swap_extreme_rows(values)
    flat = [value for row in values for value in row]
    facts = {'rows': len(values), 'columns': len(values[0]), 'size': len(flat),
             'same_row': low == high, 'constant': min(flat) == max(flat),
             'has_negative': any(v < 0 for v in flat),
             'has_fraction': any(not v.is_integer() for v in flat),
             'repeated_extreme': flat.count(min(flat)) > 1 or flat.count(max(flat)) > 1}
    return facts, result, low + 1, high + 1


def validate_rules(rules):
    """Reject unknown fields/operators, duplicate IDs, invalid types and code."""
    if not isinstance(rules, list) or not 1 <= len(rules) <= 100:
        raise ValueError('База должна содержать от 1 до 100 правил.')
    ids = set()
    for rule in rules:
        if not isinstance(rule, dict) or set(rule) != {
                'id', 'priority', 'when', 'then', 'explanation'}:
            raise ValueError('Неверная структура правила.')
        rid = rule['id']
        if not isinstance(rid, str) or not re.fullmatch(r'R[0-9]{2,3}', rid) or rid in ids:
            raise ValueError('ID должен быть уникальным: R01…R999.')
        ids.add(rid)
        if type(rule['priority']) is not int or not 0 <= rule['priority'] <= 1000:
            raise ValueError('Приоритет: целое число 0…1000.')
        if not isinstance(rule['explanation'], str) or not rule['explanation'].strip():
            raise ValueError('Требуется текст объяснения.')
        conditions, conclusions = rule['when'], rule['then']
        if not isinstance(conditions, list) or not 1 <= len(conditions) <= 10:
            raise ValueError('Требуется от 1 до 10 условий (И).')
        for cond in conditions:
            if not isinstance(cond, dict) or set(cond) != {'fact', 'op', 'value'}:
                raise ValueError('Условие: fact, op, value.')
            field, op, value = cond['fact'], cond['op'], cond['value']
            if not isinstance(field, str) or field not in INPUTS.keys() | OUTPUTS.keys():
                raise ValueError('Неизвестный факт.')
            if not isinstance(op, str) or op not in OPS:
                raise ValueError('Неизвестный оператор.')
            expected = INPUTS.get(field, str if field in ('action', 'mode') else bool)
            if type(value) is not expected:
                raise ValueError('Неверный тип значения условия.')
            if expected is not int and op not in ('eq', 'ne'):
                raise ValueError('Для строк и bool допустимы eq/ne.')
            if expected is int and not 0 <= value <= 10000:
                raise ValueError('Числовой порог: 0…10000.')
            if expected is str and value not in OUTPUTS[field]:
                raise ValueError('Недопустимое значение факта.')
        if not isinstance(conclusions, dict) or not conclusions:
            raise ValueError('Требуется непустое заключение then.')
        for field, value in conclusions.items():
            if field not in OUTPUTS or type(value) not in (str, bool):
                raise ValueError('Неизвестное заключение.')
            bad_type = field not in ('action', 'mode') and type(value) is not bool
            if value not in OUTPUTS[field] or bad_type:
                raise ValueError('Недопустимое значение заключения.')
    return rules


def load_rules(path=DEFAULT_RULES):
    return validate_rules(json.loads(Path(path).read_text(encoding='utf-8-sig')))


def add_rule(path, rule):
    """Validate the whole candidate base before atomic replacement (single writer)."""
    path = Path(path)
    rules = load_rules(path) + [rule]
    validate_rules(rules)
    temporary = path.with_suffix(path.suffix + '.tmp')
    try:
        temporary.write_text(json.dumps(rules, ensure_ascii=False, indent=2) + '\n',
                             encoding='utf-8')
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return len(rules)


def infer(facts, rules):
    """Each production fires once; existing facts never change; priority wins."""
    validate_rules(rules)
    if set(facts) != set(INPUTS) or any(type(facts[k]) is not t for k, t in INPUTS.items()):
        raise ValueError('Неверная рабочая память.')
    memory, fired, trace, conflicts = dict(facts), set(), [], []
    ordered = sorted(rules, key=lambda rule: (-rule['priority'], rule['id']))
    while True:
        candidates = [r for r in ordered if r['id'] not in fired and all(
            c['fact'] in memory and OPS[c['op']](memory[c['fact']], c['value'])
            for c in r['when'])]
        if not candidates:
            break
        rule = candidates[0]
        fired.add(rule['id'])
        clashes = [k for k, v in rule['then'].items() if k in memory and memory[k] != v]
        if clashes:
            conflicts.append({'id': rule['id'], 'fields': clashes,
                              'reason': 'Сохраняется ранее выведенный факт.'})
            continue
        observed = [{**c, 'actual': memory[c['fact']]} for c in rule['when']]
        memory.update(rule['then'])
        trace.append({'id': rule['id'], 'conditions': observed, 'then': rule['then'],
                      'explanation': rule['explanation']})
    return {'facts': memory, 'trace': trace, 'conflicts': conflicts}


def evaluate(matrix, rules=None):
    facts, result, low, high = matrix_facts(matrix)
    answer = infer(facts, load_rules() if rules is None else rules)
    if answer['facts'].get('action') not in ('swap', 'keep') or 'mode' not in answer['facts']:
        raise ValueError('База правил не дала полного решения: нужны action и mode.')
    answer.update(min_row=low, max_row=high, algorithm_result=result)
    return answer
