# ⚡ Quick Reference - D&D Game Master Voice Agent

## 🎮 30-Second Quick Start

```powershell
# Terminal 1: Backend
cd backend
.\.venv\Scripts\Activate.ps1
.\start_game_master.ps1

# Terminal 2: Frontend (different window)
cd frontend
pnpm dev

# Browser
http://localhost:3001
```

---

## 🔧 Setup Checklist

- [ ] Python 3.9+ installed
- [ ] Node.js 18+ installed
- [ ] pnpm installed
- [ ] API keys: LiveKit, Google, Deepgram, Murf
- [ ] Backend: `pip install -e .`
- [ ] Frontend: `pnpm install`
- [ ] Models: `python src/agent.py download-files`

---

## 🚀 Common Commands

### Backend
```powershell
# Install
pip install -e .

# Download models (once)
python src/agent.py download-files

# Run (development)
python src/day8_voice_game_master.py dev

# Run (console testing)
python src/day8_voice_game_master.py console

# Run (production)
python src/day8_voice_game_master.py start

# Or use launcher
.\start_game_master.ps1
```

### Frontend
```powershell
# Install
pnpm install

# Run development
pnpm dev

# Build for production
pnpm build

# Start production build
pnpm start

# Lint/format
pnpm lint
pnpm format
```

---

## 📋 Environment Variables

### Backend (.env.local)
```env
LIVEKIT_URL=wss://project-xxxxx.livekit.cloud
LIVEKIT_API_KEY=APIxxxxx
LIVEKIT_API_SECRET=secret_key
GOOGLE_API_KEY=AIzaxxxxx
DEEPGRAM_API_KEY=xxxxx
MURF_API_KEY=ap2_xxxxx
```

### Frontend (.env.local)
```env
LIVEKIT_API_KEY=APIxxxxx
LIVEKIT_API_SECRET=secret_key
LIVEKIT_URL=wss://project-xxxxx.livekit.cloud
```

---

## 🌐 Ports

| Service | Port | URL |
|---------|------|-----|
| Frontend | 3001 | http://localhost:3001 |
| LiveKit Dev | 7880 | ws://localhost:7880 |
| Backend | N/A | (IPC) |

---

## 🎨 Colors (Fantasy Theme)

```css
--primary: #8b4513;        /* Brown */
--secondary: #654321;      /* Dark Brown */
--accent: #d4af37;         /* Gold */
--background: #0a0a0a;     /* Black */
--foreground: #e8e4d0;     /* Cream */
```

---

## 🔍 Troubleshooting

| Problem | Solution |
|---------|----------|
| Port 3000 in use | Automatically uses 3001 |
| Missing module | `pip install -e .` or `pnpm install` |
| No models | `python src/agent.py download-files` |
| Microphone error | Check browser permissions |
| Agent disconnects | Restart, check `.env.local` |
| Build fails | Clear `.next`, reinstall |

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `backend/src/day8_voice_game_master.py` | Agent code |
| `frontend/styles/globals.css` | Theme colors |
| `backend/.env.local` | Backend secrets |
| `frontend/.env.local` | Frontend secrets |
| `start_game_master.ps1` | Backend launcher |

---

## 🎯 Status Check

### Backend Ready ✓
```
✓ VAD model loaded successfully
✓ Starting Game Master session...
✓ Game Master connected and ready!
```

### Frontend Ready ✓
```
✓ Ready in 2.9s
- Local: http://localhost:3001
- Network: http://169.254.0.139:3001
```

---

## 💡 Tips

1. **Faster builds**: Frontend uses Turbopack
2. **Faster TTS**: Using Murf Falcon (fastest)
3. **Preemptive**: Agent generates while you speak
4. **No VAD delay**: Silero VAD instant detection
5. **Auto-noise**: BVC noise cancellation enabled

---

## 📖 Documentation Files

| File | Purpose |
|------|---------|
| `COMPLETE_STARTUP_GUIDE.md` | Full setup guide |
| `GAME_MASTER_SETUP.md` | Backend details |
| `FRONTEND_SETUP.md` | Frontend details |
| `IMPLEMENTATION_SUMMARY.md` | What was built |

---

## 🆘 Emergency Fixes

### Frontend not starting
```powershell
rm -r .next
pnpm install
pnpm dev
```

### Backend auth error
```powershell
# Verify credentials
Get-Content .env.local

# Check LiveKit Cloud dashboard
# https://cloud.livekit.io/
```

### Both failing
```powershell
# Kill all Node/Python processes
Get-Process python, node | Stop-Process -Force

# Clear caches
rm -r frontend/.next
rm -r backend/.venv

# Reinstall
cd backend && pip install -e .
cd ../frontend && pnpm install
```

---

## ✅ Verification Steps

1. Backend logs show: `✓ connected and ready!`
2. Frontend logs show: `✓ Ready in X.Xs`
3. Browser: `http://localhost:3001` loads
4. Click button → Hear: "Welcome, traveler..."
5. Speak → Agent responds

---

## 🎮 How to Play

1. **Say your name**: "My name is Aragorn"
2. **Choose class**: "I am a warrior"
3. **Explore world**: "I look around"
4. **Take actions**: "I draw my sword"
5. **Talk to NPCs**: "I speak to the innkeeper"

---

## 🚀 Next Steps

- [ ] Start backend
- [ ] Start frontend
- [ ] Create character
- [ ] Begin adventure
- [ ] Customize (instructions, voices, colors)
- [ ] Deploy to cloud

---

## 📞 Quick Links

- [LiveKit Docs](https://docs.livekit.io/)
- [Deepgram Docs](https://docs.deepgram.com/)
- [Google AI Studio](https://makersuite.google.com/)
- [Murf Falcon API](https://murf.ai/api/)
- [Next.js Docs](https://nextjs.org/docs)

---

## 🎉 You're Ready!

Everything is set up and ready to go. Start the backend and frontend, then open your browser and begin your adventure!

**Good luck, adventurer!** 🐉⚔️
