"""Run the workspace regression suites in separate processes, including browser checks."""
from pathlib import Path
import os
import subprocess
import sys


def main():
    ui = Path(__file__).resolve().parent
    failures = []
    tests = [(script, []) for script in sorted(ui.glob('check*.py'))]
    tests.append((ui/'check_segments.py', ['--browser']))
    env = dict(os.environ, COMFYUI_MODELS='off', HF_HUB_CACHE='off')
    for script, options in tests:
        name = ' '.join([script.name, *options])
        print(f'\n[{name}]', flush=True)
        args = [sys.executable, '-X', 'utf8', '-B', str(script), *options]
        if subprocess.run(args, cwd=ui.parent, env=env).returncode:
            failures.append(name)
    print(f'\n{len(tests)-len(failures)}/{len(tests)} suites passed', flush=True)
    if failures:
        sys.exit('Failed suites: ' + ', '.join(failures))


if __name__ == '__main__':
    main()
