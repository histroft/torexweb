#!/bin/bash
PID=$(pgrep -f "python.*run.py")
if [ -n "$PID" ]; then
    echo "🛑 Stopping server (PID: $PID)"
    kill $PID
    sleep 2
    echo "✅ Server stopped"
else
    echo "❌ Server is not running"
fi
