# Installs the glintmail command on Windows, without the app (in PowerShell):
#   irm https://erict16.github.io/glintmail/install.ps1 | iex
# It puts glintmail (from PyPI) in its own Python environment and adds it to your PATH.
# Run the same line again to update. To remove it: delete %LOCALAPPDATA%\Programs\glintmail-cli
$ErrorActionPreference = 'Stop'

$dir = if ($env:GLINTMAIL_CLI_DIR) { $env:GLINTMAIL_CLI_DIR } else { Join-Path $env:LOCALAPPDATA 'Programs\glintmail-cli' }

$py = $null
foreach ($c in @(@('py', '-3'), @('python'), @('python3'))) {
    $exe = Get-Command $c[0] -ErrorAction SilentlyContinue
    if (-not $exe -or $exe.Source -like '*\WindowsApps\*') { continue }    # the Store's placeholder, not Python
    $args0 = @($c | Select-Object -Skip 1)
    & $exe.Source @args0 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>$null
    if ($LASTEXITCODE -eq 0) { $py = @($exe.Source) + $args0; break }
}
if (-not $py) {
    Write-Host 'glintmail needs Python 3.10 or newer. Get it from https://www.python.org/downloads/ , then run this line again.' -ForegroundColor Red
    return
}

$pyExe = $py[0]; $pyArgs = @($py | Select-Object -Skip 1)
Write-Host "Installing glintmail with $(& $pyExe @pyArgs --version)..."
& $pyExe @pyArgs -m venv $dir
if ($LASTEXITCODE -ne 0) { Write-Host 'Python could not make its own environment.' -ForegroundColor Red; return }
& (Join-Path $dir 'Scripts\python.exe') -m pip install --quiet --disable-pip-version-check --upgrade $(if ($env:GLINTMAIL_PIP_SPEC) { $env:GLINTMAIL_PIP_SPEC } else { 'glintmail' })
if ($LASTEXITCODE -ne 0) { Write-Host 'Could not download glintmail from PyPI.' -ForegroundColor Red; return }
Set-Content -Path (Join-Path $dir 'glintmail-install') -Value 'irm https://erict16.github.io/glintmail/install.ps1 | iex' -Encoding utf8

$scripts = Join-Path $dir 'Scripts'
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (-not $env:GLINTMAIL_NO_PATH -and -not (($userPath -split ';') -contains $scripts)) {
    [Environment]::SetEnvironmentVariable('Path', ((@($userPath, $scripts) | Where-Object { $_ }) -join ';'), 'User')
    Write-Host "Added $scripts to your PATH. Open a new terminal to use it."
}
$env:Path = "$scripts;$env:Path"
& (Join-Path $scripts 'glintmail.exe') --version
Write-Host ''
Write-Host 'Next: glintmail setup   (sign in to your mailbox)'
