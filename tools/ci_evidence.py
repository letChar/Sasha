"""Read real GitHub Actions evidence using the authenticated GitHub CLI."""
import json
import subprocess
import sys
from pathlib import Path

if len(sys.argv) > 1 and sys.argv[1] == 'failed':
    raw = subprocess.check_output(['gh', 'run', 'view', '46955864152', '--repo',
                                   'letChar/Sasha', '--log-failed']).decode('utf-8-sig')
    Path('artifacts/ci_failure.log').write_text(raw, encoding='utf-8')
    print('GitHub Actions: https://github.com/letChar/Sasha/actions/runs/46955864152')
    print('Database and API | Ubuntu / Python 3.12 | FAILURE')
    for line in raw.splitlines():
        if 'E   ModuleNotFoundError' in line or '4 errors in' in line:
            print(line.split('Z ', 1)[-1])
    print('Fix: python -m pytest; pytest.ini: pythonpath = .')
else:
    raw = subprocess.check_output(['gh', 'run', 'list', '--repo', 'letChar/Sasha',
        '--limit', '8', '--json', 'databaseId,name,status,conclusion,url,headSha']).decode('utf-8')
    data = json.loads(raw)
    Path('docs/evidence_ci.json').write_text(json.dumps(data, indent=2), encoding='utf-8')
    for row in data[:4]:
        print(row['name'], '|', row['status'], '|', row['conclusion'])
        print(row['url'])
