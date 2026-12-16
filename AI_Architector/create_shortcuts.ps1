<# 
.SYNOPSIS
    Creates Start Menu and Desktop shortcuts for AI Architector.
.DESCRIPTION
    Run this script after extracting AI_Architector_Windows.zip to create shortcuts.
    Can be run as Administrator (for all users) or as current user.
#>

param(
    [switch]$AllUsers,
    [switch]$NoDesktop
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$exePath = Join-Path $scriptDir "AI_Architector.exe"

if (-not (Test-Path $exePath)) {
    Write-Error "AI_Architector.exe not found at $exePath"
    exit 1
}

Write-Host "Creating shortcuts for AI Architector..." -ForegroundColor Cyan

# Determine Start Menu path
if ($AllUsers) {
    $startMenuPath = [Environment]::GetFolderPath("CommonStartMenu")
    $desktopPath = [Environment]::GetFolderPath("CommonDesktopDirectory")
} else {
    $startMenuPath = [Environment]::GetFolderPath("StartMenu")
    $desktopPath = [Environment]::GetFolderPath("Desktop")
}

$shortcutDir = Join-Path $startMenuPath "AI Architector"
if (-not (Test-Path $shortcutDir)) {
    New-Item -ItemType Directory -Path $shortcutDir -Force | Out-Null
}

# Create Start Menu shortcut
$startMenuShortcut = Join-Path $shortcutDir "AI Architector.lnk"
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($startMenuShortcut)
$shortcut.TargetPath = $exePath
$shortcut.WorkingDirectory = $scriptDir
$shortcut.Description = "AI Architector - Professional Workspace"
$shortcut.Save()
Write-Host "Created: $startMenuShortcut" -ForegroundColor Green

# Create Uninstall shortcut (placeholder - would need actual uninstaller)
$uninstallShortcut = Join-Path $shortcutDir "Uninstall.lnk"
$shortcut2 = $shell.CreateShortcut($uninstallShortcut)
$shortcut2.TargetPath = "ms-settings:appsfeatures"
$shortcut2.Description = "Uninstall AI Architector"
$shortcut2.Save()

# Create Desktop shortcut
if (-not $NoDesktop) {
    $desktopShortcut = Join-Path $desktopPath "AI Architector.lnk"
    $shortcut3 = $shell.CreateShortcut($desktopShortcut)
    $shortcut3.TargetPath = $exePath
    $shortcut3.WorkingDirectory = $scriptDir
    $shortcut3.Description = "AI Architector - Professional Workspace"
    $shortcut3.Save()
    Write-Host "Created: $desktopShortcut" -ForegroundColor Green
}

Write-Host "`nDone! You can now launch AI Architector from Start Menu or Desktop." -ForegroundColor Cyan