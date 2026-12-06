import re

PLAY_PATTERNS = (
    re.compile(r"^\s*play\s+(.+?)\s*[.!?]*\s*$", re.IGNORECASE),
    re.compile(r"^\s*(?:put on|queue)\s+(.+?)\s*[.!?]*\s*$", re.IGNORECASE),
)
PAUSE_PATTERN = re.compile(r"^\s*pause(?:\s+the\s+music)?\s*[.!?]*\s*$", re.IGNORECASE)
RESUME_PATTERN = re.compile(r"^\s*(?:resume|continue|unpause)(?:\s+the\s+music)?\s*[.!?]*\s*$", re.IGNORECASE)
SKIP_PATTERN = re.compile(r"^\s*(?:skip|skip this song|next song|play the next song)\s*[.!?]*\s*$", re.IGNORECASE)
STOP_PATTERN = re.compile(r"^\s*(?:stop|stop the music)\s*[.!?]*\s*$", re.IGNORECASE)


def transcript_to_command(transcript: str) -> dict[str, str] | None:
    """Convert speech into a small, allow-listed playback action."""
    text = " ".join(transcript.strip().split())
    if not text:
        return None

    for pattern in PLAY_PATTERNS:
        match = pattern.fullmatch(text)
        if match:
            query = re.sub(r"\s+", " ", match.group(1)).strip(" .!?")
            if not query or len(query) > 160:
                return None
            query = query.replace("@", "")
            return {"action": "play", "query": query}

    if PAUSE_PATTERN.fullmatch(text):
        return {"action": "pause"}
    if RESUME_PATTERN.fullmatch(text):
        return {"action": "resume"}
    if SKIP_PATTERN.fullmatch(text):
        return {"action": "skip"}
    if STOP_PATTERN.fullmatch(text):
        return {"action": "stop"}
    return None


def is_allowed_playback_request(payload: object) -> bool:
    if not isinstance(payload, dict):
        return False

    action = payload.get("action")
    if action in {"pause", "resume", "skip", "stop"}:
        return set(payload) == {"action"}

    if action == "play":
        query = payload.get("query")
        return (
            set(payload) == {"action", "query"}
            and isinstance(query, str)
            and 1 <= len(query.strip()) <= 160
            and "\r" not in query
            and "\n" not in query
        )

    return False
