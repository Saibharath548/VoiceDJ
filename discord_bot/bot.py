import asyncio
import hmac
import logging
import re

import discord
from aiohttp import web

from shared.commands import is_allowed_jockie_command
from shared.config import (
    BRIDGE_HOST,
    BRIDGE_PORT,
    DISCORD_BOT_TOKEN,
    DISCORD_COMMAND_CHANNEL_ID,
    JOCKIE_PREFIX,
    LOCAL_API_KEY,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("voicedj")


class VoiceDJClient(discord.Client):
    def __init__(self) -> None:
        intents = discord.Intents.none()
        intents.guilds = True
        super().__init__(intents=intents)
        self.web_runner: web.AppRunner | None = None

    async def setup_hook(self) -> None:
        app = web.Application(client_max_size=8 * 1024)
        app.router.add_post("/command", self.handle_command)
        self.web_runner = web.AppRunner(app)
        await self.web_runner.setup()
        site = web.TCPSite(self.web_runner, BRIDGE_HOST, BRIDGE_PORT)
        await site.start()
        log.info("Local command bridge listening on http://%s:%s", BRIDGE_HOST, BRIDGE_PORT)

    async def on_ready(self) -> None:
        log.info("Logged in as %s. Target channel ID: %s", self.user, DISCORD_COMMAND_CHANNEL_ID)

    async def handle_command(self, request: web.Request) -> web.Response:
        supplied_key = request.headers.get("X-VoiceDJ-Key", "")
        if not hmac.compare_digest(supplied_key, LOCAL_API_KEY):
            return web.json_response({"ok": False, "error": "Unauthorized"}, status=401)

        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"ok": False, "error": "Invalid JSON"}, status=400)

        command = payload.get("command", "") if isinstance(payload, dict) else ""
        if not isinstance(command, str) or not is_allowed_jockie_command(command, JOCKIE_PREFIX):
            return web.json_response({"ok": False, "error": "Command is not allow-listed"}, status=400)

        channel = self.get_channel(DISCORD_COMMAND_CHANNEL_ID)
        if channel is None:
            try:
                channel = await self.fetch_channel(DISCORD_COMMAND_CHANNEL_ID)
            except discord.DiscordException:
                log.exception("Could not access configured command channel")
                return web.json_response({"ok": False, "error": "Cannot access configured Discord channel"}, status=502)

        if not hasattr(channel, "send"):
            return web.json_response({"ok": False, "error": "Configured ID is not a message channel"}, status=400)

        try:
            # This is sent by the VoiceDJ bot account. Jockie may ignore bot-authored
            # commands; public documentation does not promise bot-to-bot support.
            await channel.send(command, allowed_mentions=discord.AllowedMentions.none())
        except discord.DiscordException:
            log.exception("Discord rejected the command message")
            return web.json_response({"ok": False, "error": "Discord rejected the message"}, status=502)

        log.info("Sent allow-listed command to Discord: %s", command)
        return web.json_response({
            "ok": True,
            "sent": command,
            "note": "Sent as VoiceDJ bot; Jockie response is not guaranteed."
        })

    async def close(self) -> None:
        if self.web_runner is not None:
            await self.web_runner.cleanup()
        await super().close()


def main() -> None:
    client = VoiceDJClient()
    client.run(DISCORD_BOT_TOKEN, log_handler=None)


if __name__ == "__main__":
    main()
