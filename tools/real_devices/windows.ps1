# SPDX-License-Identifier: LicenseRef-RRSAL-1.0
# Run in an ordinary PowerShell terminal. No policy bypass or administrator rights.
$ErrorActionPreference = 'Stop'
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 "$PSScriptRoot\acceptance.py" @args
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    & python "$PSScriptRoot\acceptance.py" @args
} else {
    Write-Error 'Python 3.10+ is required. Alternatively use player-form.html.'
    exit 2
}
exit $LASTEXITCODE
