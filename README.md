# VoiceDJ

A Windows push-to-talk companion and Discord bot prototype for voice-triggered control of an existing Jockie Music bot.

## Current scope

- Hold **F8** to record from the Windows microphone; release to finish.
- Transcribe locally with `faster-whisper`.
- Recognize a small allow-listed set of commands: play, pause, and skip.
- Send the resulting Jockie-style prefix command from the VoiceDJ bot to a configured Discord text channel.

## Important Jockie limitation

This prototype sends the command as the **VoiceDJ bot account**, not as your personal Discord account. Jockie may ignore commands authored by another bot; its public documentation does not guarantee bot-to-bot command support. The send step is an integration test, not a promised working control path. Do not use a self-bot or automate a user account to work around this.

If Jockie ignores the message, we will need a supported Jockie integration/API or a different music playback arrangement. The voice capture and transcription parts remain reusable.

## Requirements

- Windows 10/11
- Python 3.11 recommended
- A Discord application/bot created in the Discord Developer Portal
- A microphone
- Jockie already added to your Discord server

## Setup

1. Clone this repository and open PowerShell in the project folder.
2. Create and activate a virtual environment:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in the bot token, target text-channel ID, Jockie prefix, and a long random local API key.
4. Invite the VoiceDJ bot to your server with **View Channels** and **Send Messages** permissions in the channel where Jockie commands are normally used.
5. Start the Discord bridge in one PowerShell window:

   ```powershell
   python -m discord_bot.bot
   ```

6. Start the Windows companion in another:

   ```powershell
   python -m desktop.main
   ```

7. Hold **F8**, say a short command such as “play Believer by Imagine Dragons”, then release **F8**.

The first run downloads the Whisper model. The default `base.en` model runs on CPU with int8 quantization to keep setup simple; GPU acceleration can be configured later.

## Run the command-parser tests

```powershell
python -m unittest discover -s tests -v
```

## Configuration

See `.env.example`. The local bridge listens only on `127.0.0.1` and requires the configured API key.

## Safety and privacy

- Audio is recorded only while F8 is held and is processed locally by Whisper.
- This prototype does not save recordings to disk.
- Do not commit `.env` or share your Discord bot token.
- Only recognized allow-listed commands are forwarded. The bot never executes arbitrary speech as a Discord message.
- Review the recognized transcript in the console before relying on it in a live server.