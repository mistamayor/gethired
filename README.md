# GetHired — Real-Time AI Interview Co-Pilot

A macOS desktop app that captures system audio during live interviews (Zoom/Teams/Meet), transcribes speech in real time, detects interview questions, and generates tailored answers using your CV and the job description as context. Answers appear in a floating overlay window that stays on top of all other windows.

## Architecture

```
System Audio (BlackHole virtual device)
  → Deepgram Streaming STT (WebSocket)
    → Question Detection (silence threshold + heuristics)
      → AI Engine (Claude or Gemini — user selects per session)
        → Floating Overlay UI (always-on-top, not in screen share)
```

## Prerequisites

- macOS
- Python 3.11+
- Node.js 18+
- BlackHole 2ch virtual audio driver

## Setup

### 1. Install BlackHole

Download and install [BlackHole 2ch](https://existingaudio.com/blackhole/).

### 2. Configure macOS Audio

1. Open **Audio MIDI Setup** (search in Spotlight)
2. Click **+** → **Create Multi-Output Device**
3. Check both **Built-in Output** and **BlackHole 2ch**
4. Set this Multi-Output Device as your **system output** (Sound preferences or Control Center)

This routes all system audio to both your speakers and BlackHole simultaneously.

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API Keys

```bash
cp .env.example .env
```

Edit `.env` and add your API keys:

- **DEEPGRAM_API_KEY** (required) — for speech-to-text
- **ANTHROPIC_API_KEY** (optional) — for Claude answers
- **GEMINI_API_KEY** (optional) — for Gemini answers

You need at least one AI provider key (Anthropic or Gemini). Both can be configured to switch between them at runtime.

### 5. Install Frontend Dependencies

```bash
cd frontend
npm install
```

## Getting API Keys

| Provider | URL | Notes |
|----------|-----|-------|
| Deepgram | [deepgram.com](https://deepgram.com) | $200 free credit on signup |
| Anthropic (Claude) | [console.anthropic.com](https://console.anthropic.com) | Pay-as-you-go |
| Google (Gemini) | [aistudio.google.com](https://aistudio.google.com) | Generous free tier |

## Running

### Start the Backend

```bash
uvicorn backend.main:app --port 8765
```

### Start the Frontend

```bash
cd frontend
npm start
```

## Usage

1. Launch both backend and frontend
2. On first launch, expand the **Session Config** panel
3. Paste your CV and the job description
4. Enter the company name and role title
5. Select your AI provider (Claude or Gemini)
6. Choose your preferred tone
7. Click **Save Session**
8. Join your interview call
9. Click **Start** to begin listening

## Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Cmd+Shift+H` | Toggle window visibility |
| `Cmd+Shift+A` | Manually trigger answer from current transcript |

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DEEPGRAM_API_KEY` | Yes | — | Deepgram API key for STT |
| `ANTHROPIC_API_KEY` | No | — | Anthropic API key for Claude |
| `GEMINI_API_KEY` | No | — | Google API key for Gemini |
| `AUDIO_DEVICE_NAME` | No | `BlackHole 2ch` | Audio input device name |
| `BACKEND_PORT` | No | `8765` | Backend server port |

## Tech Stack

- **Audio**: sounddevice + BlackHole virtual driver
- **STT**: Deepgram (nova-2, streaming WebSocket)
- **AI**: Anthropic Claude / Google Gemini (switchable)
- **Backend**: Python, FastAPI, WebSockets
- **Frontend**: Electron (Node.js)
