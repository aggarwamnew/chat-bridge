# 🌉 Chat Bridge

A lightweight, self-hosted AI chat interface powered by Google Gemini — with **local memory injection** from your filesystem.

Chat Bridge reads your local knowledge base, project files, and session artifacts, then injects them as context into every Gemini API call. The result: a personal AI assistant that *actually knows your stuff*, accessible from any device via ngrok.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-black?logo=flask)
![Gemini](https://img.shields.io/badge/Google_Gemini-2.5_Flash-4285F4?logo=google&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

---

## ✨ Features

- **🧠 Local Memory Injection** — Reads knowledge items, brain artifacts, and project files from disk and injects them into every prompt
- **💬 Conversational Context** — Maintains rolling chat history (last 20 messages) for natural multi-turn conversations
- **🔒 Password Auth** — Simple password gate for secure access over public tunnels
- **🌐 Remote Access** — One-command ngrok tunnel to chat from your phone, tablet, or any browser
- **🎨 Dark Mode UI** — Sleek, responsive chat interface with typing indicators and smooth animations
- **⚡ Zero Dependencies on IDE** — Fully autonomous; no polling, no extensions, just `python3 server.py`

## 🏗️ Architecture

```
┌──────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Browser / Phone │────▶│  Flask Server    │────▶│  Gemini API     │
│   (chat.html)     │◀────│  (server.py)     │◀────│  (2.5 Flash)    │
└──────────────────┘     └────────┬─────────┘     └─────────────────┘
                                  │
                         ┌────────▼─────────┐
                         │  Local Filesystem │
                         │  ┌─ knowledge/   │
                         │  ├─ brain/       │
                         │  └─ projects/    │
                         └──────────────────┘
```

The server builds a rich system prompt by scanning your local filesystem:

| Source | What it reads | Configured by |
|---|---|---|
| Knowledge items | Metadata + artifacts (`.md`, `.txt`, `.json`) | `BRAIN_DIR` env var |
| Session artifacts | Current brain/session `.md` files | `BRAIN_DIR` env var |
| Project files | `.md` files in the project directory | `PROJECT_DIR` env var |

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/aggarwamnew/chat-bridge.git
cd chat-bridge
pip install flask google-genai python-dotenv
```

### 2. Configure

Create a `.env` file:

```env
# Required: Get a free key at https://aistudio.google.com/apikey
GOOGLE_API_KEY=your-api-key-here

# Optional: Password for the chat page (recommended for ngrok)
CHAT_PASSWORD=your-password

# Optional: Custom paths for memory injection
# BRAIN_DIR=~/.gemini/antigravity
# PROJECT_DIR=/path/to/your/project

# Optional: Ngrok auth token for remote access
# NGROK_AUTHTOKEN=your-token
```

### 3. Personalise (Optional)

Create a `system_prompt.txt` to give the AI a custom persona:

```text
You are a helpful assistant for Acme Corp. You know our tech stack
includes React, Node.js, and PostgreSQL. Be concise and technical.
```

If no file is found, it falls back to a generic assistant prompt.

### 4. Run

```bash
python3 server.py
```

Open [http://localhost:5051](http://localhost:5051) in your browser.

### 5. Remote Access (Optional)

```bash
ngrok http 5051
```

Share the generated URL — anyone with the password can chat with your AI.

## 📂 Project Structure

```
chat-bridge/
├── server.py            # Flask server — calls Gemini with local memory injection
├── chat.html            # Frontend — dark-mode chat UI with auth
├── system_prompt.txt    # Your custom persona (gitignored)
├── .env                 # Config: API keys, password, paths (gitignored)
└── .gitignore
```

## 🔧 Configuration

| Variable | Default | Description |
|---|---|---|
| `GOOGLE_API_KEY` | — | Your Gemini API key (required) |
| `CHAT_PASSWORD` | — | Password for the chat page (optional) |
| `BRAIN_DIR` | `~/.gemini/antigravity` | Root directory for knowledge items and brain artifacts |
| `PROJECT_DIR` | Server directory | Directory to scan for `.md` project context files |
| `SYSTEM_PROMPT` | Generic assistant | Inline system prompt (alternative to `system_prompt.txt`) |

## 🧠 How Memory Injection Works

On every message, the server:

1. **Scans `BRAIN_DIR/knowledge/`** — reads `metadata.json` and artifact files from each knowledge item folder
2. **Scans `BRAIN_DIR/brain/`** — reads `.md` session artifacts
3. **Scans `PROJECT_DIR/`** — reads `.md` files in your project root
4. **Loads `system_prompt.txt`** — your custom persona/instructions

All of this is concatenated into a system prompt and sent with each Gemini API call, giving the AI rich context about you and your work — without fine-tuning or embeddings.

Each artifact is capped at 2-3KB to stay within token limits.

## 📄 License

MIT — do whatever you want with it.

---

Built with ☕ and [Gemini](https://ai.google.dev/)
