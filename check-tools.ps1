[CmdletBinding()]
param(
    [string]$ClaudePath,
    [string]$AntigravityPath,
    [string]$BlenderPath
)

$ErrorActionPreference = 'Stop'

$tools = @(
    [pscustomobject]@{ Name = 'Claude Code'; Command = 'claude'; ExplicitPath = $ClaudePath }
    [pscustomobject]@{ Name = 'Antigravity'; Command = 'antigravity'; ExplicitPath = $AntigravityPath }
    [pscustomobject]@{ Name = 'Blender'; Command = 'blender'; ExplicitPath = $BlenderPath }
)

foreach ($tool in $tools) {
    $resolvedPath = $null

    if (-not [string]::IsNullOrWhiteSpace($tool.ExplicitPath)) {
        if (-not (Test-Path -LiteralPath $tool.ExplicitPath -PathType Leaf)) {
            throw "$($tool.Name): executable not found at '$($tool.ExplicitPath)'."
        }
        $resolvedPath = (Resolve-Path -LiteralPath $tool.ExplicitPath).ProviderPath
    }
    else {
        $command = Get-Command -Name $tool.Command -CommandType Application -ErrorAction SilentlyContinue |
            Select-Object -First 1
        if ($null -ne $command) {
            $resolvedPath = $command.Source
        }
    }

    $status = 'Not found on PATH; provide its executable path'
    if ($null -ne $resolvedPath) {
        $status = 'Located (integration not tested)'
    }

    [pscustomobject]@{
        Tool = $tool.Name
        Status = $status
        Path = $resolvedPath
    }
}
