"""Voice-activated keyword detection for emergency trigger."""
import logging
import threading
from typing import Callable, Optional

import config

logger = logging.getLogger(__name__)

# Optional imports so app can run without microphone deps
try:
    import speech_recognition as sr
    SPEECH_AVAILABLE = True
except ImportError:
    sr = None
    SPEECH_AVAILABLE = False

KEYWORDS = [k.lower() for k in config.EMERGENCY_KEYWORDS]


def _keyword_in_text(text: str) -> bool:
    if not text or not text.strip():
        return False
    lower = text.strip().lower()
    return any(kw in lower for kw in KEYWORDS)


def create_listener(
    on_emergency: Callable[[], None],
    on_status: Optional[Callable[[str], None]] = None,
) -> "VoiceListener":
    """Create a VoiceListener that calls on_emergency when a keyword is heard."""
    return VoiceListener(on_emergency=on_emergency, on_status=on_status)


class VoiceListener:
    """Listens for emergency keywords and triggers callback when detected."""

    def __init__(
        self,
        on_emergency: Callable[[], None],
        on_status: Optional[Callable[[str], None]] = None,
    ):
        self.on_emergency = on_emergency
        self.on_status = on_status
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._listening = False

    def _status(self, msg: str) -> None:
        if self.on_status:
            self.on_status(msg)
        logger.info(msg)

    def start(self) -> bool:
        """Start listening in a background thread. Returns False if speech recognition unavailable."""
        if not SPEECH_AVAILABLE:
            self._status("Speech recognition not available. Install: pip install SpeechRecognition PyAudio")
            return False
        if self._thread and self._thread.is_alive():
            self._status("Already listening.")
            return True
        self._stop.clear()
        self._listening = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        self._status("Listening for emergency words...")
        return True

    def stop(self) -> None:
        """Stop the listening thread."""
        self._listening = False
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3.0)
            self._thread = None
        self._status("Not listening")

    def is_listening(self) -> bool:
        return self._listening and self._thread is not None and self._thread.is_alive()

    def _run_loop(self) -> None:
        recognizer = sr.Recognizer()
        try:
            with sr.Microphone() as source:
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
        except Exception as e:
            logger.warning("Microphone init: %s", e)
        # Keep listening until user clicks Stop
        while not self._stop.is_set() and self._listening:
            try:
                with sr.Microphone() as source:
                    audio = recognizer.listen(source, timeout=4, phrase_time_limit=6)
            except sr.WaitTimeoutError:
                # No speech within timeout - normal, keep listening
                continue
            except OSError as e:
                if "WinError 999" in str(e) or "Invalid handle" in str(e):
                    continue
                logger.warning("Microphone error: %s", e)
                continue
            except Exception as e:
                # Any other error - log and keep listening
                logger.warning("Listen error: %s", e)
                continue
            try:
                text = recognizer.recognize_google(audio, language="en-US")
                if text and _keyword_in_text(text):
                    self._status("Emergency keyword detected.")
                    self.on_emergency()
                    # Short pause to avoid immediate re-trigger
                    self._stop.wait(timeout=8)
            except sr.UnknownValueError:
                pass
            except sr.RequestError as e:
                self._status(f"Speech API error: {e}")
            except Exception as e:
                logger.warning("Recognize error: %s", e)
        self._listening = False
