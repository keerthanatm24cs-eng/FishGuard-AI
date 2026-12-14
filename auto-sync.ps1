$quietSeconds = 30
$lastStatus = ""
$lastChange = Get-Date

Write-Host "FishGuard AI Auto-Sync Started!" -ForegroundColor Green

while ($true) {
    $status = git status --porcelain
    $currentStatus = $status -join "`n"

    if ($currentStatus -ne $lastStatus) {
        $lastStatus = $currentStatus
        $lastChange = Get-Date
        Write-Host "Changes detected..." -ForegroundColor Yellow
    }

    if ($currentStatus -ne "" -and
        ((Get-Date) - $lastChange).TotalSeconds -ge $quietSeconds) {

        git add -A
        git commit -m "Auto-sync: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"

        if ($LASTEXITCODE -eq 0) {
            git push
        }

        $lastStatus = ""
        $lastChange = Get-Date
    }

    Start-Sleep -Seconds 5
}