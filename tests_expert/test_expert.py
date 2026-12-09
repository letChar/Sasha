"""Five test functions cover inference, malformed input, persistence and integration."""
import copy
import json

import pytest

from expert.engine import ROOT, add_rule, evaluate, load_rules
from expert.sources import from_file
from expert_system import menu


@pytest.mark.parametrize('matrix,action,mode,required', [
    ([[1, 2], [9, 4]], 'swap', 'interactive', {'R04', 'R07'}),
    ([[-9, 3], [7, -2]], 'swap', 'interactive', {'R04', 'R08'}),
    ([[1, 8, 3]], 'keep', 'interactive', {'R02', 'R03'}),
    ([[7, 7], [7, 7]], 'keep', 'interactive', {'R01', 'R03', 'R10'}),
    ([[1.5, 2], [9, 4]], 'swap', 'interactive', {'R04', 'R09'}),
    ([[1, 9], [3, 4]], 'keep', 'interactive', {'R03'}),
    ([list(range(50)), list(range(50, 100))], 'swap', 'interactive', {'R07'}),
    ([list(range(51)), list(range(51, 102))], 'swap', 'batch', {'R05', 'R06'}),
    ([[1, 9], [1, 9]], 'keep', 'interactive', {'R03', 'R10'}),
])
def test_decisions_and_explanations(matrix, action, mode, required):
    before = copy.deepcopy(matrix)
    answer = evaluate(matrix)
    assert answer['facts']['action'] == action
    assert answer['facts']['mode'] == mode
    ids = [step['id'] for step in answer['trace']]
    assert required <= set(ids)
    assert len(ids) == len(set(ids))
    assert matrix == before
    assert all('actual' in c for step in answer['trace'] for c in step['conditions'])
    if mode == 'batch':
        assert ids.index('R05') < ids.index('R06')


@pytest.mark.parametrize('matrix', [[], [[1], [2, 3]], [[True]], [['1']],
                                    [[float('nan')]], [[float('inf')]], [[10 ** 400]],
                                    [[0] * 10001]])
def test_invalid_matrix(matrix):
    with pytest.raises(ValueError):
        evaluate(matrix)


def test_rule_persistence_validation_and_conflict(tmp_path):
    path = tmp_path / 'rules.json'
    path.write_text(json.dumps(load_rules()), encoding='utf-8')
    rule = {'id': 'R11', 'priority': 1,
            'when': [{'fact': 'rows', 'op': 'ge', 'value': 1}],
            'then': {'action': 'keep'}, 'explanation': 'Низкоприоритетное решение'}
    assert add_rule(path, rule) == 11
    answer = evaluate([[1], [9]], load_rules(path))
    assert answer['facts']['action'] == 'swap'
    assert answer['conflicts'][0]['id'] == 'R11'
    stable = path.read_bytes()
    for mutation in [{'id': 'R01'}, {'when': [{'fact': 'size', 'op': 'eval', 'value': 1}]},
                     {'then': {'size': 0}}, {'priority': True}]:
        invalid = {**rule, 'id': 'R12', **mutation}
        with pytest.raises(ValueError):
            add_rule(path, invalid)
        assert path.read_bytes() == stable


def test_lab5_records_and_file_validation(tmp_path):
    records = from_file(ROOT / 'data/lab5_matrices.json')
    assert len(records) == 4
    assert sum(len(r['matrix']) * len(r['matrix'][0]) for r in records) == 23
    assert [evaluate(r['matrix'])['facts']['action'] for r in records] == [
        'swap', 'swap', 'keep', 'swap']
    path = tmp_path / 'bad.json'
    path.write_text(json.dumps({'schema_version': 1, 'matrices': records + records}),
                    encoding='utf-8')
    with pytest.raises(ValueError):
        from_file(path)


def test_menu_add_rule_and_reuse(tmp_path, monkeypatch, capsys):
    path = tmp_path / 'rules.json'
    path.write_text(json.dumps(load_rules()), encoding='utf-8')
    rule = {'id': 'R11', 'priority': 20,
            'when': [{'fact': 'rows', 'op': 'eq', 'value': 1}],
            'then': {'single_note': True}, 'explanation': 'Добавлено через меню'}
    answers = iter(['4', json.dumps(rule), '1', '[[2,5]]', '0'])
    monkeypatch.setattr('builtins.input', lambda _: next(answers))
    menu(path, ROOT / 'data/lab5_matrices.json')
    output = capsys.readouterr().out
    assert 'Правил сохранено: 11' in output
    assert 'R11:' in output
    assert len(load_rules(path)) == 11
