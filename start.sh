#!/bin/bash
# Agent Platform Startup Script

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$SCRIPT_DIR/backend"
FRONTEND_DIR="$SCRIPT_DIR/frontend-app"

# Determine node path
if [ -x "/home/desc/node-v22.12.0-linux-x64/bin/node" ]; then
    export PATH="/home/desc/node-v22.12.0-linux-x64/bin:$PATH"
fi

echo "=== Agent Platform ==="

# Start backend
echo "[1/2] Starting backend (http://localhost:8000)..."
cd "$BACKEND_DIR"
nohup python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --log-level warning > /tmp/agent_platform_backend.log 2>&1 &
BACKEND_PID=$!
echo "Backend PID: $BACKEND_PID"

# Wait for backend
sleep 3
if ! curl -sf http://localhost:8000/api/health > /dev/null 2>&1; then
    echo "ERROR: Backend failed to start. Check /tmp/agent_platform_backend.log"
    exit 1
fi
echo "Backend OK"

# Build frontend if needed
if [ ! -d "$FRONTEND_DIR/dist" ]; then
    echo "Building frontend..."
    cd "$FRONTEND_DIR" && npm run build > /dev/null 2>&1
fi

# Start frontend with Vite preview (supports /api proxy)
echo "[2/2] Starting frontend (http://localhost:3000)..."
cd "$FRONTEND_DIR"
nohup node_modules/.bin/vite preview --port 3000 --host 0.0.0.0 > /tmp/agent_platform_frontend.log 2>&1 &
FRONTEND_PID=$!
echo "Frontend PID: $FRONTEND_PID"

sleep 3
if ! curl -sf http://localhost:3000 > /dev/null 2>&1; then
    echo "ERROR: Frontend failed to start. Check /tmp/agent_platform_frontend.log"
    exit 1
fi
echo "Frontend OK"

echo ""
echo "=== Agent Platform is running ==="
echo "  Frontend: http://localhost:3000"
echo "  Backend:  http://localhost:8000"
echo "  API Docs: http://localhost:8000/docs"
echo ""
echo "Data stored at: /mnt/jzydisk/server_data"
echo "Backend log:  /tmp/agent_platform_backend.log"
echo "Frontend log: /tmp/agent_platform_frontend.log"
echo ""
echo "Stop with: kill $BACKEND_PID $FRONTEND_PID"
