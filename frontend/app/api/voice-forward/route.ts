import { NextResponse } from 'next/server';

// Proxy endpoint that forwards voice transcripts from the frontend
// to the backend FastAPI `POST /voice-query` endpoint. This avoids CORS
// and lets the frontend call a same-origin route during development.

export async function POST(request: Request) {
  try {
    const body = await request.json();
    // Backend URL — adjust if your backend runs on a different port.
    const backendUrl = process.env.VOICE_BACKEND_URL || 'http://localhost:8000/voice-query';

    const resp = await fetch(backendUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });

    const data = await resp.json().catch(() => ({}));
    return NextResponse.json(data, { status: resp.status });
  } catch (err: any) {
    console.error('voice-forward proxy error', err);
    return NextResponse.json({ error: String(err) }, { status: 500 });
  }
}
