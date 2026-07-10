"""
Ask Ops - a simple Slack agent that answers questions about tickets
using Claude, grounded in a local JSON "database".

HOW IT WORKS:
1. Someone mentions the bot in Slack, e.g. "@AskOps any high priority blockers?"
2. The bot loads tickets.json (our mock database)
3. The bot sends the question + ticket data to Claude
4. Claude writes a plain-language answer
5. The bot posts that answer back in the Slack channel
"""

import os
import json
from dotenv import load_dotenv
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from openai import OpenAI

# Load secrets from .env file
load_dotenv()

SLACK_BOT_TOKEN = os.environ.get("SLACK_BOT_TOKEN")
SLACK_APP_TOKEN = os.environ.get("SLACK_APP_TOKEN")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

# Set up the Slack app and the Groq client (Groq uses the OpenAI SDK format)
slack_app = App(token=SLACK_BOT_TOKEN)
groq_client = OpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1",
)


def load_tickets():
    """Read our mock ticket database from tickets.json"""
    with open("tickets.json", "r") as f:
        return json.load(f)


STOPWORDS = {
    "the", "a", "an", "any", "is", "are", "was", "were", "in", "on", "at",
    "to", "for", "of", "and", "or", "what", "whats", "who", "which", "how",
    "there", "this", "that", "with", "has", "have", "do", "does", "askops",
    "please", "can", "you", "me", "us", "our", "we", "it", "its",
}


def extract_keywords(text):
    """
    Pull meaningful words out of a sentence, ignoring common filler words
    and the bot's own mention tag. Used to figure out what to search for
    in recent channel history, based on whatever was actually asked.
    """
    words = text.replace("<", " ").replace(">", " ").split()
    cleaned = []
    for w in words:
        w = w.strip(".,!?:;\"'").lower()
        if w and w not in STOPWORDS and not w.startswith("@") and len(w) > 2:
            cleaned.append(w)
    return cleaned


def search_recent_messages(client, channel_id, keywords, limit=100):
    """
    Look through recent messages in this channel for ones that mention
    any of the given keywords. This mimics what Slack's Real-Time Search
    API does (searching live conversation data), using the standard
    conversations.history method available to bot tokens.
    """
    try:
        result = client.conversations_history(channel=channel_id, limit=limit)
        messages = result.get("messages", [])
    except Exception as e:
        print(f"Could not fetch channel history: {e}")
        return []

    matches = []
    for msg in messages:
        text = msg.get("text", "")
        # Skip the bot's own messages
        if msg.get("bot_id"):
            continue
        if any(keyword in text.lower() for keyword in keywords):
            matches.append(text)

    return matches[:8]  # keep it reasonably short


def ask_claude(question, tickets, recent_messages=None):
    """
    Send the user's question + the current ticket data + any relevant
    recent Slack messages to Groq's Llama model, and get back a short,
    useful answer.
    """
    tickets_text = json.dumps(tickets, indent=2)

    context_block = ""
    if recent_messages:
        joined = "\n".join(f"- {m}" for m in recent_messages)
        context_block = f"""
Here are some recent relevant messages from this Slack channel:
{joined}
"""

    prompt = f"""You are "Ask Ops", a helpful assistant for a software team inside Slack.
You have access to the team's ticket tracker and recent channel conversation.

Here is the current list of tickets. Each has: id, title, status
(open/blocked/resolved), assignee, days_idle (how many days since it was
last touched), and priority (high/medium/low):

{tickets_text}
{context_block}
A team member just asked: "{question}"

Answer the question directly and accurately using the ticket data above,
and the recent Slack messages if relevant. The question could be about
anything: a specific ticket, a specific person, overall status, counts,
priorities, idle time, or something not covered by the data at all.

Rules:
- Only state facts that are actually in the ticket data or messages above.
- If the question asks about something the data doesn't cover, say so
  honestly instead of guessing.
- If a recent Slack message adds useful context, mention it naturally.
- Keep your answer short and natural, like a helpful coworker replying in
  Slack — usually 2-4 sentences, but a one-line answer is fine if that's
  all the question needs.
"""

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )

    return response.choices[0].message.content


@slack_app.event("app_mention")
def handle_mention(event, say, client):
    """
    This runs every time someone @-mentions the bot in Slack.
    Example: "@AskOps what is Sam working on?"
    """
    user_question = event["text"]
    channel_id = event["channel"]
    tickets = load_tickets()

    say("On it — checking the tickets and recent messages now... 🔍")

    # Build search keywords from BOTH the question itself and ticket data,
    # so the channel search adapts to whatever is actually being asked.
    keywords = set(extract_keywords(user_question))
    for t in tickets:
        keywords.update(extract_keywords(t["title"]))
        keywords.add(t["assignee"].lower())
        keywords.add(t["status"].lower())
        keywords.add(t["priority"].lower())

    recent_messages = search_recent_messages(client, channel_id, keywords)

    answer = ask_claude(user_question, tickets, recent_messages)
    say(answer)


if __name__ == "__main__":
    print("Starting Ask Ops bot...")
    handler = SocketModeHandler(slack_app, SLACK_APP_TOKEN)
    handler.start()