# Frontend startup script with logging
# Usage: .\scripts\start-with-logs.ps1

# Create logs directory
$logsDir = ".\logs"
if (-not (Test-Path $logsDir)) {
    New-Item -ItemType Directory -Path $logsDir -Force | Out-Null
}

# Generate log filename with timestamp
$logFileName = "app-$(Get-Date -Format 'yyyy-MM-dd-HH-mm-ss').log"
$logFilePath = Join-Path $logsDir $logFileName

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Starting frontend development server..." -ForegroundColor Cyan
Write-Host "Log file: $logFilePath" -ForegroundColor Yellow
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Start frontend service, output to both terminal and log file
$process = Start-Process -FilePath "npm" -ArgumentList "start" -NoNewWindow -PassThru -RedirectStandardOutput $logFilePath -RedirectStandardError $logFilePath

# Display logs to terminal in real-time
$job = Start-Job -ScriptBlock {
    param($logFile)
    Get-Content $logFile -Wait -Tail 20
} -ArgumentList $logFilePath

# Wait for user to press Ctrl+C
try {
    Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Gray
    Wait-Process -Id $process.Id
} finally {
    Stop-Job $job
    Remove-Job $job
    Stop-Process -Id $process.Id -Force
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "Server stopped" -ForegroundColor Cyan
    Write-Host "Logs saved to: $logFilePath" -ForegroundColor Yellow
    Write-Host "========================================" -ForegroundColor Cyan
}
