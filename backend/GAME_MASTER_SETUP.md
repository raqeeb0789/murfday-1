# D&D Game Master Agent - Backend Setup & Running Guide

## Overview
This backend runs a Dungeons & Dragons-style Game Master agent powered by:
- **STT (Speech-to-Text)**: Deepgram Nova-3 model
- **LLM (Language Model)**: Google Gemini 2.5 Flash
- **TTS (Text-to-Speech)**: Murf Falcon (fastest TTS API)
- **Voice Activity Detection**: Silero VAD
- **Turn Detection**: LiveKit Multilingual Model

## Prerequisites

### System Requirements
- Python 3.9+ (preferably 3.12)
- Windows, macOS, or Linux
- ~2GB disk space for models
- Stable internet connection (for API calls)

### API Keys Required
1. **LiveKit Cloud** - Video/Voice Infrastructure
   - Sign up: https://cloud.livekit.io/
   - Get: `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`

2. **Google Gemini** - LLM
   - Get API key: https://makersuite.google.com/app/apikey
   - Set: `GOOGLE_API_KEY`

3. **Deepgram** - Speech-to-Text
   - Get API key: https://console.deepgram.com/
   - Set: `DEEPGRAM_API_KEY`

4. **Murf Falcon** - Text-to-Speech
   - Get API key: https://app.murf.ai/api/
   - Set: `MURF_API_KEY`

## Installation

### Step 1: Navigate to Backend Directory
```powershell
cd backend
```

### Step 2: Create Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies
```powershell
pip install --upgrade pip
pip install -e .
# or using uv (faster):
uv sync
```

### Step 4: Configure Environment Variables
```powershell
Copy-Item .env.example .env.local
```

Edit `.env.local` with your API keys:
```env
LIVEKIT_URL=wss://your-project.livekit.cloud
LIVEKIT_API_KEY=APIxxxxx
LIVEKIT_API_SECRET=your_secret_key
GOOGLE_API_KEY=AIzaxxxxx
DEEPGRAM_API_KEY=xxxxxxx
MURF_API_KEY=ap2_xxxxxxx
```

### Step 5: Download Models (One-time)
```powershell
python src/agent.py download-files
```

This downloads:
- Silero VAD model (~50MB)
- LiveKit Turn Detector (~500MB)
- Other required dependencies

## Running the Agent

### Option 1: Using the PowerShell Startup Script (Recommended)
```powershell
.\start_game_master.ps1
```

### Option 2: Manual Startup
```powershell
# Ensure virtual environment is activated
.\.venv\Scripts\Activate.ps1

# Run the agent in development mode
python src/day8_voice_game_master.py dev
```

### Option 3: Console Testing (Without Frontend)
```powershell
python src/day8_voice_game_master.py console
```

This allows you to test the agent directly in your terminal.

### Option 4: Production Mode
```powershell
python src/day8_voice_game_master.py start
```

## Expected Output

When the agent starts successfully, you should see:
```
🎮 Initializing Game Master Agent...
📥 Ensuring models are downloaded...
✓ VAD model loaded successfully
🎭 Starting Game Master session...
✓ Game Master connected and ready!
```

## Common Issues & Solutions

### Issue 1: "ParseIntError - called `Result::unwrap()` on an `Err` value"
**Cause**: Network connection issue or invalid port configuration
**Solution**:
```powershell
# Check LiveKit connection
$env:LIVEKIT_URL  # Should output: wss://xxxxx.livekit.cloud

# Verify port is not in use
netstat -ano | findstr :8081
```

### Issue 2: "ModuleNotFoundError: No module named 'livekit'"
**Cause**: Dependencies not installed
**Solution**:
```powershell
.\.venv\Scripts\Activate.ps1
pip install -e .
```

### Issue 3: "OSError: [WinError 64] The specified network name is no longer available"
**Cause**: LiveKit connection dropped or server unavailable
**Solution**:
1. Verify `LIVEKIT_URL` is correct
2. Check internet connection
3. Ensure LiveKit server is running/reachable
4. Restart the agent

### Issue 4: "ConnectionRefusedError" or "Failed to connect"
**Cause**: LiveKit server not running or not accessible
**Solution**:
1. If using local LiveKit:
   ```powershell
   livekit-server --dev
   ```
2. If using LiveKit Cloud, verify credentials in `.env.local`

