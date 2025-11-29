#!/bin/bash
# Game Master Agent Startup Script

echo "🎮 Starting D&D Game Master Agent..."
echo "=================================="

# Check if we're in the backend directory
if [ ! -f "pyproject.toml" ]; then
    echo "❌ Error: pyproject.toml not found. Please run this script from the backend directory."
    exit 1
fi

# Check if virtual environment is activated
if [ -z "$VIRTUAL_ENV" ]; then
    echo "⚠️  Virtual environment not detected. Activating..."
    if [ -d ".venv" ]; then
        source .venv/bin/activate
    else
        echo "❌ Virtual environment not found. Run: python -m venv .venv && source .venv/bin/activate"
        exit 1
    fi
fi

# Download required models if not already present
echo "📥 Ensuring models are downloaded..."
python src/agent.py download-files 2>/dev/null || true

# Start the game master agent
echo "🎭 Launching Game Master Agent..."
echo ""
echo "Environment:"
echo "  LIVEKIT_URL: $LIVEKIT_URL"
echo "  LIVEKIT_API_KEY: ${LIVEKIT_API_KEY:0:10}***"
echo ""

python src/day8_voice_game_master.py dev
