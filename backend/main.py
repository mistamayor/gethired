"""FastAPI backend — WebSocket server and orchestration."""

import asyncio
import json
import logging
import os

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from backend.audio import audio_stream, get_audio_device, list_audio_devices
from backend.transcriber import Transcriber
from backend.question_detector import QuestionDetector
from backend.session import Session
from backend.ai import get_provider

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="GetHired Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global state
session = Session.load()
ws_client: WebSocket | None = None
audio_task: asyncio.Task | None = None
is_running = False


def check_available_providers() -> dict[str, bool]:
    """Check which AI providers have API keys configured."""
    providers = {
        "claude": bool(os.getenv("ANTHROPIC_API_KEY")),
        "gemini": bool(os.getenv("GEMINI_API_KEY")),
    }
    for name, available in providers.items():
        status = "available" if available else "no API key"
        logger.info(f"AI Provider {name}: {status}")
    return providers


@app.on_event("startup")
async def startup():
    logger.info("GetHired backend starting...")
    check_available_providers()
    devices = list_audio_devices()
    logger.info("Available audio input devices:")
    for dev in devices:
        logger.info(f"  [{dev['index']}] {dev['name']} ({dev['channels']}ch)")


async def send_event(event: dict):
    """Send a JSON event to the connected WebSocket client."""
    global ws_client
    if ws_client:
        try:
            await ws_client.send_json(event)
        except Exception:
            pass


async def run_pipeline():
    """Main pipeline: audio → transcription → question detection → AI answer."""
    global is_running

    device_idx, device_name = get_audio_device()
    await send_event({"type": "status", "text": f"Listening on: {device_name}"})

    # Question handler
    async def handle_question(question: str):
        await send_event({"type": "question", "text": question})
        await send_event({"type": "status", "text": "Generating answer..."})

        try:
            provider = get_provider(session.ai_provider)
            await send_event({"type": "provider", "name": provider.provider_name})

            # Timeout for first token
            first_token = True
            thinking_task = None

            async def show_thinking():
                await asyncio.sleep(5)
                await send_event({"type": "answer_token", "text": "Thinking..."})

            thinking_task = asyncio.create_task(show_thinking())

            async for token in provider.stream_answer(question, session.context_dict()):
                if first_token:
                    first_token = False
                    if thinking_task and not thinking_task.done():
                        thinking_task.cancel()

                await send_event({"type": "answer_token", "text": token})

            await send_event({"type": "answer_complete"})
            await send_event({"type": "status", "text": "Listening..."})

        except Exception as e:
            logger.error(f"AI error: {e}")
            await send_event({"type": "error", "text": str(e)})
            await send_event({"type": "status", "text": "Listening..."})

    # Wire up question detector with async bridge
    loop = asyncio.get_event_loop()
    question_queue: asyncio.Queue[str] = asyncio.Queue()

    def on_question(text: str):
        loop.call_soon_threadsafe(question_queue.put_nowait, text)

    detector = QuestionDetector(on_question=on_question)

    # Wire up transcriber callbacks
    def on_interim(text: str):
        loop.call_soon_threadsafe(
            asyncio.ensure_future,
            send_event({"type": "interim", "text": text}),
        )

    def on_final(text: str):
        loop.call_soon_threadsafe(
            asyncio.ensure_future,
            send_event({"type": "final", "text": text}),
        )
        detector.feed_utterance(text)

    def on_status(text: str):
        loop.call_soon_threadsafe(
            asyncio.ensure_future,
            send_event({"type": "status", "text": text}),
        )

    transcriber = Transcriber(
        on_interim=on_interim,
        on_final=on_final,
        on_status=on_status,
    )

    try:
        await transcriber.start()

        # Start question handler coroutine
        async def question_worker():
            while is_running:
                try:
                    question = await asyncio.wait_for(question_queue.get(), timeout=1.0)
                    await handle_question(question)
                except asyncio.TimeoutError:
                    continue

        question_task = asyncio.create_task(question_worker())

        # Stream audio to transcriber
        async for chunk in audio_stream(device_idx):
            if not is_running:
                break
            await transcriber.send_audio(chunk)

        question_task.cancel()

    except Exception as e:
        logger.error(f"Pipeline error: {e}")
        await send_event({"type": "error", "text": str(e)})
    finally:
        await transcriber.stop()
        detector.reset()
        await send_event({"type": "status", "text": "Stopped"})


# --- HTTP Endpoints ---

@app.post("/start")
async def start_listening():
    global audio_task, is_running

    if is_running:
        return {"status": "already running"}

    is_running = True
    audio_task = asyncio.create_task(run_pipeline())
    return {"status": "started"}


@app.post("/stop")
async def stop_listening():
    global audio_task, is_running

    is_running = False
    if audio_task:
        audio_task.cancel()
        audio_task = None
    return {"status": "stopped"}


@app.get("/session")
async def get_session():
    return session.model_dump()


@app.post("/session")
async def update_session(data: Session):
    global session
    session = data
    session.save()
    logger.info(f"Session updated — provider: {session.ai_provider}")
    return {"status": "saved"}


@app.get("/devices")
async def get_devices():
    return {"devices": list_audio_devices()}


# --- WebSocket ---

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    global ws_client
    await ws.accept()
    ws_client = ws
    logger.info("WebSocket client connected")

    await send_event({"type": "status", "text": "Connected"})

    # Send current provider info
    try:
        provider = get_provider(session.ai_provider)
        await send_event({"type": "provider", "name": provider.provider_name})
    except Exception:
        await send_event({"type": "provider", "name": f"{session.ai_provider} (no API key)"})

    try:
        while True:
            # Keep connection alive, handle incoming messages if needed
            data = await ws.receive_text()
            try:
                msg = json.loads(data)
                if msg.get("type") == "trigger_answer":
                    # Manual trigger from frontend
                    pass
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
        ws_client = None
