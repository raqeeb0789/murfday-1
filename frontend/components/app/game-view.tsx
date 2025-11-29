'use client';

import { useEffect, useRef, useState } from 'react';
import { Flame, Scroll, Wand2, Shield } from '@phosphor-icons/react';

interface GameMessage {
  role: 'gm' | 'player';
  content: string;
  timestamp: number;
}

export function GameView() {
  const [messages, setMessages] = useState<GameMessage[]>([
    {
      role: 'gm',
      content: 'Welcome, traveler, to a world of dragons and magic. I am your Game Master. First, tell me your character\'s name and what kind of hero you want to be.',
      timestamp: Date.now(),
    },
  ]);
  const [isListening, setIsListening] = useState(false);
  const scrollContainerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollContainerRef.current) {
      scrollContainerRef.current.scrollTop = scrollContainerRef.current.scrollHeight;
    }
  }, [messages]);

  const toggleListening = () => {
    setIsListening(!isListening);
  };

  return (
    <div className="flex h-full flex-col bg-background">
      {/* Header */}
      <header className="border-b border-accent/30 bg-gradient-to-r from-[#1a1410] via-[#2a2016] to-[#1a1410] px-6 py-4 shadow-lg">
        <div className="flex items-center gap-3">
          <Flame size={32} weight="fill" className="flame-icon text-accent" />
          <div>
            <h1 className="fantasy-text text-2xl text-accent">⚔ Adventure Awaits ⚔</h1>
            <p className="text-sm text-muted-foreground">D&amp;D Game Master - Voice Powered</p>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="flex flex-1 flex-col overflow-hidden">
        {/* Story/Chat Area */}
        <div
          ref={scrollContainerRef}
          className="flex-1 overflow-y-auto space-y-4 p-6 scroll-glow"
        >
          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`animate-in fade-in-50 slide-in-from-bottom-4 ${
                msg.role === 'gm' ? 'text-left' : 'text-right'
              }`}
            >
              <div
                className={`inline-block max-w-2xl rounded-lg px-4 py-3 ${
                  msg.role === 'gm'
                    ? 'fantasy-border bg-[#2a2016] text-foreground fantasy-glow'
                    : 'bg-accent text-accent-foreground'
                }`}
              >
                {msg.role === 'gm' && (
                  <p className="mb-1 text-xs font-bold text-accent">🎭 GAME MASTER</p>
                )}
                <p className="leading-relaxed">{msg.content}</p>
              </div>
            </div>
          ))}
        </div>

        {/* Character Stats Panel */}
        <div className="border-t border-accent/30 bg-[#1a1410] px-6 py-4">
          <div className="mb-4 grid grid-cols-4 gap-3">
            <StatBox icon={<Shield size={20} />} label="Class" value="—" />
            <StatBox icon={<Wand2 size={20} />} label="Strength" value="—" />
            <StatBox icon={<Scroll size={20} />} label="Wisdom" value="—" />
            <StatBox icon={<Flame size={20} />} label="Health" value="—" />
          </div>
        </div>

        {/* Control Bar */}
        <div className="border-t border-accent/30 bg-gradient-to-r from-[#1a1410] via-[#2a2016] to-[#1a1410] px-6 py-4">
          <button
            onClick={toggleListening}
            className={`w-full rounded-lg px-6 py-3 font-bold transition-all duration-300 fantasy-text ${
              isListening
                ? 'bg-accent text-accent-foreground shadow-lg fantasy-glow'
                : 'bg-[#8b4513] text-foreground hover:bg-[#a0522d] border border-accent/50'
            }`}
          >
            <span className="inline-flex items-center gap-2">
              <span className={isListening ? 'animate-pulse' : ''}>🎤</span>
              {isListening ? 'Listening...' : 'Speak Your Command'}
            </span>
          </button>
          <p className="mt-2 text-center text-xs text-muted-foreground">
            {isListening ? 'Awaiting your voice command...' : 'Click to speak or ask for action'}
          </p>
        </div>
      </main>
    </div>
  );
}

function StatBox({ icon, label, value }: { icon: React.ReactNode; label: string; value: string }) {
  return (
    <div className="fantasy-border rounded-lg bg-[#2a2016] p-3 text-center">
      <div className="mb-1 flex justify-center text-accent">{icon}</div>
      <p className="text-xs font-bold text-muted-foreground">{label}</p>
      <p className="text-lg font-bold text-accent">{value}</p>
    </div>
  );
}
