# Read-only tool inventory. Does not log in, create resources or deploy.
[CmdletBinding()]
param([switch]$IncludeAndroid, [switch]$IncludeWeb)
$ErrorActionPreference = 'Stop'
$tools = @('git', 'railway', 'ssh')
if ($IncludeAndroid) { $tools += 'java' }
if ($IncludeWeb) { $tools += @('node', 'npm') }
$missing = @()
foreach ($toolName in $tools) {
    $command = Get-Command $toolName -ErrorAction SilentlyContinue
    if ($null -eq $command) {
        $missing += $toolName
        Write-Output ('MISSING: ' + $toolName)
    } else {
        Write-Output ($toolName + ': ' + $command.Source)
        if ($toolName -eq 'java') { & $command.Source -version 2>&1 | ForEach-Object { "$_" } }
        else { & $command.Source --version }
        if ($LASTEXITCODE -ne 0) { throw ('Cannot read version: ' + $toolName) }
    }
}
Write-Output 'No app, database, Railway login or deployment was started.'
if ($missing.Count -gt 0) {
    Write-Output ('Install only the missing tools required by the runbook: ' + ($missing -join ', '))
    exit 1
}
