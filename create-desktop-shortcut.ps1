# Creates HidBrowser.lnk on Desktop -> start.bat in this folder
$ErrorActionPreference = "Stop"
$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Bat = Join-Path $ProjectRoot "start.bat"
if (-not (Test-Path -LiteralPath $Bat)) {
    Write-Error "start.bat not found: $Bat"
    exit 1
}
$Desktop = [Environment]::GetFolderPath("Desktop")
if ([string]::IsNullOrWhiteSpace($Desktop)) {
    Write-Error "Could not resolve Desktop folder."
    exit 1
}
$LinkPath = Join-Path $Desktop "HidBrowser.lnk"
$Shell = New-Object -ComObject WScript.Shell
$Sc = $Shell.CreateShortcut($LinkPath)
$Sc.TargetPath = $Bat
$Sc.WorkingDirectory = $ProjectRoot
$Sc.Description = "HidBrowser"
$Sc.WindowStyle = 1
$Sc.Save()
Write-Host "Created: $LinkPath"
