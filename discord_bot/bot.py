import hmac
import logging

import discord
import wavelink
from aiohttp import web

from shared.commands import is_allowed_playback_request
from shared.config import (
    BRIDGE_HOST,
    BRIDGE_PORT,
    DISCORD_BOT_TOKEN,
    LAVALINK_PASSWORD,
    LAVALINK_URI,
    LOCAL_API_KEY,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("voicedj")


class VoiceDJClient(discord.Client):
    def __init__(self) -> None:
        intents = discord.Intents.none()
        intents.guilds = True
        intents.voice_states = True
        super().__init__(intents=intents)
        self.web_runner: web.AppRunner | None = None

    async def setup_hook(self) -> None:
        node = wavelink.Node(uri=LAVALINK_URI, password=LAVALINK_PASSWORD)
        await wavelink.Pool.connect(nodes=[node], client=self)
        log.info("Connected to Lavalink at %s", LAVALINK_URI)

        app = web.Application(client_max_size=8 * 1024)
        app.router.add_post("/command", self.handle_command)
        self.web_runner = web.AppRunner(app)
        await self.web_runner.setup()
        site = web.TCPSite(self.web_runner, BRIDGE_HOST, BRIDGE_PORT)
        await site.start()
        log.info("Local command bridge listening on http://%s:%s", BRIDGE_HOST, BRIDGE_PORT)

    async def on_ready(self) -> None:
        log.info("Logged in as %s. Join a voice channel, then hold F8 to speak.", self.user)

    async def on_wavelink_node_ready(self, payload: wavelink.NodeReadyEventPayload) -> None:
        log.info("Lavalink node is ready: %s", payload.node.identifier)

    async def on_wavelink_track_end(self, payload: wavelink.TrackEndEventPayload) -> None:
        player = payload.player
        if player is None or payload.reason not in {"finished", "stopped"}:
            return
        if player.queue:
            try:
                next_track = player.queue.get()
                await player.play(next_track)
                log.info("Now playing next queued track: %s", next_track.title)
            except wavelink.QueueEmpty:
                pass
            except Exception:
                log.exception("Could not start the next queued track")

    def find_active_voice_channel(self) -> discord.VoiceChannel | discord.StageChannel | None:
        occupied = []
        for guild in self.guilds:
            for channel in guild.voice_channels:
                if any(not member.bot for member in channel.members):
                    occupied.append(channel)

        if len(occupied) == 1:
            return occupied[0]
        return None

    async def get_player(self) -> wavelink.Player:
        channel = self.find_active_voice_channel()
        if channel is None:
            raise RuntimeError(
                "I couldn't identify one active voice channel. Join a voice channel by yourself "
                "or make sure only one voice channel is occupied."
            )

        existing = channel.guild.voice_client
        if isinstance(existing, wavelink.Player):
            if existing.channel != channel:
                await existing.move_to(channel)
            return existing
        if existing is not None:
            raise RuntimeError("Another voice connection is already active in that server.")

        return await channel.connect(cls=wavelink.Player, self_deaf=True)

    async def handle_command(self, request: web.Request) -> web.Response:
        supplied_key = request.headers.get("X-VoiceDJ-Key", "")
        if not hmac.compare_digest(supplied_key, LOCAL_API_KEY):
            return web.json_response({"ok": False, "error": "Unauthorized"}, status=401)

        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

        if not is_allowed_playback_request(payload):
            return web.json_response({"ok": False, "error": "Unsupported playback request"}, status=400)

        action = payload["action"]
        try:
            if action == "play":
                player = await self.get_player()
                results = await wavelink.Playable.search(
                    payload["query"],
                    source=wavelink.TrackSource.YouTubeMusic,
                )
                if not results:
                    return web.json_response({"ok": False, "error": "No matching YouTube track found."}, status=404)

                track = results[0]
                if player.current is None:
                    await player.play(track)
                    message = f"Playing: {track.title}"
                else:
                    await player.queue.put_wait(track)
                    message = f"Added to queue: {track.title}"
                log.info("%s", message)
                return web.json_response({"ok": True, "message": message})

            player = self.find_existing_player()
            if player is None:
                return web.json_response({"ok": False, "error": "I'm not connected to a voice channel yet."}, status=409)

            if action == "pause":
                if player.current is None:
                    return web.json_response({"ok": False, "error": "Nothing is playing."}, status=409)
                await player.pause(True)
                message = "Paused."
            elif action == "resume":
                if player.current is None:
                    return web.json_response({"ok": False, "error": "Nothing is loaded to resume."}, status=409)
                await player.pause(False)
                message = "Resumed."
            elif action == "skip":
                if player.current is None:
                    return web.json_response({"ok": False, "error": "Nothing is playing."}, status=409)
                await player.skip()
                message = "Skipped."
            elif action == "stop":
                player.queue.clear()
                await player.stop()
                message = "Stopped and cleared the queue."
            else:
                return web.json_response({"ok": False, "error": "Unsupported action."}, status=400)

            log.info("%s", message)
            return web.json_response({"ok": True, "message": message})

        except (discord.Forbidden, discord.HTTPException):
            log.exception("Discord voice connection or playback permission failed")
            return web.json_response({
                "ok": False,
                "error": "Discord denied voice access. Give VoiceDJ Connect and Speak permissions.",
            }, status=403)
        except (wavelink.WavelinkException, RuntimeError) as exc:
            log.warning("Playback request failed: %s", exc)
            return web.json_response({"ok": False, "error": str(exc)}, status=502)
        except Exception:
            log.exception("Unexpected playback error")
            return web.json_response({"ok": False, "error": "Playback failed; check the VoiceDJ terminal."}, status=500)

    def find_existing_player(self) -> wavelink.Player | None:
        for guild in self.guilds:
            player = guild.voice_client
            if isinstance(player, wavelink.Player):
                return player
        return None

    async def close(self) -> None:
        if self.web_runner is not None:
            await self.web_runner.cleanup()
        try:
            await wavelink.Pool.close()
        finally:
            await super().close()


def main() -> None:
    client = VoiceDJClient()
    client.run(DISCORD_BOT_TOKEN, log_handler=None)


if __name__ == "__main__":
    main()
