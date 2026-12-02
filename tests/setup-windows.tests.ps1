$ErrorActionPreference = 'Stop'
$project = Split-Path -Parent $PSScriptRoot
$fixture = Join-Path ([System.IO.Path]::GetTempPath()) ("character-agent-test-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $fixture | Out-Null

try {
    Copy-Item -LiteralPath (Join-Path $project 'setup.ps1') -Destination $fixture
    Copy-Item -LiteralPath (Join-Path $project 'smoke_test.py') -Destination $fixture
    $env:MOCK_TOOL = Join-Path $fixture 'fake-tool.cmd'
    $env:SKIP_ANTIGRAVITY = '1'
    $env:MOCK_BLENDER = Join-Path $fixture 'fake-blender.cmd'
    Set-Content -LiteralPath $env:MOCK_TOOL -Encoding ASCII -Value "@echo off`r`nexit /b 0"
    Set-Content -LiteralPath $env:MOCK_BLENDER -Encoding ASCII -Value @'
@echo off
if "%MOCK_RENDER%"=="exit" exit /b 7
if "%MOCK_RENDER%"=="missing" exit /b 0
echo mock blend>"%~8\smoke.blend"
echo mock png>"%~8\smoke.png"
exit /b 0
'@

    function Get-Command {
        param($Name, $CommandType, $ErrorAction)
        if ($Name -eq 'blender') {
            [pscustomobject]@{ Source = $env:MOCK_BLENDER }
        }
        elseif ($Name -eq 'agy') {
            return $null
        }
        else {
            [pscustomobject]@{ Source = $env:MOCK_TOOL }
        }
    }
    function Read-Host { param($Prompt); return $env:MOCK_ANSWER }
    function winget { throw 'Unexpected real package installation attempted.' }
    function npm.cmd { throw 'Unexpected real npm installation attempted.' }

    $env:MOCK_ANSWER = 'n'
    & (Join-Path $fixture 'setup.ps1') -SkipClaudeLogin
    if (Test-Path -LiteralPath (Join-Path $fixture 'output')) { throw 'Cancellation created output.' }

    $env:MOCK_ANSWER = 'y'
    $env:MOCK_RENDER = 'ok'
    & (Join-Path $fixture 'setup.ps1') -SkipClaudeLogin
    if (-not (Test-Path -LiteralPath (Join-Path $fixture 'blender-path.txt'))) {
        throw 'Successful smoke test did not save Blender path.'
    }

    foreach ($mode in @('exit', 'missing')) {
        $env:MOCK_RENDER = $mode
        $caught = $false
        try {
            & (Join-Path $fixture 'setup.ps1') -SkipClaudeLogin
        }
        catch {
            if ($_.Exception.Message -notlike '*smoke test failed*') { throw }
            $caught = $true
        }
        if (-not $caught) { throw "Smoke failure '$mode' was not reported." }
    }
    Write-Output 'PASS: Windows setup consent, existing tools, smoke success, command failure, and missing artifacts (mocked).'
}
finally {
    Remove-Item Env:\MOCK_RENDER -ErrorAction SilentlyContinue
    Remove-Item Env:\MOCK_ANSWER -ErrorAction SilentlyContinue
    Remove-Item Env:\MOCK_BLENDER -ErrorAction SilentlyContinue
    Remove-Item Env:\MOCK_TOOL -ErrorAction SilentlyContinue
    Remove-Item Env:\SKIP_ANTIGRAVITY -ErrorAction SilentlyContinue
    Remove-Item -LiteralPath $fixture -Recurse -Force
}
