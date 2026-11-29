# Runs every check that could not be run while preparing this ZIP and saves
# the real output to docs\member3\evidence\ so it can be used as evidence.
#
# Use a DEVELOPMENT PostgreSQL database (never production data).
# Run from the project folder, with the virtual environment activated:
#     .\tools\verify_member3.ps1

$ErrorActionPreference = 'Continue'
$out = Join-Path $PSScriptRoot '..\docs\member3\evidence'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$stamp = Get-Date -Format 'yyyy-MM-dd_HH-mm'
$log = Join-Path $out "verification_$stamp.txt"

function Step($title, [scriptblock]$command) {
    "`n===== $title =====" | Tee-Object -FilePath $log -Append
    & $command 2>&1 | Tee-Object -FilePath $log -Append
    "exit code: $LASTEXITCODE" | Tee-Object -FilePath $log -Append
}

"Verification run on $(Get-Date) by $env:USERNAME" | Tee-Object -FilePath $log
Step 'Python version'          { python --version }
Step 'Installed packages'      { pip freeze }
Step 'Django system check'     { python manage.py check }
Step 'Migration files match models' { python manage.py makemigrations --check --dry-run }
Step 'Apply migrations'        { python manage.py migrate --noinput }
Step 'Migration list'          { python manage.py showmigrations repairs }
Step 'Full test suite'         { python -m pytest -q -rA }
Step 'Alert command (dry run)' { python manage.py send_alerts --dry-run }

"`nSaved to $log" | Tee-Object -FilePath $log -Append
