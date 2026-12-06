import re

PLAY_PATTERNS = (
    re.compile(r"^\s*play\s+(.+?)\s*[.!?]*\s*$", re.IGNORECASE),
    re.compile(r"^\s*(?:put on|queue)\s+(.+?)\s*[.!?]*\s*$", re.IGNORECASE),
)
PAUSE_PATTERN = re.compile(r"^\s*(?:pause|pause the music)\s*[.!?]*\s*$", re.IGNORECASE)
SKIP_PATTERN = re.compile(r"^\s*(?:skip|skip this song|next song|play the next song)\s*[.!?]*\s*$", re.IGNORECASE)


def transcript_to_command(transcript: str, prefix: str) -> str | None:
    """Convert speech into one allow-listed Jockie prefix command."""
    text = " ".join(transcript.strip().split())
    if not text:
        return None

    for pattern in PLAY_PATTERNS:
        match = pattern.fullmatch(text)
        if match:
            query = match.group(1).strip()
            query = re.sub(r"\s+", " ", query)
            query = query.strip(" .!?")
            if not query or len(query) > 160:
                return None
            # Prevent accidental mass mentions or command injection.
            query = query.replace("@", "")
            return f"{prefix}play {query}"

    if PAUSE_PATTERN.fullmatch(text):
        return f"{prefix}pause"

    if SKIP_PATTERN.fullmatch(text):
        return f"{prefix}skip"

    return None


def is_allowed_jockie_command(command: str, prefix: str) -> bool:
    if not command.startswith(prefix):
        return False
    body = command[len(prefix):].strip()
    if body.lower() in {"pause", "skip"}:
        return True
    return bool(re.fullmatch(r"play\s+[^\r\n]{1,160}", body, flags=re.IGNORECASE))
