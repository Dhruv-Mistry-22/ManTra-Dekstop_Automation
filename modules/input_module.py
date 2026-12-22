# modules/input_module.py
# ManTra — Voice Input Module (REWRITE)
# Replaces Google Speech Recognition (internet-required) with OpenAI Whisper (fully offline).
#
# Key changes from V1:
#   - No internet required after model download.
#   - Whisper 'small' model: ~244MB, ~5-10s transcription on CPU, good accuracy.
#   - Wake word detection uses rapidfuzz fuzzy matching — handles noise and partial matches.
#   - Same public function signatures as V1 so main.py needs minimal changes.
#   - get_voice_command() now returns a dict with transcript + confidence info.

import os
import re
import logging
import threading
import tempfile
import time

# CRITICAL WINDOWS FIX: PyTorch MUST be imported on the main thread first.
# If imported inside a background QThread, c10.dll throws WinError 1114.
import torch
import whisper

logger = logging.getLogger(__name__)

# ── Whisper model ─────────────────────────────────────────────────────────────
# Loaded lazily on first call — avoids a 3-5s startup delay every launch.
# "small" = best accuracy/speed tradeoff for CPU-only systems.
_whisper_model = None
_model_lock    = threading.Lock()
WHISPER_MODEL_SIZE = "small"

def _load_whisper():
    global _whisper_model
    if _whisper_model is not None:
        return _whisper_model
    with _model_lock:
        if _whisper_model is not None:   # double-checked locking
            return _whisper_model
        try:
            import whisper
            logger.info("[input] Loading Whisper '%s' model (first run may download ~244MB)...",
                        WHISPER_MODEL_SIZE)
            _whisper_model = whisper.load_model(WHISPER_MODEL_SIZE)
            logger.info("[input] Whisper model loaded.")
        except ImportError:
            raise RuntimeError(
                "[input] openai-whisper not installed.\n"
                "Run: pip install openai-whisper"
            )
    return _whisper_model


# ── Wake word configuration ───────────────────────────────────────────────────
WAKE_WORDS = [
    "hey mantra", "hi mantra", "hello mantra",
    "wake up mantra", "wakeup mantra",
    "mantra", "hey mentor", "hi","hello","a mantra"   # common mishearings
]
WAKE_WORD_FUZZY_THRESHOLD = 75   # rapidfuzz score out of 100

# ── Audio recording settings ──────────────────────────────────────────────────
RECORD_SECONDS   = 7      # max initial wake-word recording window in seconds
FOLLOWUP_SECONDS = 4      # max follow-up command recording window after wake word
SAMPLE_RATE      = 16000  # Whisper requires 16kHz
CHANNELS         = 1      # mono
CHUNK            = 1024   # frames per buffer


# ── Audio recording ───────────────────────────────────────────────────────────
def _record_audio(duration: int = RECORD_SECONDS, stop_event: threading.Event | None = None):
    """
    Record audio from the default microphone for `duration` seconds using a
    non-blocking callback stream and stop_event so cancellation returns within
    ~50 ms even if the audio device stalls, without leaking the microphone stream.
    Returns a 1D float32 numpy array, or None on failure/cancel.
    """
    try:
        import sounddevice as sd
        import numpy as np

        if stop_event is not None and stop_event.is_set():
            return None

        print(f"[Mantra] Listening for {duration}s...")
        target_frames = int(duration * SAMPLE_RATE)
        collected = []
        frames_read = 0
        lock = threading.Lock()
        done_event = threading.Event()

        def _callback(indata, frames, _time_info, _status):
            nonlocal frames_read
            if stop_event is not None and stop_event.is_set():
                done_event.set()
                raise sd.CallbackAbort()
            with lock:
                remaining = target_frames - frames_read
                if remaining <= 0:
                    done_event.set()
                    raise sd.CallbackStop()
                chunk = indata[:remaining].copy()
                collected.append(chunk)
                frames_read += len(chunk)
                if frames_read >= target_frames:
                    done_event.set()
                    raise sd.CallbackStop()

        stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype="float32",
            blocksize=CHUNK,
            callback=_callback,
        )
        stream.start()
        try:
            start_t = time.monotonic()
            max_wait = duration + 2.0
            while not done_event.is_set():
                if stop_event is not None and stop_event.is_set():
                    stream.abort(ignore_errors=True)
                    return None
                if time.monotonic() - start_t >= max_wait:
                    break
                if stop_event is not None:
                    stop_event.wait(0.05)
                else:
                    time.sleep(0.05)
        finally:
            try:
                stream.abort(ignore_errors=True)
            except Exception:
                pass
            try:
                stream.close(ignore_errors=True)
            except Exception:
                pass

        if stop_event is not None and stop_event.is_set():
            return None

        with lock:
            if not collected:
                return None
            return np.concatenate(collected, axis=0).flatten()

    except ImportError:
        logger.error("[input] sounddevice not installed. Run: pip install sounddevice numpy")
        return None
    except Exception as e:
        logger.error("[input] Audio recording failed: %s", e)
        return None


