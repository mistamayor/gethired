"""Audio capture from BlackHole virtual audio device using sounddevice."""

import asyncio
import logging
import os
from typing import AsyncGenerator

import numpy as np
import sounddevice as sd

logger = logging.getLogger(__name__)

SAMPLE_RATE = 16000
CHANNELS = 1
CHUNK_FRAMES = 4096
DTYPE = "int16"


def list_audio_devices() -> list[dict]:
    """List all available audio input devices."""
    devices = sd.query_devices()
    input_devices = []
    for i, dev in enumerate(devices):
        if dev["max_input_channels"] > 0:
            input_devices.append({"index": i, "name": dev["name"], "channels": dev["max_input_channels"]})
    return input_devices


def find_blackhole_device(override_name: str | None = None) -> int | None:
    """Find the BlackHole audio device index."""
    target = override_name or os.getenv("AUDIO_DEVICE_NAME", "BlackHole")
    devices = sd.query_devices()
    for i, dev in enumerate(devices):
        if target.lower() in dev["name"].lower() and dev["max_input_channels"] > 0:
            return i
    return None


def get_audio_device() -> tuple[int | None, str]:
    """Get the audio device to use. Returns (device_index, device_name)."""
    override = os.getenv("AUDIO_DEVICE_NAME")
    device_idx = find_blackhole_device(override)

    if device_idx is not None:
        name = sd.query_devices(device_idx)["name"]
        logger.info(f"Using audio device: {name} (index {device_idx})")
        return device_idx, name

    logger.warning(
        "BlackHole device not found. Available input devices:"
    )
    for dev in list_audio_devices():
        logger.warning(f"  [{dev['index']}] {dev['name']} ({dev['channels']}ch)")

    # Fall back to default input device
    default = sd.default.device[0]
    if default is not None and default >= 0:
        name = sd.query_devices(default)["name"]
        logger.warning(f"Falling back to default input: {name} (index {default})")
        return default, name

    return None, "No device"


async def audio_stream(device_index: int | None = None) -> AsyncGenerator[bytes, None]:
    """Async generator yielding raw 16-bit PCM audio chunks from the selected device."""
    loop = asyncio.get_event_loop()
    queue: asyncio.Queue[bytes] = asyncio.Queue()

    def callback(indata: np.ndarray, frames: int, time_info, status):
        if status:
            logger.warning(f"Audio callback status: {status}")
        # Convert float32 to int16 PCM
        pcm = (indata[:, 0] * 32767).astype(np.int16).tobytes()
        loop.call_soon_threadsafe(queue.put_nowait, pcm)

    if device_index is None:
        device_index, _ = get_audio_device()

    if device_index is None:
        raise RuntimeError("No audio input device available")

    stream = sd.InputStream(
        device=device_index,
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        blocksize=CHUNK_FRAMES,
        dtype="float32",
        callback=callback,
    )

    with stream:
        logger.info("Audio stream started")
        while True:
            chunk = await queue.get()
            yield chunk
