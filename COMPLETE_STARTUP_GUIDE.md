# Complete D&D Game Master Voice Agent - Startup Guide

## 🎮 Overview
This is a complete voice-powered D&D Game Master experience with:
- **Frontend**: Fantasy-themed React/Next.js UI (Port 3001)
- **Backend**: Python agent with Gemini LLM + Murf TTS (Voice Pipeline)
- **Voice Pipeline**: Deepgram STT → Gemini LLM → Murf Falcon TTS

---

## ⚙️ System Setup (One-Time)

### Prerequisites Checklist
- [ ] Python 3.9+ installed
- [ ] Node.js 18+ installed
- [ ] pnpm package manager (`npm install -g pnpm`)
- [ ] Git (for cloning repo)
- [ ] API Keys obtained (see below)

### Get Your API Keys

| Service | Purpose | Get Key At |
|---------|---------|-----------|
| **LiveKit** | Video/Voice Infrastructure | https://cloud.livekit.io/ |
| **Google Gemini** | Language Model (LLM) | https://makersuite.google.com/app/apikey |
| **Deepgram** | Speech-to-Text (STT) | https://console.deepgram.com/ |
| **Murf Falcon** | Text-to-Speech (TTS) | https://app.murf.ai/api/ |

---

## 🚀 Quick Start (5 Minutes)

### Step 1: Backend Setup (Terminal 1)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
```

Edit `.env.local` with your API keys:
```powershell
Copy-Item .env.example .env.local
# Edit .env.local with your credentials
```

Download models (one-time):
```powershell
python src/agent.py download-files
```

### Step 2: Start Backend (Terminal 1)
```powershell
.\start_game_master.ps1
# OR manually:
python src/day8_voice_game_master.py dev
```

Expected output:
```
✓ VAD model loaded successfully
🎭 Starting Game Master session...
✓ Game Master connected and ready!
```

### Step 3: Frontend Setup (Terminal 2)
```powershell
cd frontend
pnpm install
Copy-Item .env.example .env.local
# Edit .env.local with same LiveKit credentials
```

### Step 4: Start Frontend (Terminal 2)
```powershell
pnpm dev
```

Expected output:
```
✓ Ready in 2.9s
- Local: http://localhost:3001
```

### Step 5: Open Browser
```
http://localhost:3001
```

Click **"Begin Your Adventure"** and speak!

---

## 📋 Detailed Setup Instructions

### Backend Installation (Detailed)

#### 1. Navigate to Backend
```powershell
cd c:\path\to\ten-days-of-voice-agents-2025\backend
```

#### 2. Create Virtual Environment
```powershell
# Create venv
python -m venv .venv

# Activate it
.\.venv\Scripts\Activate.ps1

# Verify activation (should show (.venv) prefix)
```

#### 3. Install Dependencies
```powershell
# Upgrade pip
pip install --upgrade pip

# Install project in editable mode
pip install -e .

# Takes 2-5 minutes depending on internet speed
```

#### 4. Configure Environment
```powershell
# Copy template
Copy-Item .env.example .env.local

# Edit with your credentials
notepad .env.local
```

Fill in these values:
```env
LIVEKIT_URL=wss://your-project-xxxxx.livekit.cloud
LIVEKIT_API_KEY=APIxxxxxxxxxxxxx
LIVEKIT_API_SECRET=your_secret_key_here
GOOGLE_API_KEY=AIzaxxxxxxxxxxxxxxxx
DEEPGRAM_API_KEY=xxxxx_from_deepgram
MURF_API_KEY=ap2_xxxxx_from_murf
```

#### 5. Download Models
```powershell
python src/agent.py download-files
```

This downloads (~500MB):
- Silero VAD model
- LiveKit Turn Detector
- Other ML models

---

### Frontend Installation (Detailed)

#### 1. Navigate to Frontend
```powershell
cd c:\path\to\ten-days-of-voice-agents-2025\frontend
```

#### 2. Install Dependencies
```powershell
# Install using pnpm (faster and more reliable)
pnpm install

# If pnpm not installed:
npm install -g pnpm
pnpm install
```

#### 3. Configure Environment
```powershell
Copy-Item .env.example .env.local
```

Edit `.env.local`:
```env
LIVEKIT_API_KEY=APIxxxxxxxxxxxxx
LIVEKIT_API_SECRET=your_secret_key_here
LIVEKIT_URL=wss://your-project-xxxxx.livekit.cloud
```

---

## ▶️ Running the Application

### Terminal 1: Backend Agent
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
.\start_game_master.ps1
```

