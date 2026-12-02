[CmdletBinding()]
param(
    [switch]$SkipClaudeLogin
)

$ErrorActionPreference = 'Stop'

function Test-Command($name) {
    return [bool](Get-Command $name -CommandType Application -ErrorAction SilentlyContinue)
}

function Update-SessionPath {
    $machine = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $user = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = "$machine;$user"
}

function Install-WithWinget($id, $label) {
    Write-Host "Installing $label ($id)..." -ForegroundColor Cyan
    winget install --id $id --exact --silent --accept-package-agreements --accept-source-agreements
    if ($LASTEXITCODE -ne 0) {
        throw "winget failed to install $label (exit code $LASTEXITCODE)."
    }
    Update-SessionPath
}

function Find-Blender {
    $command = Get-Command blender -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($command) { return $command.Source }
    $roots = @("$env:ProgramFiles\Blender Foundation", "${env:ProgramFiles(x86)}\Blender Foundation")
    foreach ($root in $roots) {
        if (Test-Path -LiteralPath $root) {
            $exe = Get-ChildItem -LiteralPath $root -Recurse -Filter blender.exe -ErrorAction SilentlyContinue |
                Sort-Object FullName -Descending | Select-Object -First 1
            if ($exe) { return $exe.FullName }
        }
    }
    return $null
}

if (-not (Test-Command winget)) {
    throw 'winget was not found. Install "App Installer" from the Microsoft Store, then run this script again.'
}

Write-Host 'This installs missing Git, Python, Node.js, Blender, Claude Code, and the Antigravity CLI, then runs the local Blender smoke test.'
$answer = Read-Host 'Continue? [y/N]'
if ($answer -notin @('y', 'yes')) {
    Write-Host 'Cancelled; no packages installed.'
    return
}

if (-not (Test-Command git)) { Install-WithWinget 'Git.Git' 'Git' }
if (-not (Test-Command python)) { Install-WithWinget 'Python.Python.3.12' 'Python 3.12' }
if (-not (Test-Command node)) { Install-WithWinget 'OpenJS.NodeJS.LTS' 'Node.js LTS' }

$blender = Find-Blender
if (-not $blender) {
    Install-WithWinget 'BlenderFoundation.Blender' 'Blender'
    $blender = Find-Blender
}

if (-not (Test-Command claude)) {
    Write-Host 'Installing Claude Code (npm)...' -ForegroundColor Cyan
    & npm.cmd install -g @anthropic-ai/claude-code
    if ($LASTEXITCODE -ne 0) { throw "npm failed to install Claude Code (exit code $LASTEXITCODE)." }
    Update-SessionPath
}

# Antigravity CLI is optional; browser Gemini is the fallback.
if (-not (Test-Command agy) -and -not $env:SKIP_ANTIGRAVITY) {
    Write-Host 'Installing Antigravity CLI (official installer)...' -ForegroundColor Cyan
    try {
        Invoke-RestMethod https://antigravity.google/cli/install.ps1 | Invoke-Expression
        $env:Path += ";$env:LOCALAPPDATA\agy\bin"
    } catch {
        Write-Warning "Antigravity CLI install failed: $($_.Exception.Message). Install it from antigravity.google/docs/cli/install."
    }
}
if (Test-Command agy) {
    & agy --version
    if ($LASTEXITCODE -ne 0) { Write-Warning 'Antigravity CLI was found but its version check failed; browser Gemini remains available.' }
}

Write-Host "`nInstalled tools:" -ForegroundColor Green
foreach ($tool in 'git', 'python', 'node', 'claude') {
    $found = Get-Command $tool -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $found) {
        throw "$tool was not found after setup. Open a new terminal and run setup.ps1 again."
    }
    Write-Host ("  {0,-8} {1}" -f $tool, $found.Source)
    & $found.Source --version
    if ($LASTEXITCODE -ne 0) { throw "$tool version check failed (exit code $LASTEXITCODE)." }
}
if (-not $blender) { throw 'Blender was not found after installation. Locate its executable before continuing.' }
Write-Host ("  {0,-8} {1}" -f 'blender', $blender)

if ($blender) {
    Write-Host "`nRunning Blender smoke test..." -ForegroundColor Cyan
    $outDir = Join-Path $PSScriptRoot ("output\smoke-test-windows-" + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path $outDir | Out-Null
    & $blender --background --factory-startup --python-exit-code 1 --python (Join-Path $PSScriptRoot 'smoke_test.py') -- $outDir
    if ($LASTEXITCODE -ne 0) { throw "Blender smoke test failed (exit code $LASTEXITCODE). See $outDir." }
    $blend = Join-Path $outDir 'smoke.blend'
    $png = Join-Path $outDir 'smoke.png'
    foreach ($artifact in @($blend, $png)) {
        if (-not (Test-Path -LiteralPath $artifact -PathType Leaf)) {
            throw "Smoke test failed: missing $artifact."
        }
        if ((Get-Item -LiteralPath $artifact).Length -eq 0) {
            throw "Smoke test failed: empty $artifact."
        }
    }
    Set-Content -LiteralPath (Join-Path $PSScriptRoot 'blender-path.txt') -Value $blender -Encoding UTF8
    Write-Host "Smoke-test artifacts created: $blend and $png. Inspect the render visually; model reload is not tested here." -ForegroundColor Green
}

if (-not $SkipClaudeLogin -and (Test-Command claude)) {
    Write-Host "`nNext: run 'claude' once in this folder and sign in with your Claude account." -ForegroundColor Yellow
}
Write-Host "Then start the agent with: claude --model sonnet" -ForegroundColor Yellow
Write-Host 'Antigravity is the default generator; sign in with agy before use. Chrome setup is only needed for the browser Gemini fallback.'
