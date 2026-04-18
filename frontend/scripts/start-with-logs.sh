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

# Find and kill processes using port 8081
for pid in $(netstat -ano | grep ":8081" | awk '{print $5}' | sort -u); do
    if [ ! -z "$pid" ]; then
        echo "Killing process $pid on port 8081..."
        taskkill //F //PID "$pid" 2>/dev/null || true
    fi
done

# Find and kill processes using port 8082
for pid in $(netstat -ano | grep ":8082" | awk '{print $5}' | sort -u); do
    if [ ! -z "$pid" ]; then
        echo "Killing process $pid on port 8082..."
        taskkill //F //PID "$pid" 2>/dev/null || true
    fi
done

# Wait for processes to be killed
sleep 2

echo "Done."
echo ""

# Setup adb port forwarding for Android device (unaffected by IP changes)
echo "Setting up adb port forwarding..."
if command -v adb &> /dev/null; then
    # Start adb server if not running
    adb start-server > /dev/null 2>&1

    # Remove any existing port forwarding for 8081
    adb reverse --remove tcp:8081 2>/dev/null || true

    # Setup port forwarding: device localhost:8081 -> host localhost:8081
    if adb reverse tcp:8081 tcp:8081 > /dev/null 2>&1; then
        echo "✓ Port forwarding set up: device localhost:8081 → host localhost:8081"
        echo "  (This allows your device to connect via localhost, unaffected by IP changes)"
    else
        echo "⚠ No Android device found or adb not available"
        echo "  Your device will need to connect via IP address"
    fi
else
    echo "⚠ adb not found. Please ensure Android SDK platform-tools are installed."
fi
echo ""

# Start frontend service, output to both terminal and log file
# Use port 8081 for Development Build compatibility
npx expo start --clear --dev-client --port 8081 2>&1 | tee "$LOG_FILE"
