# Frontend Setup - D&D Game Master UI

## Overview
Your frontend has been updated with a complete fantasy D&D Game Master theme featuring:
- **Dark Medieval Color Scheme**: Deep browns (#8b4513, #654321) with gold accents (#d4af37)
- **Fantasy Typography**: Text shadows and letter-spacing for a mystical feel
- **Animated Visual Effects**: Glowing borders, pulsing elements, flame flicker animations
- **Themed Components**: All UI buttons, toggles, and inputs styled with medieval aesthetics
- **Smooth Animations**: Transitions and motion effects for immersive experience

## Installation & Running

### Prerequisites
- Node.js 18+ or higher
- `pnpm` (package manager - already specified in package.json)

### Step 1: Install Dependencies
```bash
cd frontend
pnpm install
```

### Step 2: Configure Environment Variables
Copy the example file and add your LiveKit credentials:
```bash
Copy-Item .env.example .env.local -Force
```

Edit `.env.local` with your credentials:
```env
LIVEKIT_API_KEY=<your_api_key>
LIVEKIT_API_SECRET=<your_api_secret>
LIVEKIT_URL=wss://<project-subdomain>.livekit.cloud
```

### Step 3: Run Development Server
```bash
pnpm dev
```

The frontend will start at `http://localhost:3000`

## Features Updated

### 1. **Color Palette** (`styles/globals.css`)
- **Primary Color**: #8b4513 (Saddle Brown) - Main interactive elements
- **Accent Color**: #d4af37 (Gold) - Highlights, glows, borders
- **Background**: #0a0a0a (Deep Black) - Main dark background
- **Text**: #e8e4d0 (Cream) - Main foreground text
- **Cards**: #1a1410 (Very Dark Brown) - Card backgrounds

### 2. **Visual Effects** 
- `.fantasy-glow`: Golden shadow and inset glow effect
- `.fantasy-border`: Gradient border with golden accents
- `.fantasy-text`: Text shadow and letter-spacing for mystical look
- `.flame-icon`: Flickering animation for dynamic elements
- `.scroll-glow`: Pulsing glow on scroll containers

### 3. **Component Styling**

#### Welcome View (`components/app/welcome-view.tsx`)
- Epic fantasy title with sword and dragon emojis
- Adventure-themed welcome message
- Large "Begin Your Adventure" button with glow effect
- Animated bouncing icons

#### Game View (`components/app/game-view.tsx`)
- Themed header with flame icon and "⚔ Adventure Awaits ⚔"
- Game Master message display with fantasy borders
- Character stats panel (Class, Strength, Wisdom, Health)
- Voice command button with listening state indicator
- Auto-scrolling message container

#### Chat Messages (`components/livekit/chat-entry.tsx`)
- GM messages: Dark brown background with gold border and glow
- Player messages: Subtle gold accent border
- Timestamp display on hover
- Fantasy-styled sender names

#### Control Bar (`components/livekit/agent-control-bar/agent-control-bar.tsx`)
- Gradient background with fantasy colors
- Golden accent borders
- Glowing shadow effect
- Properly spaced controls

#### Buttons (`components/livekit/button.tsx`)
- Primary variant: Gradient brown with gold border and glow
- Outline variant: Gold bordered with glow on hover
- All variants use rounded-lg for medieval aesthetic

#### Toggles (`components/livekit/toggle.tsx`)
- Brown background buttons
- Gold highlight when active
- Glow effect on active state
- Smooth transitions

#### Tile Layout (`components/app/tile-layout.tsx`)
- Agent visualizer: Gradient brown with gold accent border
- Audio bars: Gold colored with glow effect
- Camera/screen share tiles: Fantasy border styling

## Dark Mode Preference
The application automatically starts in **dark mode** on first visit (system preference). Users can toggle between dark/light/system using the theme toggle button in the bottom-left corner.

## Responsive Design
- Mobile optimized with proper spacing and sizing
- Touch-friendly button sizes
- Adaptive layout for different screen sizes

## Typography
- **Font Family**: Public Sans (sans-serif) + Commit Mono (monospace)
- **Font Weight**: 600 for fantasy text elements
- **Letter Spacing**: 0.05em for medieval mystique

## Animation Details
- **Spring animations**: Used for tile movements (stiffness: 675, damping: 75)
- **Fade animations**: Used for message appearances
- **Flame flicker**: 1.5s loop on accent elements
- **Scroll pulse**: 2s pulse effect on chat container
- **Bounce**: Used on welcome screen icons

## Performance Considerations
- Uses `motion/react` for optimized animations
- Smooth transitions with GPU acceleration (transform and opacity)
- Efficient re-renders with React hooks
- Lazy loading of components where applicable

## Browser Compatibility
- Chrome/Chromium 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Troubleshooting

### Components Not Styling
Ensure dark mode is enabled:
1. Open browser DevTools
2. Check if `.dark` class is applied to `<html>` element
3. Use theme toggle button to switch modes

### Animations Not Playing
Check browser hardware acceleration:
1. DevTools → Settings → Rendering
2. Enable "Paint flashing" and "Rendering" options
3. Verify GPU acceleration is enabled

### Missing Icons
The components use `@phosphor-icons/react`. If icons don't appear:
1. Clear `.next` cache: `rm -rf .next`
2. Reinstall dependencies: `pnpm install`
3. Restart dev server: `pnpm dev`

## Next Steps
1. Connect to backend: Ensure `LIVEKIT_URL` points to your running LiveKit server
2. Test voice connection: Click "Begin Your Adventure" button
3. Verify agent responses: Check that game master messages appear in chat
4. Test character creation: Say your character name and class

## Additional Resources
- [Next.js Documentation](https://nextjs.org/docs)
- [Tailwind CSS](https://tailwindcss.com)
- [Phosphor Icons](https://phosphoricons.com)
- [LiveKit Documentation](https://docs.livekit.io)
