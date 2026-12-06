import logging
import threading

import keyboard
import numpy as np
import requests
import sounddevice as sd
from faster_whisper import WhisperModel

from shared.commands import transcript_to_command
from shared.config import (
    BRIDGE_HOST,
    BRIDGE_PORT,
    JOCKIE_PREFIX,
    LOCAL_API_KEY,
    WHISPER_MODEL,
)

SAMPLE_RATE = 16_000
CHANNELS = 1
HOTKEY = "F8"
BRIDGE_URL = f"http://{BRIDGE_HOST}:{BRIDGE_PORT}/command"

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("voicedj.desktop")

recording_lock = threading.Lock()
audio_chunks: list[np.ndarray] = []
is_recording = False
audio_stream: sd.InputStream | None = None
model: WhisperModel | None = None


def audio_callback(indata, frames, callback_time, status) -> None:
    if status:
        log.warning("Microphone status: %s", status)
    with recording_lock:
        if is_recording:
            audio_chunks.append(indata.copy())


def start_recording() -> None:
    global is_recording, audio_stream, audio_chunks

    with recording_lock:
        if is_recording:
            return
        audio_chunks = []
        is_recording = True

    try:
        audio_stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype="float32",
            callback=audio_callback,
        )
        audio_stream.start()
        print("\n[LISTENING] Speak now; release F8 to finish.")
    except Exception:
        with recording_lock:
            is_recording = False
        audio_stream = None
        log.exception("Could not start microphone recording. Check Windows microphone permissions and input device.")


def stop_recording() -> None:
    global is_recording, audio_stream, audio_chunks

    with recording_lock:
        if not is_recording:
            return
        is_recording = False

    stream = audio_stream
    audio_stream = None
    if stream is not None:
        try:
            stream.stop()
            stream.close()
        except Exception:
            log.exception("Error while closing microphone stream")

    with recording_lock:
        chunks = list(audio_chunks)
        audio_chunks = []

    if not chunks:
        print("[WARNING] No audio captured.")
        return

    audio = np.concatenate(chunks, axis=0).reshape(-1)
    if audio.size < SAMPLE_RATE // 4:
        print("[WARNING] Recording was too short; try speaking for longer.")
        return

    process_audio(audio)


def get_model() -> WhisperModel:
    global model
    if model is None:
        print(f"[SETUP] Loading local Whisper model: {WHISPER_MODEL}")
        model = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    return model


def process_audio(audio: np.ndarray) -> None:
    print("[TRANSCRIBING] Processing locally...")
    try:
        segments, info = get_model().transcribe(
            audio,
            language="en",
            vad_filter=True,
            beam_size=1,
        )
        transcript = " ".join(segment.text.strip() for segment in segments).strip()
    except Exception:
        log.exception("Speech recognition failed")
        return

    if not transcript:
        print("[NO SPEECH] Try again.")
        return

    print(f'[HEARD] "{transcript}"')
    command = transcript_to_command(transcript, JOCKIE_PREFIX)
    if command is None:
        print("[IGNORED] I only understand play, pause, and skip commands right now.")
        return

    print(f"[COMMAND] {command}")
    try:
        response = requests.post(
            BRIDGE_URL,
            json={"command": command},
            headers={"X-VoiceDJ-Key": LOCAL_API_KEY},
            timeout=8,
        )
        data = response.json()
        if response.ok and data.get("ok"):
            print("[SENT] VoiceDJ posted the command to Discord.")
            print("[NOTE] Check whether Jockie actually responds; bot-to-bot commands may be ignored.")
        else:
            print(f"[ERROR] Discord bridge: {data.get('error', response.status_code)}")
    except requests.RequestException:
        print("[ERROR] Could not reach the VoiceDJ Discord bridge. Is discord_bot.bot running?")


def main() -> None:
    print("================================")
    print("          VOICE DJ")
    print("================================")
    print(f"Hold {HOTKEY} to speak; release it to send.")
    print("Press ESC to exit.")
    print("Audio is processed locally and is not written to a recording file.")

    try:
        keyboard.on_press_key(HOTKEY, lambda event: start_recording())
        keyboard.on_release_key(HOTKEY, lambda event: stop_recording())
        keyboard.wait("esc")
    except KeyboardInterrupt:
        pass
    finally:
        stop_recording()
        keyboard.unhook_all()
        print("\nVoiceDJ desktop companion stopped.")


if __name__ == "__main__":
    main()