Wait for:
```
✓ Game Master connected and ready!
```

### Terminal 2: Frontend Server
```powershell
cd frontend
pnpm dev
```

Wait for:
```
✓ Ready in 2.9s
- Local: http://localhost:3001
```

### Terminal 3 (Optional): LiveKit Server
If using **local LiveKit** (not Cloud):
```powershell
livekit-server --dev
```

---

## 🌐 Using the Application

### 1. Open Browser
```
http://localhost:3001
```

### 2. Welcome Screen
You'll see:
- 🗡️ Animated swords and crown
- ⚔️ "ADVENTURE AWAITS" title
- 🎮 "Begin Your Adventure" button

### 3. Start Adventure
Click the button and you'll hear:
```
"Welcome, traveler, to a world of dragons and magic. 
I am your Game Master. First, tell me your character's name..."
```

### 4. Voice Commands
Speak naturally:
- **Character Name**: "My name is Aragorn"
- **Character Type**: "I am a warrior"
- **Actions**: "I walk toward the tavern"
- **Combat**: "I draw my sword"

### 5. Chat Display
Messages appear in the UI:
- 🎭 **Game Master** messages in dark brown with gold borders
- 🎤 **Your messages** in subtle gold borders
- Timestamps visible on hover

---

## 🔧 Troubleshooting

### Frontend Won't Start
```powershell
# Clear build cache
rm -r .next
pnpm install
pnpm dev
```

### Backend Connection Error
```powershell
# Check environment variables
$env:LIVEKIT_URL
$env:LIVEKIT_API_KEY

# Verify it's not a typo
Get-Content .env.local
```

### "Port 3000 is in use"
The app will automatically use 3001. If not:
```powershell
# Kill process on port 3000
netstat -ano | findstr :3000
taskkill /PID <PID> /F
```

### No Audio from Agent
1. Check microphone access (click "Allow" in browser)
2. Check speaker volume
3. Verify API keys in `.env.local`
4. Check backend logs for errors

### Microphone Not Working
```
Browser Requirements:
- HTTPS or localhost (required for microphone)
- Allow permission when prompted
- Use Chrome/Firefox/Safari/Edge
```

### Agent Keeps Disconnecting
```powershell
# Check internet connection
Test-NetConnection google.com

# Restart both terminals
# Kill process and restart
```

---

## 📊 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    Your Web Browser                          │
│              http://localhost:3001                           │
│  ┌──────────────────────────────────────────────────────┐   │
│  │    Fantasy UI (React/Next.js)                        │   │
│  │  - Dark medieval colors                              │   │
│  │  - Gold accents & glow effects                       │   │
│  │  - Chat display                                      │   │
│  └──────────────────────────────────────────────────────┘   │
└──────────────────┬──────────────────────────────────────────┘
                   │ WebSocket (LiveKit)
                   │
        ┌──────────▼──────────┐
        │   LiveKit Server    │
        │  (Video/Voice Hub)  │
        └──────────┬──────────┘
                   │ IPC Connection
        ┌──────────▼─────────────────────────────────┐
        │  Python Agent Process (Backend)            │
        │  ┌─────────────────────────────────────┐   │
        │  │ Deepgram STT   ◄─ User speaks      │   │
        │  │ ▼                                   │   │
        │  │ Silero VAD     ◄─ Detect talking   │   │
        │  │ ▼                                   │   │
        │  │ Gemini LLM     ◄─ Generate story   │   │
        │  │ ▼                                   │   │
        │  │ Murf TTS       ► Output voice      │   │
        │  └─────────────────────────────────────┘   │
        └──────────────────────────────────────────┘
