# PRIMIUM — Safe Render File Bot

This deployment is a **safe storage-only replacement** for the uploaded PRIMIUM.py.
It accepts `.py`, `.js`, and `.zip` files and stores them per Telegram user. It does
not execute uploaded code, extract archives, or install user-supplied packages.

## Why this is not the original runner
The supplied PRIMIUM.py runs user-uploaded Python/Node scripts with `subprocess`
and installs packages into the same host environment. That gives uploaded users
code execution on the bot's host and can expose the bot token, files, and service.
This version deliberately removes those capabilities.

## GitHub + Render setup

1. Revoke the Telegram bot token that was hardcoded in the old PRIMIUM.py using
   @BotFather (`/revoke`), then generate a fresh token.
2. Create a GitHub repository and upload these files to its root:
   `main.py`, `requirements.txt`, `render.yaml`, `.gitignore`, `.env.example`, `README.md`.
3. In Render, choose **New + → Blueprint**, connect the GitHub repository, and deploy.
4. In the Render service Environment settings, set:
   - `BOT_TOKEN`: the NEW token from BotFather
   - `OWNER_ID`: your numeric Telegram user ID
5. Deploy/redeploy and inspect the logs. Open the service URL; `/health` should return
   `{"status":"healthy"}`.
6. Open your Telegram bot and send `/start`.

## Important Render limitations

- Free web services can spin down when idle; they are not guaranteed 24/7 workers.
- The local filesystem of a free Render service is ephemeral. Uploaded files may
  disappear after redeploy/restart. Use a persistent disk or external object storage
  for durable file storage; persistent disks may require a paid plan.
- Do not commit `.env` or bot tokens to GitHub.
- This project does not provide an unrestricted public code-execution service.
