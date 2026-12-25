#!/usr/bin/env pwsh
#Requires -Version 7.0

<#
.SYNOPSIS
    Installs this repository's skills into user-level AI coding assistant scopes.

.DESCRIPTION
    Copies every skill directory found under <repo>/plugins/*/skills into the
    user-level skills directories for Codex CLI and/or Google Antigravity.
    Each skill is a folder that contains a SKILL.md file.

    Target locations:
    - Codex CLI: ~/.agents/skills
    - Antigravity (App, IDE, and CLI): ~/.gemini/config/skills

    Claude Code is not a target: install the skills there as plugins from this
    repository's marketplace (.claude-plugin/marketplace.json) instead.

.PARAMETER Target
    Which AI coding assistant(s) to install skills for.
    Valid values: 'Codex', 'Antigravity', 'All' (default).
    One or more values may be given, e.g. -Target Codex, Antigravity.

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
    ./Install-Skill.ps1 -Target Codex -SkipExisting

.EXAMPLE
    ./Install-Skill.ps1 -Target Antigravity
#>

[CmdletBinding(SupportsShouldProcess)]
param(
    [ValidateSet('Codex', 'Antigravity', 'All')]
    [string[]]$Target = 'All',

    [switch]$SkipExisting,

    [switch]$Force
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Source: plugins/<plugin>/skills/<skill> relative to this script
$SourceDir = Join-Path $PSScriptRoot 'plugins'

# Destination directories based on target
$all = $Target -contains 'All'
$DestDirs = @()
if ($all -or $Target -contains 'Codex') {
    $DestDirs += @{ Name = 'Codex CLI'; Path = Join-Path $HOME '.agents/skills' }
}
if ($all -or $Target -contains 'Antigravity') {
    # Global scope shared by the Antigravity App, IDE, and CLI.
    $DestDirs += @{ Name = 'Antigravity'; Path = Join-Path $HOME '.gemini/config/skills' }
}

if (-not (Test-Path -LiteralPath $SourceDir)) {
    throw "Source skills directory not found: $SourceDir"
}

# A skill is any directory plugins/<plugin>/skills/<skill> that contains a SKILL.md.
$skills = @(Get-ChildItem -LiteralPath $SourceDir -Directory |
    ForEach-Object { Join-Path $_.FullName 'skills' } |
    Where-Object { Test-Path -LiteralPath $_ -PathType Container } |
    ForEach-Object { Get-ChildItem -LiteralPath $_ -Directory } |
    Where-Object { Test-Path -LiteralPath (Join-Path $_.FullName 'SKILL.md') } |
    Sort-Object Name)

$duplicates = @($skills | Group-Object Name | Where-Object Count -gt 1)
if ($duplicates) {
    throw "Skill names must be unique across plugins: $($duplicates.Name -join ', ')"
}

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