```

---

## 🎯 Voice Flow

1. **User Speaks** → Microphone captures audio
2. **STT (Deepgram)** → Converts speech to text
3. **VAD (Silero)** → Detects when user stops talking
4. **LLM (Gemini)** → Generates story response
5. **TTS (Murf)** → Converts text to speech
6. **Playback** → Audio plays to user

**Total latency**: 1-2 seconds (optimized with Murf Falcon)

---

## 📁 File Structure

```
ten-days-of-voice-agents-2025/
├── frontend/                    ← React/Next.js App
│   ├── components/
│   │   ├── app/
│   │   │   ├── welcome-view.tsx (Landing page)
│   │   │   ├── session-view.tsx (Chat interface)
│   │   │   └── game-view.tsx    (D&D UI)
│   │   ├── livekit/
│   │   │   ├── chat-entry.tsx   (Message styling)
│   │   │   └── button.tsx       (Fantasy buttons)
│   │   └── ...
│   ├── styles/globals.css       (Fantasy theme)
│   ├── .env.local              (Your credentials)
│   └── package.json
│
├── backend/                     ← Python Agent
│   ├── src/
│   │   ├── day8_voice_game_master.py (Main agent)
│   │   ├── agent.py            (Utils)
│   │   └── ...
│   ├── .env.local              (Your credentials)
│   ├── start_game_master.ps1   (Windows launcher)
│   ├── GAME_MASTER_SETUP.md    (Detailed guide)
│   └── pyproject.toml          (Dependencies)
│
└── README.md                    (This file)
```

---

## 🎨 Customization

### Change Game Master Personality
Edit `backend/src/day8_voice_game_master.py`:
```python
GM_INSTRUCTIONS = """
You are a Dungeons & Dragons-style Game Master...
(Modify instructions here)
"""
```

### Change UI Colors
Edit `frontend/styles/globals.css`:
```css
:root {
  --primary: #8b4513;      /* Main brown */
  --accent: #d4af37;       /* Gold */
  --background: #0a0a0a;   /* Black */
}
```

### Change Voice (TTS)
Edit `backend/src/day8_voice_game_master.py`:
```python
tts=MurfTTS(
    voice="en-US-matthew",    # Change voice
    style="Storytelling",      # Change style
)
```

Available Murf voices: masculine, feminine, various accents

---

## 🐛 Debug Mode

### Enable Verbose Logging
```powershell
# Backend
$env:LIVEKIT_LOG_LEVEL = "debug"
python src/day8_voice_game_master.py dev

# Frontend
npm run dev -- --debug
```

### Test Agent in Console
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python src/day8_voice_game_master.py console
```

Type commands directly:
```
> My name is Aragorn
> I am a warrior
> I look around
```

---

## ✅ Verification Checklist

- [ ] Python 3.9+ installed
- [ ] Node.js 18+ installed
- [ ] pnpm installed
- [ ] API keys obtained and configured
- [ ] Backend dependencies installed (`pip install -e .`)
- [ ] Frontend dependencies installed (`pnpm install`)
- [ ] Models downloaded (`python src/agent.py download-files`)
- [ ] `.env.local` files created and filled
- [ ] Backend starts without errors
- [ ] Frontend starts on port 3001
- [ ] Browser opens http://localhost:3001
- [ ] Microphone permission granted
- [ ] Agent responds to voice commands

---

## 🎬 Next Steps

### After First Run
1. Test basic voice commands
2. Try different character types
3. Explore the fantasy world
4. Share your adventure!

### Customization Ideas
- [ ] Add custom spells/abilities
- [ ] Create inventory system
- [ ] Add NPC interactions
- [ ] Build quest system
- [ ] Create combat rules

### Production Deployment
See `backend/GAME_MASTER_SETUP.md` for Docker and cloud deployment options.

---

## 📞 Support Resources

- **LiveKit Docs**: https://docs.livekit.io/
- **Deepgram Docs**: https://docs.deepgram.com/
- **Google Gemini**: https://ai.google.dev/
- **Murf Falcon**: https://murf.ai/api/
- **Next.js**: https://nextjs.org/docs

---

## 🎉 You're All Set!

Your D&D Game Master voice agent is ready to provide epic adventures!

**Start the adventure**:
1. Terminal 1: `.\start_game_master.ps1` (backend)
2. Terminal 2: `pnpm dev` (frontend)
3. Open: http://localhost:3001
4. Click: "Begin Your Adventure"
5. Speak: Your character name and class

**Happy adventuring!** 🐉⚔️

---

## 📝 Notes

- Agent remembers character details during the session
- Internet required for API calls (Gemini, Deepgram, Murf)
- Best experience with good microphone
- Tested on Windows, macOS, and Linux
- Works on Chrome, Firefox, Safari, Edge

**Created for the AI Voice Agents Challenge by murf.ai**
