#!/bin/bash
# Frontend startup script with logging
# Usage: ./scripts/start-with-logs.sh

# Create logs directory
mkdir -p logs

# Generate log filename with timestamp
LOG_FILE="logs/app-$(date +%Y-%m-%d-%H-%M-%S).log"

echo "========================================"
echo "Starting frontend development server..."
echo "Log file: $LOG_FILE"
echo "========================================"
echo ""

# Kill any existing Expo/Node processes on common ports
echo "Checking for existing processes..."
if command -v tasklist &> /dev/null; then
    # Windows: Use PowerShell to find and kill processes more reliably
    for PORT in 8081 8082; do
        PORT_PID=$(powershell.exe -Command "Get-NetTCPConnection -LocalPort $PORT -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess" 2>/dev/null)
        if [ ! -z "$PORT_PID" ]; then
            echo "Killing process $PORT_PID on port $PORT..."
            taskkill //F //PID "$PORT_PID" 2>/dev/null || true
            # Wait a moment for port to be released
            sleep 1
        fi
    done
else
    # Linux/Mac: Find and kill processes
    lsof -ti:8081 | xargs kill -9 2>/dev/null
    lsof -ti:8082 | xargs kill -9 2>/dev/null
fi
echo "Done."
echo ""

# Start frontend service, output to both terminal and log file
# Use port 8082 to avoid conflicts with default 8081
npx expo start --clear --dev-client --port 8082 2>&1 | tee "$LOG_FILE"
