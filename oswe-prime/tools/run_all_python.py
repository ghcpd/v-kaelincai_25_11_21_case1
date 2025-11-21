import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(__file__))

projects = [
    ('Project_A_BaselineReportService', 'run_tests.sh'),
    ('Project_B_EnhancedReportService', 'run_tests.sh')
]

for proj, _script in projects:
    pdir = os.path.join(ROOT, proj)
    print('\nRunning setup and tests for', proj)
    # Setup venv and install requirements using platform-agnostic commands
    python_exe = sys.executable
    venv_cmd = [python_exe, '-m', 'venv', '.venv']
    print('Creating venv with', ' '.join(venv_cmd))
    subprocess.check_call(venv_cmd, cwd=pdir)
    # determine pip path
    if os.name == 'nt':
        pip = os.path.join(pdir, '.venv', 'Scripts', 'pip')
        python_in_venv = os.path.join(pdir, '.venv', 'Scripts', 'python')
    else:
        pip = os.path.join(pdir, '.venv', 'bin', 'pip')
        python_in_venv = os.path.join(pdir, '.venv', 'bin', 'python')
    req_path = os.path.join(pdir, 'requirements.txt')
    if os.path.exists(req_path):
        subprocess.check_call([pip, 'install', '-r', req_path], cwd=pdir)
    # run tests directly using the venv python
    print('Running tests...')
    if proj == 'Project_A_BaselineReportService':
        subprocess.check_call([python_in_venv, 'tests/test_baseline.py'], cwd=pdir)
    else:
        subprocess.check_call([python_in_venv, 'tests/test_enhanced.py'], cwd=pdir)

# Aggregate results
print('Aggregating results')
subprocess.check_call([sys.executable, os.path.join(ROOT, 'tools', 'aggregate_results.py')], cwd=ROOT)
print('All done. Results in results/')