### Issue 5: Models not downloading
**Cause**: Slow internet or disk space issues
**Solution**:
```powershell
# Check disk space (need ~2GB)
Get-Volume

# Force re-download
python src/agent.py download-files --force
```

## Testing the Agent

### Method 1: Console Mode
```powershell
python src/day8_voice_game_master.py console
```

Then type commands like:
```
My name is Aragorn
I am a warrior
I look around
```

### Method 2: With Frontend (Running)
1. Ensure frontend is running on port 3001
2. Agent running in another terminal
3. Visit http://localhost:3001
4. Click "Begin Your Adventure"
5. Speak your character name and class

## Performance Tips

### Optimize for Faster Response
1. **Use Gemini Flash** (already configured - faster than Pro)
2. **Enable Preemptive Generation** (already enabled - generates response while user speaking)
3. **Use Deepgram Nova-3** (already configured - real-time capable)
4. **Murf Falcon TTS** (already configured - fastest TTS)

### Monitor Performance
```powershell
# Add verbose logging
$env:LIVEKIT_LOG_LEVEL = "debug"
python src/day8_voice_game_master.py dev
```

## Architecture

### Voice Pipeline Flow
1. **User speaks** → Deepgram STT converts to text
2. **VAD detects** → When user finishes speaking
3. **Turn detection** → Determines conversation turn
4. **Gemini LLM** → Generates story response
5. **Murf TTS** → Converts response to speech
6. **PlayBack** → Sends audio to user

### Agent Features
- ✅ Turn-based conversation
- ✅ Context memory (remembers character, choices)
- ✅ Multi-language support
- ✅ Real-time audio streaming
- ✅ Preemptive response generation
- ✅ Automatic noise cancellation
- ✅ Metrics collection

## Files & Structure

```
backend/
├── src/
│   ├── day8_voice_game_master.py  ← Main agent file
│   ├── agent.py                    ← Default barista agent
│   └── ...other agents
├── .env.local                      ← Your credentials (DO NOT COMMIT)
├── .env.example                    ← Template for env vars
├── start_game_master.ps1          ← Windows startup script
├── start_game_master.sh           ← Unix startup script
└── pyproject.toml                 ← Dependencies
```

## Environment Variables Reference

| Variable | Required | Example | Description |
|----------|----------|---------|-------------|
| `LIVEKIT_URL` | ✅ | `wss://project.livekit.cloud` | LiveKit server URL |
| `LIVEKIT_API_KEY` | ✅ | `APIxxxxx` | LiveKit API key |
| `LIVEKIT_API_SECRET` | ✅ | `secret_key` | LiveKit secret |
| `GOOGLE_API_KEY` | ✅ | `AIzaxxxxx` | Google Gemini API key |
| `DEEPGRAM_API_KEY` | ✅ | `xxxxx` | Deepgram STT key |
| `MURF_API_KEY` | ✅ | `ap2_xxxxx` | Murf TTS API key |
| `LIVEKIT_LOG_LEVEL` | ❌ | `debug` | Logging level (info/debug) |

## Deployment

### Docker Deployment
```powershell
docker build -t game-master-agent .
docker run -e LIVEKIT_URL=... -e LIVEKIT_API_KEY=... game-master-agent
```

### Cloud Deployment (Recommended)
- Use LiveKit Cloud's agent deployment
- See: https://docs.livekit.io/agents/ops/deployment/

## Debugging

### Enable Verbose Logging
```powershell
$env:LIVEKIT_LOG_LEVEL = "debug"
$env:PYTHONUNBUFFERED = "1"
python src/day8_voice_game_master.py dev
```

### Common Log Messages
- `✓ VAD model loaded` = Good, models working
- `Initializing Game Master Agent` = Agent starting
- `connected and ready` = Ready for connections
- `ConnectionResetError` = Network issue

## Additional Resources

- [LiveKit Agents Docs](https://docs.livekit.io/agents/)
- [Deepgram STT](https://docs.deepgram.com/)
- [Google Gemini API](https://ai.google.dev/)
- [Murf Falcon TTS](https://murf.ai/api/)
- [Python Async/Await](https://docs.python.org/3/library/asyncio.html)

## Support

For issues:
1. Check error message above
2. Review environment variables
3. Check internet connection
4. Review logs with verbose mode
5. Check LiveKit Cloud dashboard for room/participant info

Happy adventuring! 🐉⚔️
