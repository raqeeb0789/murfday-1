import { Button } from '@/components/livekit/button';
import { Sword, Crown } from '@phosphor-icons/react';

function WelcomeImage() {
  return (
    <div className="relative mb-8">
      <div className="mb-4 inline-flex items-center gap-4">
        <Sword size={64} weight="fill" className="text-accent animate-bounce" style={{ animationDelay: '0s' }} />
        <Crown size={80} weight="fill" className="text-accent/80 animate-bounce" style={{ animationDelay: '0.1s' }} />
        <Sword size={64} weight="fill" className="text-accent animate-bounce" style={{ animationDelay: '0.2s' }} />
      </div>
    </div>
  );
}

interface WelcomeViewProps {
  startButtonText: string;
  onStartCall: () => void;
}

export const WelcomeView = ({
  startButtonText,
  onStartCall,
  ref,
}: React.ComponentProps<'div'> & WelcomeViewProps) => {
  return (
    <div ref={ref}>
      <section className="bg-background flex h-full flex-col items-center justify-center text-center">
        <WelcomeImage />

        <h1 className="fantasy-text mb-2 text-5xl text-accent">⚔ ADVENTURE AWAITS ⚔</h1>
        
        <p className="text-foreground max-w-prose mb-2 leading-6 font-medium text-lg">
          Embark on an Epic Quest with AI Game Master
        </p>

        <p className="text-muted-foreground max-w-lg mb-8 text-sm leading-relaxed">
          Step into a world of dragons, magic, and ancient ruins. Speak your commands and let the Game Master guide your destiny.
        </p>

        <Button variant="primary" size="lg" onClick={onStartCall} className="fantasy-glow w-72 font-bold text-lg">
          🎮 Begin Your Adventure
        </Button>

        <p className="text-muted-foreground mt-6 text-xs">
          Voice-powered Dungeons & Dragons experience powered by AI
        </p>
      </section>

      <div className="fixed bottom-5 left-0 flex w-full items-center justify-center">
        <p className="text-muted-foreground max-w-prose pt-1 text-xs leading-5 font-normal text-pretty md:text-sm">
          For a better experience, allow microphone access and use a modern browser.
        </p>
      </div>
    </div>
  );
};
