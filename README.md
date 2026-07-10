# Ask Ops — Slack Agent for Organizations

**Ask Ops** is a Slack agent that answers team questions about open tickets
by combining a live ticket tracker with real-time Slack conversation
context — built for the Slack Agent Builder Challenge.

## What it does

Mention `@AskOps` with any question about your team's work, and it will:
1. Read the current ticket data (status, assignee, priority, idle time)
2. Search recent messages in the channel for relevant context
3. Use an LLM (Groq's Llama 3.3 70B) to answer naturally, grounded only in
   real data — and say so honestly if something isn't covered

## Demo

**Q: "What's the status of the dark mode ticket?"**

![Dark mode ticket demo](screenshots/demo-dark-mode-question.png)

**Q: "What does Priya have assigned?"**

![Priya assignment demo](screenshots/demo-priya-question.png)

## Tech stack

| Layer | Technology |
|---|---|
| Slack connection | Slack Bolt SDK (Socket Mode) |
| AI / reasoning | Groq API (Llama 3.3 70B) |
| Live context | Slack `conversations.history` (RTS-style real-time search pattern) |
| Data | Mock ticket database (JSON) — designed to swap in a real tracker (Jira/Linear) via the same interface |

---

## Setup Guide

A quick note before you start: this version uses **Socket Mode** instead of
ngrok. It's simpler for beginners — no public URL needed, no tunneling.
Your laptop connects directly out to Slack.

## Files in this folder

- `app.py` - the bot itself
- `tickets.json` - your mock ticket database (edit this to change the demo data)
- `requirements.txt` - list of Python packages needed
- `.env.example` - template for your secret keys (rename to `.env` and fill in)
- `screenshots/` - demo proof of the bot working

## Step 1: Create your Slack app

1. Go to https://api.slack.com/apps -> "Create New App" -> "From scratch"
2. Name it "AskOps", choose your sandbox workspace

## Step 2: Turn on Socket Mode

1. In the left sidebar, click **Socket Mode** -> toggle it ON
2. It will ask you to create an **App-Level Token** — name it anything (e.g. "socket-token")
   - Add the scope `connections:write`
   - Click "Generate" and copy the token (starts with `xapp-`)
   - This goes in your `.env` as `SLACK_APP_TOKEN`

## Step 3: Add Bot Token Scopes

1. Go to **OAuth & Permissions** in the sidebar
2. Under "Scopes" -> "Bot Token Scopes", add:
   - `chat:write`
   - `app_mentions:read`
3. Scroll up, click **Install to Workspace**, approve it
4. Copy the **Bot User OAuth Token** (starts with `xoxb-`) -> goes in `.env` as `SLACK_BOT_TOKEN`

## Step 4: Subscribe to the mention event

1. Go to **Event Subscriptions** in the sidebar -> toggle ON
2. Under "Subscribe to bot events", add: `app_mention`
3. Save changes (you may need to reinstall the app — Slack will prompt you)

## Step 5: Get your free Groq API key

1. Go to https://console.groq.com -> API Keys -> Create Key
2. Copy it -> goes in `.env` as `GROQ_API_KEY`

## Step 6: Fill in your .env file

1. Rename `.env.example` to `.env`
2. Paste in your three keys so it looks like:
```
SLACK_BOT_TOKEN=xoxb-...
SLACK_APP_TOKEN=xapp-...
GROQ_API_KEY=gsk_...
```

## Step 7: Install packages

In your terminal, inside this folder, with your virtual environment activated:
```
pip install -r requirements.txt
```

## Step 8: Run the bot

```
python app.py
```

You should see: `Starting Ask Ops bot...`

## Step 9: Invite the bot to a channel and test it

1. In Slack, go to any channel in your sandbox
2. Type `/invite @AskOps`
3. Type: `@AskOps any high priority blockers?`
4. The bot should reply within a few seconds

## Customizing your demo

Edit `tickets.json` to change what data the bot has access to. Make one
ticket look "urgent" (high priority, high days_idle) so your demo has a
clear, dramatic answer to point to.

## Troubleshooting

- **Bot doesn't respond**: make sure `python app.py` is still running in your terminal
- **"Not authed" error**: double check your tokens in `.env` are correct and have no extra spaces
- **Bot not in channel**: you must `/invite @AskOps` before it can see messages there
