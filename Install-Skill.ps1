#!/usr/bin/env pwsh
#Requires -Version 7.0

<#
.SYNOPSIS
    Installs this repository's skills into user-level AI coding assistant scopes.

.DESCRIPTION
    Copies every skill directory found under <repo>/.claude/skills into the
    user-level skills directories for Claude Code, GitHub Copilot, Codex CLI,
    and/or Google Antigravity.
    Each skill is a folder that contains a SKILL.md file.

    Target locations:
    - Claude Code: ~/.claude/skills
    - GitHub Copilot: ~/.copilot/skills and ~/.agents/skills
    - Codex CLI: ~/.agents/skills
    - Antigravity (App, IDE, and CLI): ~/.gemini/config/skills
    A destination shared by several targets is copied to only once.

.PARAMETER Target
    Which AI coding assistant(s) to install skills for.
    Valid values: 'ClaudeCode', 'GitHubCopilot', 'Codex', 'Antigravity', 'All' (default).
    One or more values may be given, e.g. -Target ClaudeCode, Codex.

.PARAMETER SkipExisting
    Skip skills that already exist in the destination instead of overwriting them.
    By default, existing skills are overwritten.

.PARAMETER Force
    Deprecated no-op kept for backward compatibility; overwriting is now the default.

.PARAMETER WhatIf
    Show what would be copied without making any changes.

.EXAMPLE
    ./Install-Skill.ps1

.EXAMPLE
    ./Install-Skill.ps1 -Target ClaudeCode -SkipExisting

.EXAMPLE
    ./Install-Skill.ps1 -Target GitHubCopilot

.EXAMPLE
    ./Install-Skill.ps1 -Target Codex

.EXAMPLE
    ./Install-Skill.ps1 -Target Antigravity
#>

[CmdletBinding(SupportsShouldProcess)]
param(
    [ValidateSet('ClaudeCode', 'GitHubCopilot', 'Codex', 'Antigravity', 'All')]
    [string[]]$Target = 'All',

    [switch]$SkipExisting,

    [switch]$Force
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Source: .claude/skills relative to this script
$SourceDir = Join-Path $PSScriptRoot '.claude/skills'

# Destination directories based on target
$all = $Target -contains 'All'
$DestDirs = @()
if ($all -or $Target -contains 'ClaudeCode') {
    $DestDirs += @{ Name = 'Claude Code'; Path = Join-Path $HOME '.claude/skills' }
}
if ($all -or $Target -contains 'GitHubCopilot') {
    $DestDirs += @{ Name = 'GitHub Copilot (primary)'; Path = Join-Path $HOME '.copilot/skills' }
    $DestDirs += @{ Name = 'GitHub Copilot (shared)'; Path = Join-Path $HOME '.agents/skills' }
}
if ($all -or $Target -contains 'Codex') {
    $DestDirs += @{ Name = 'Codex CLI'; Path = Join-Path $HOME '.agents/skills' }
}
if ($all -or $Target -contains 'Antigravity') {
    # Global scope shared by the Antigravity App, IDE, and CLI.
    $DestDirs += @{ Name = 'Antigravity'; Path = Join-Path $HOME '.gemini/config/skills' }
}

# Merge targets that share a destination (~/.agents/skills) so it is copied once.
$DestDirs = @($DestDirs | Group-Object { $_.Path } | ForEach-Object {
    @{ Name = ($_.Group.Name -join ' + '); Path = $_.Name }
})

if (-not (Test-Path -LiteralPath $SourceDir)) {
    throw "Source skills directory not found: $SourceDir"
}

# A skill is any immediate subdirectory of the source that contains a SKILL.md.
$skills = @(Get-ChildItem -LiteralPath $SourceDir -Directory |
    Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md') })

if (-not $skills) {
    Write-Warning "No skills (directories containing SKILL.md) found in $SourceDir"
    return
}

$totalInstalled = 0
$totalSkipped   = 0

foreach ($destInfo in $DestDirs) {
    $destDir = $destInfo.Path
    $destName = $destInfo.Name

    if (-not (Test-Path -LiteralPath $destDir)) {
        if ($PSCmdlet.ShouldProcess($destDir, 'Create directory')) {
            New-Item -ItemType Directory -Path $destDir -Force | Out-Null
        }
    }

    Write-Host "`nTarget: $destName" -ForegroundColor Magenta
    Write-Host "Installing $($skills.Count) skill(s) to $destDir" -ForegroundColor Cyan

    $installed = 0
    $skipped   = 0

    foreach ($skill in $skills) {
        $targetPath = Join-Path $destDir $skill.Name

        if ((Test-Path -LiteralPath $targetPath) -and $SkipExisting) {
            Write-Host "  [skip] $($skill.Name) (already exists; omit -SkipExisting to overwrite)" -ForegroundColor Yellow
            $skipped++
            continue
        }

        if ($PSCmdlet.ShouldProcess($targetPath, "Copy skill '$($skill.Name)' to $destName")) {
            if (Test-Path -LiteralPath $targetPath) {
                Remove-Item -LiteralPath $targetPath -Recurse -Force
            }
            Copy-Item -LiteralPath $skill.FullName -Destination $targetPath -Recurse -Force
            Write-Host "  [ok]   $($skill.Name)" -ForegroundColor Green
            $installed++
        }
    }

    $totalInstalled += $installed
    $totalSkipped   += $skipped
}

Write-Host "`nDone. Total installed: $totalInstalled, Total skipped: $totalSkipped" -ForegroundColor Cyan