# ── Whisper transcription ─────────────────────────────────────────────────────
def _transcribe(audio_data) -> str | None:
    """
    Transcribe a raw NumPy array using the Whisper model.
    Returns the lowercase transcript string, or None on failure.
    """
    try:
        model = _load_whisper()
        result = model.transcribe(
            audio_data,
            language="en",           # force English — faster than auto-detect
            fp16=False,              # CPU-only: fp16 is not supported
            verbose=False,
            temperature=0,           # greedy decoding — most deterministic
            condition_on_previous_text=False, # reduce hallucination
            no_speech_threshold=0.6,          # better silence rejection
        )
        text = result.get("text", "").strip().lower()
        
        # Filter common Whisper hallucinations on empty/noisy audio
        hallucinations = [
            "thank you.", "thank you", "thanks.", "thanks", "thanks for watching.", 
            "thanks for watching", "you.", "you", "subscribe.", "please subscribe.",
            "i'm going to go back to the"
        ]
        
        if text in hallucinations or text.startswith("i'm going to go back to the"):
            text = ""
            
        if text:
            print(f"[Mantra] Heard: {text}")
        return text if text else None
    except Exception as e:
        logger.error("[input] Whisper transcription failed: %s", e)
        return None


# ── Wake word detection ───────────────────────────────────────────────────────
def is_wake_word(text: str) -> bool:
    """
    Check if the transcribed text contains a wake word.
    Uses rapidfuzz fuzzy matching — handles noise, accents, and Whisper mishearings.

    Examples that return True:
        "hey mantra open chrome"
        "a mantra"   (Whisper mishearing of "hey mantra")
        "wake up mantra"
        "hi mantra"
    """
    if not text:
        return False
    text_lower = text.lower().strip()
    try:
        from rapidfuzz import fuzz, process as fuzz_process
        # Check each wake word for a fuzzy match
        for wake_word in WAKE_WORDS:
            # Partial ratio: wake word must appear as a subsequence in the text
            score = fuzz.partial_ratio(wake_word, text_lower)
            if score >= WAKE_WORD_FUZZY_THRESHOLD:
                return True
        return False
    except ImportError:
        # Fallback to exact substring matching if rapidfuzz is missing
        return any(ww in text_lower for ww in WAKE_WORDS)


def extract_command_from_wake(text: str) -> str:
    """
    Remove the wake word from the transcript at its actual boundary.
    Returns whatever the user said after the wake word, or the normalized text
    if no wake word was present.

    Example:
        extract_command_from_wake("hey mantra open chrome") → "open chrome"
    """
    if not text or not text.strip():
        return ""

    text_lower = " ".join(text.lower().split())
    wake_sorted = sorted(WAKE_WORDS, key=len, reverse=True)

    # Pass 1: Exact word-boundary match across all wake words (longest-first)
    for wake_word in wake_sorted:
        pattern = re.compile(
            r"(?:^|\s)" + re.escape(wake_word) + r"(?:[\s,.:;!?-]+|$)"
        )
        match = pattern.search(text_lower)
        if match:
            return text_lower[match.end():].lstrip(" ,.:;!?-").strip()

    # Pass 2: Fuzzy alignment fallback for misheard wake words
    try:
        from rapidfuzz import fuzz

        best_score = 0.0
        best_end = -1
        for wake_word in wake_sorted:
            search_window = text_lower[: len(wake_word) + 12]
            alignment = fuzz.partial_ratio_alignment(wake_word, search_window)
            if alignment is not None and alignment.score >= WAKE_WORD_FUZZY_THRESHOLD:
                if alignment.score > best_score:
                    best_score = alignment.score
                    best_end = alignment.dest_end

        if best_end >= 0:
            while best_end < len(text_lower) and text_lower[best_end].isalnum():
                best_end += 1
            return text_lower[best_end:].lstrip(" ,.:;!?-").strip()
    except ImportError:
        pass

    return text_lower


# ── Public API ────────────────────────────────────────────────────────────────
def get_voice_command(duration: int = RECORD_SECONDS, stop_event: threading.Event | None = None) -> str | None:
    """
    Record audio and return the transcribed text (offline via Whisper).
    Returns a lowercase string or None if nothing was heard or cancelled.

    This is a DROP-IN REPLACEMENT for the V1 get_voice_command().
    The return type is the same: a string or None.
    """
    if stop_event is not None and stop_event.is_set():
        return None
    audio_data = _record_audio(duration, stop_event=stop_event)
    if audio_data is None or (stop_event is not None and stop_event.is_set()):
        return None
    return _transcribe(audio_data)


def get_text_command() -> str:
    """
    Read a command from stdin (unchanged from V1).
    """
    try:
        command = input("You: ")
        return command.lower().strip()
    except (KeyboardInterrupt, EOFError):
        return ""


def get_user_command(mode: str = "text") -> str | None:
    """
    Unified entry point — returns a text command regardless of input mode.
    mode = 'text'  → reads from keyboard
    mode = 'voice' → records from microphone via Whisper
    """
    if mode == "voice":
        return get_voice_command()
    return get_text_command()


def preload_model() -> None:
    """
    Preload the Whisper model in a background thread at startup.
    This avoids the first-command delay of 3-5 seconds.
    Call this from main.py during the startup banner display.
    """
    def _load():
        try:
            _load_whisper()
            print("[Mantra] Voice engine ready.")
        except Exception as e:
            logger.warning("[input] Whisper preload failed: %s", e)

    t = threading.Thread(target=_load, daemon=True, name="Whisper-Preloader")
    t.start()
