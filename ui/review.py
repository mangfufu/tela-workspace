"""Run the workspace regression suites in separate processes, including browser checks."""
from pathlib import Path
import subprocess
import sys


def main():
    ui = Path(__file__).resolve().parent
    failures = []
    tests = sorted(ui.glob('check*.py'))
    for script in tests:
        print(f'\n[{script.name}]', flush=True)
        args = [sys.executable, '-X', 'utf8', '-B', str(script)]
        if script.name == 'check_segments.py':
            args.append('--browser')
        if subprocess.run(args, cwd=ui.parent).returncode:
            failures.append(script.name)
    print(f'\n{len(tests)-len(failures)}/{len(tests)} suites passed', flush=True)
    if failures:
        sys.exit('Failed suites: ' + ', '.join(failures))


if __name__ == '__main__':
    main()
