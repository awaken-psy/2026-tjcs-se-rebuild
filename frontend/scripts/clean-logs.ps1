# 日志清理脚本
# 保留最近7天的日志，删除更早的

$logsDir = ".\logs"

if (Test-Path $logsDir) {
    $cutoffDate = (Get-Date).AddDays(-7)
    $deletedCount = 0

    Get-ChildItem -Path $logsDir -Filter "*.log" | ForEach-Object {
        if ($_.LastWriteTime -lt $cutoffDate) {
            Remove-Item $_.FullName -Force
            $deletedCount++
            Write-Host "已删除: $($_.Name)" -ForegroundColor Gray
        }
    }

    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host "日志清理完成" -ForegroundColor Cyan
    Write-Host "删除了 $deletedCount 个旧日志文件" -ForegroundColor Yellow
    Write-Host "========================================" -ForegroundColor Cyan
} else {
    Write-Host "日志目录不存在: $logsDir" -ForegroundColor Yellow
}
