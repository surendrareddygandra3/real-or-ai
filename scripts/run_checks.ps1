# Runs every check on the code, one after another, and shows what is happening.
# Run from the project folder:
#   powershell -ExecutionPolicy Bypass -File scripts\run_checks.ps1

Set-Location (Split-Path $PSScriptRoot -Parent)
$python = '.venv\Scripts\python.exe'

$checks = @(
    @{ Name = 'Code style (ruff check)';   Args = @('-m', 'ruff', 'check', '.') },
    @{ Name = 'Formatting (ruff format)';  Args = @('-m', 'ruff', 'format', '--check', '.') },
    @{ Name = 'Automatic tests (pytest)';  Args = @('-m', 'pytest', '-v') },
    @{ Name = 'Setup check';               Args = @('-m', 'scripts.check_setup') }
)

$failed = @()
$number = 0
foreach ($check in $checks) {
    $number++
    Write-Host "`n[$number of $($checks.Count)] $($check.Name)" -ForegroundColor Cyan
    $timer = [Diagnostics.Stopwatch]::StartNew()
    & $python $check.Args
    $seconds = [math]::Round($timer.Elapsed.TotalSeconds, 1)

    if ($LASTEXITCODE -eq 0) {
        Write-Host "PASSED in $seconds s" -ForegroundColor Green
    } else {
        Write-Host "FAILED in $seconds s" -ForegroundColor Red
        $failed += $check.Name
    }
}

if ($failed.Count -gt 0) {
    Write-Host "`nFailed: $($failed -join ', ')" -ForegroundColor Red
    exit 1
}
Write-Host "`nAll $($checks.Count) checks passed" -ForegroundColor Green
