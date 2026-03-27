"""Deepgram streaming speech-to-text using SDK v3+."""

import asyncio
import logging
import os
from typing import Callable

from deepgram import (
    DeepgramClient,
    DeepgramClientOptions,
    LiveOptions,
    LiveTranscriptionEvents,
)

logger = logging.getLogger(__name__)


class Transcriber:
    """Manages a Deepgram streaming WebSocket connection for real-time STT."""

    def __init__(
        self,
        on_interim: Callable[[str], None] | None = None,
        on_final: Callable[[str], None] | None = None,
        on_status: Callable[[str], None] | None = None,
    ):
        self.on_interim = on_interim
        self.on_final = on_final
        self.on_status = on_status
        self._connection = None
        self._client = None
        self._running = False

    async def start(self):
        """Open a streaming connection to Deepgram."""
        api_key = os.getenv("DEEPGRAM_API_KEY")
        if not api_key:
            raise RuntimeError("DEEPGRAM_API_KEY not set")

        config = DeepgramClientOptions(options={"keepalive": "true"})
        self._client = DeepgramClient(api_key, config)
        self._connection = self._client.listen.asyncwebsocket.v("1")

        # Register event handlers
        self._connection.on(LiveTranscriptionEvents.Transcript, self._on_transcript)
        self._connection.on(LiveTranscriptionEvents.Error, self._on_error)
        self._connection.on(LiveTranscriptionEvents.Close, self._on_close)

        options = LiveOptions(
            model="nova-2",
            language="en-GB",
            encoding="linear16",
            sample_rate=16000,
            channels=1,
            interim_results=True,
            punctuate=True,
            smart_format=True,
        )

        started = await self._connection.start(options)
        if started:
            self._running = True
            logger.info("Deepgram connection established")
            if self.on_status:
                self.on_status("Deepgram connected")
        else:
            raise RuntimeError("Failed to start Deepgram connection")

    async def send_audio(self, data: bytes):
        """Send raw audio bytes to Deepgram."""
        if self._connection and self._running:
            await self._connection.send(data)

    async def stop(self):
        """Close the Deepgram connection."""
        self._running = False
        if self._connection:
            await self._connection.finish()
            self._connection = None
            logger.info("Deepgram connection closed")

    async def _on_transcript(self, _self, result, **kwargs):
        """Handle transcript events from Deepgram."""
        try:
            channel = result.channel
            alternatives = channel.alternatives
            if not alternatives:
                return

            transcript = alternatives[0].transcript.strip()
            if not transcript:
                return

            is_final = result.is_final

            if is_final:
                logger.debug(f"Final: {transcript}")
                if self.on_final:
                    self.on_final(transcript)
            else:
                logger.debug(f"Interim: {transcript}")
                if self.on_interim:
                    self.on_interim(transcript)
        except Exception as e:
            logger.error(f"Error processing transcript: {e}")

    async def _on_error(self, _self, error, **kwargs):
        """Handle errors from Deepgram."""
        logger.error(f"Deepgram error: {error}")

    async def _on_close(self, _self, close, **kwargs):
        """Handle connection close — attempt reconnect."""
        logger.warning("Deepgram connection closed")
        self._running = False
        if self.on_status:
            self.on_status("Deepgram disconnected — reconnecting...")

        # Auto-reconnect after a brief delay
        await asyncio.sleep(1)
        try:
            await self.start()
            if self.on_status:
                self.on_status("Deepgram reconnected")
        except Exception as e:
            logger.error(f"Reconnection failed: {e}")
            if self.on_status:
                self.on_status(f"Reconnection failed: {e}")
