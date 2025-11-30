import React, { useMemo, useState } from 'react';
import { Button } from '@/components/livekit/button';
import { TShirt, ShoppingCart } from '@phosphor-icons/react';

function WelcomeImage() {
  return (
    <div className="relative mb-8">
      <div className="mb-4 inline-flex items-center gap-3">
        <div className="rounded-md bg-card p-4 shadow-md">
            <TShirt size={64} weight="duotone" className="text-primary" />
        </div>
      </div>
    </div>
  );
}

interface WelcomeViewProps {
  startButtonText: string;
  onStartCall: () => void;
}

export const WelcomeView = ({ startButtonText, onStartCall, ref }: React.ComponentProps<'div'> & WelcomeViewProps) => {
  const products = [
    {
      id: 'tee-001',
      name: 'Classic Black T-Shirt',
      price: 699,
      color: 'Black',
      image:
        'https://images.unsplash.com/photo-1520975918318-3a4a62b5e2e5?w=800&q=80&auto=format&fit=crop',
    },
    {
      id: 'tee-002',
      name: 'White Logo T-Shirt',
      price: 899,
      color: 'White',
      image:
        'https://images.unsplash.com/photo-1523381210434-271e8be1f52b?w=800&q=80&auto=format&fit=crop',
    },
    {
      id: 'hood-001',
      name: 'Black Zip Hoodie',
      price: 1499,
      color: 'Black',
      image:
        'https://images.unsplash.com/photo-1536871003299-6b4b94a5b9d9?w=800&q=80&auto=format&fit=crop',
    },
  ];

  const [cartOpen, setCartOpen] = useState(false);
  const [cartItems, setCartItems] = useState<
    { id: string; qty: number }[]
  >([]);

  const addToCart = (id: string) => {
    setCartItems((prev) => {
      const existing = prev.find((p) => p.id === id);
      if (existing) {
        return prev.map((p) => (p.id === id ? { ...p, qty: p.qty + 1 } : p));
      }
      return [...prev, { id, qty: 1 }];
    });
    setCartOpen(true);
  };

  const removeFromCart = (id: string) => {
    setCartItems((prev) => prev.filter((p) => p.id !== id));
  };

  const updateQty = (id: string, qty: number) => {
    if (qty <= 0) return removeFromCart(id);
    setCartItems((prev) => prev.map((p) => (p.id === id ? { ...p, qty } : p)));
  };

  const cartDetailed = useMemo(() => {
    return cartItems
      .map((ci) => {
        const product = products.find((p) => p.id === ci.id);
        if (!product) return null;
        return { ...product, qty: ci.qty };
      })
      .filter(Boolean) as (typeof products[0] & { qty: number })[];
  }, [cartItems]);

  const cartTotal = useMemo(() => {
    return cartDetailed.reduce((s, it) => s + it.price * it.qty, 0);
  }, [cartDetailed]);

  return (
    <div ref={ref} className="min-h-screen flex flex-col">
      <header className="w-full border-b" style={{ borderColor: 'var(--border)' }}>
        <div className="mx-auto max-w-6xl px-6 py-5 flex items-center justify-between">
          <div className="flex items-center gap-3">
              <div className="rounded-md bg-primary p-2">
                <TShirt size={26} weight="bold" className="text-primary-foreground" />
            </div>
            <h1 className="text-2xl font-semibold text-foreground">Heritage Tees</h1>
          </div>
          <nav className="flex items-center gap-4">
            <a className="text-sm text-muted-foreground hover:text-foreground">Shop</a>
            <a className="text-sm text-muted-foreground hover:text-foreground">About</a>
            <div className="relative">
              <button
                className="inline-flex items-center gap-2 px-3 py-1 rounded bg-card text-foreground"
                onClick={() => setCartOpen((s) => !s)}
                aria-label="Open cart"
              >
                <ShoppingCart size={20} />
                <span className="text-sm">Cart</span>
                {cartItems.length > 0 && (
                  <span className="ml-2 inline-flex items-center justify-center rounded-full bg-secondary text-secondary-foreground text-xs px-2">
                    {cartItems.reduce((s, x) => s + x.qty, 0)}
                  </span>
                )}
              </button>
            </div>
            <VoiceButton onStartCall={onStartCall} startButtonText={startButtonText} />
          </nav>
        </div>
      </header>

      <main className="flex-1 mx-auto max-w-6xl px-6 py-12">
        <section className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
          <div>
            <h2 className="text-4xl font-extrabold mb-4 text-foreground">Classic Tees, Built to Last</h2>
            <p className="text-muted-foreground mb-6 max-w-xl">
              Hand-picked fabrics, timeless colors, and a fit you'll reach for every week. Our tees are made for everyday wear.
            </p>
            <div className="flex gap-3">
              <Button variant="primary" size="lg" onClick={onStartCall}>Shop Now</Button>
              <Button variant="secondary" size="lg" onClick={() => {}}>Learn More</Button>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            {products.map((p) => (
              <div key={p.id} className="bg-card rounded-lg p-4 shadow-sm flex flex-col">
                <div className="h-36 bg-muted rounded-md mb-4 flex items-center justify-center overflow-hidden">
                  {p.image ? (
                    // Use a simple img tag to avoid Next.js Image remote config here
                    <img src={p.image} alt={p.name} className="w-full h-full object-cover" />
                  ) : (
                    <TShirt size={48} className="text-primary" />
                  )}
                </div>
                <div className="flex items-center justify-between mt-auto">
                  <div>
                    <h3 className="text-lg font-semibold text-foreground">{p.name}</h3>
                    <p className="text-sm text-muted-foreground">Color: {p.color}</p>
                  </div>
                  <div className="text-right">
                    <div className="text-lg font-bold">₹{p.price}</div>
                    <Button variant="primary" size="sm" onClick={() => addToCart(p.id)} className="mt-2">Add</Button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t py-6" style={{ borderColor: 'var(--border)' }}>
        <div className="mx-auto max-w-6xl px-6 text-center text-sm text-muted-foreground">
          © {new Date().getFullYear()} Heritage Tees — Crafted with care
        </div>
      </footer>

      {/* Cart drawer */}
      <div
        className={`fixed top-0 right-0 h-full w-80 bg-card shadow-lg transform transition-transform ${
          cartOpen ? 'translate-x-0' : 'translate-x-full'
        }`} 
        style={{ borderLeft: '1px solid var(--border)' }}
        aria-hidden={!cartOpen}
      >
        <div className="p-4 flex items-center justify-between border-b" style={{ borderColor: 'var(--border)' }}>
          <h4 className="text-lg font-semibold text-foreground">Your Cart</h4>
          <button onClick={() => setCartOpen(false)} className="text-muted-foreground">Close</button>
        </div>
        <div className="p-4 overflow-auto h-[calc(100%-160px)]">
          {cartDetailed.length === 0 && <div className="text-sm text-muted-foreground">Your cart is empty.</div>}
          {cartDetailed.map((it) => (
            <div key={it.id} className="flex gap-3 items-center mb-4">
              <div className="w-16 h-16 bg-muted rounded overflow-hidden">
                {it.image ? <img src={it.image} alt={it.name} className="w-full h-full object-cover" /> : <TShirt size={32} />}
              </div>
              <div className="flex-1">
                <div className="text-sm font-medium text-foreground">{it.name}</div>
                <div className="text-xs text-muted-foreground">₹{it.price}</div>
                <div className="mt-2 flex items-center gap-2">
                  <button className="px-2 py-1 border rounded" onClick={() => updateQty(it.id, it.qty - 1)}>-</button>
                  <div className="text-sm">{it.qty}</div>
                  <button className="px-2 py-1 border rounded" onClick={() => updateQty(it.id, it.qty + 1)}>+</button>
                  <button className="ml-2 text-xs text-destructive" onClick={() => removeFromCart(it.id)}>Remove</button>
                </div>
              </div>
            </div>
          ))}
        </div>
        <div className="p-4 border-t" style={{ borderColor: 'var(--border)' }}>
          <div className="flex items-center justify-between mb-3">
            <div className="text-sm text-muted-foreground">Total</div>
            <div className="text-lg font-bold">₹{cartTotal}</div>
          </div>
          <Button variant="primary" size="lg" onClick={() => alert('Checkout not implemented in demo')}>Checkout</Button>
        </div>
      </div>
    </div>
  );
};

function VoiceButton({ onStartCall, startButtonText }: { onStartCall: () => void; startButtonText: string }) {
  const [recognizing, setRecognizing] = useState(false);
  const [lastTranscript, setLastTranscript] = useState<string | null>(null);

  const startRecognition = async () => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert('SpeechRecognition not supported in this browser.');
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onstart = () => setRecognizing(true);
    recognition.onend = () => setRecognizing(false);

    recognition.onresult = async (ev: any) => {
      const text = ev.results[0][0].transcript;
      setLastTranscript(text);

      try {
        // Forward transcript to backend voice endpoint. This path is proxied by Next.js
        // to your backend in development via /api/voice-forward or adjust to full URL.
        const resp = await fetch('/api/voice-forward', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ transcript: text }),
        });
        if (!resp.ok) throw new Error(String(resp.status));
        const data = await resp.json();
        const reply = data?.reply || 'Okay';
        // speak reply
        if ('speechSynthesis' in window) {
          const u = new SpeechSynthesisUtterance(reply);
          window.speechSynthesis.cancel();
          window.speechSynthesis.speak(u);
        } else {
          alert(reply);
        }
      } catch (err) {
        console.error('voice query failed', err);
        alert('Voice query failed. See console.');
      }
    };

    recognition.onerror = (e: any) => {
      console.error('recognition error', e);
      setRecognizing(false);
      alert('Speech recognition error');
    };

    recognition.start();
  };

  return (
    <div className="flex items-center gap-2">
      <Button variant="secondary" size="sm" onClick={onStartCall}>{startButtonText || 'Connect'}</Button>
      <button
        className={`inline-flex items-center gap-2 px-3 py-1 rounded ${recognizing ? 'bg-destructive text-destructive-foreground' : 'bg-primary text-primary-foreground'}`}
        onClick={startRecognition}
      >
        {recognizing ? 'Listening…' : 'Voice Shop'}
      </button>
    </div>
  );
}
