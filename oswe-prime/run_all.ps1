# PowerShell runner - runs the Python-based orchestrator
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
python "$root\tools\run_all_python.py"
