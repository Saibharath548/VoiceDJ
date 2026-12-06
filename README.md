# VoiceDJ

A Windows push-to-talk companion and Discord bot for voice-controlled music playback in a Discord voice channel.

## What it does

- Hold **F8** to record from the Windows microphone; release to finish.
- Transcribe speech locally with `faster-whisper`.
- Recognize allow-listed commands: **play**, **pause**, **resume**, **skip**, and **stop**.
- Search YouTube Music through Lavalink and play audio directly as the VoiceDJ bot.
- Queue additional songs while one is playing.

VoiceDJ no longer sends Jockie commands. Jockie is not required.

## Requirements

- Windows 10/11
- Python 3.11 or newer
- Java 17 or newer
- A Discord application/bot created in the Discord Developer Portal
- A microphone
- A Discord server where the bot can **View Channels**, **Connect**, and **Speak**

## Setup

1. Clone this repository and open PowerShell in the project folder.
2. Create and activate a virtual environment:

   ```powershell
   py -3.12 -m venv .venv
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env`. Fill in your Discord bot token and a long random `LOCAL_API_KEY`.
4. Download the latest stable `Lavalink.jar` from the official [Lavalink releases](https://github.com/lavalink-devs/Lavalink/releases).
5. Create a folder named `lavalink` in the project root. Put `Lavalink.jar` inside it.
6. Copy `lavalink/application.yml.example` to `lavalink/application.yml`. Change its `lavalink.server.password` to a long random local password. Put the exact same value in `.env` as `LAVALINK_PASSWORD`. Keep the address set to `127.0.0.1`.
7. Invite the VoiceDJ bot with **View Channels**, **Connect**, and **Speak** permissions for the voice channels you will use. It also needs access to the server; no message-reading or message-content privileged intent is required.
8. Start Lavalink in the first PowerShell window:

   ```powershell
   cd .\lavalink
   java -jar .\Lavalink.jar
   ```

   Wait until Lavalink reports that the server has started and the YouTube plugin has loaded.

9. In a second PowerShell window, activate the same virtual environment and start the Discord bot:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   ..\.venv\Scripts\Activate.ps1
   cd ..
   python -m discord_bot.bot
   ```

10. Join a voice channel in your Discord server. Start the desktop companion in a third PowerShell window:

   ```powershell
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   python -m desktop.main
   ```

11. Hold **F8**, say a command, then release **F8**. Examples:
    - “Play Believer by Imagine Dragons”
    - “Pause”
    - “Resume”
    - “Skip”
    - “Stop”

The bot automatically joins the only voice channel in which non-bot members are present. If more than one voice channel is occupied, leave only your intended channel occupied and retry.

The first run downloads the Whisper model. The default `base.en` model runs on CPU with int8 quantization.

## Tests

Run the command parser tests:

```powershell
python -m unittest discover -s tests -v
```

## Notes

- Lavalink and the local bridge are configured to listen only on localhost.
- YouTube may occasionally restrict automated playback or search. The YouTube plugin's behaviour can change as YouTube changes its services; a successful Lavalink connection does not guarantee every video is playable.
- If YouTube rejects a track, try another track or URL before changing plugin authentication settings.
- Audio is recorded only while F8 is held, processed locally, and not written to a recording file.
- Do not commit `.env` or share your Discord bot token.
