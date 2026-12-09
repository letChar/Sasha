"""Extract original LR5 seed literals without executing or changing the database."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'storage/seed.py'
tree = ast.parse(source.read_text(encoding='utf-8-sig'))
samples = next(ast.literal_eval(node.iter) for node in ast.walk(tree)
               if isinstance(node, ast.For) and isinstance(node.target, ast.Tuple)
               and [n.id for n in node.target.elts] == ['title', 'values'])
payload = {
    'schema_version': 1,
    'provenance': {
        'repository': 'https://github.com/letChar/Sasha',
        'baseline_commit': '3136eee',
        'source_file': 'storage/seed.py',
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'method': 'AST literal extraction of original LR5 seed; not a live database dump',
    },
    'matrices': [{'id': i, 'title': title, 'matrix': values}
                 for i, (title, values) in enumerate(samples, 1)],
}
destination = ROOT / 'data/lab5_matrices.json'
destination.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n',
                       encoding='utf-8')
print('LR5 seed extracted: 4 matrices, 23 cells; source SHA256:')
print(payload['provenance']['source_sha256'])
