"""
Chat Bridge — Autonomous AI Chat with Local Memory
Calls Gemini API directly with local memory injection.
No IDE polling needed — fully standalone.
"""
from flask import Flask, request, jsonify, send_file
from google import genai
from dotenv import load_dotenv
import json
import os
import glob

# Load .env file
load_dotenv()

app = Flask(__name__)

# ─── Config ───
BRAIN_DIR = os.environ.get('BRAIN_DIR', os.path.expanduser("~/.gemini/antigravity"))
KNOWLEDGE_DIR = os.path.join(BRAIN_DIR, "knowledge")
CURRENT_BRAIN = os.path.join(BRAIN_DIR, "brain")
PROJECT_DIR = os.environ.get('PROJECT_DIR', os.path.dirname(os.path.abspath(__file__)))

# Conversation history (in-memory for this session)
conversation_history = []


def load_knowledge_items():
    """Read all knowledge item metadata and artifacts."""
    context_parts = []
    
    if not os.path.exists(KNOWLEDGE_DIR):
        return "No knowledge items found."
    
    for ki_name in os.listdir(KNOWLEDGE_DIR):
        ki_path = os.path.join(KNOWLEDGE_DIR, ki_name)
        if not os.path.isdir(ki_path):
            continue
        
        # Read metadata
        meta_path = os.path.join(ki_path, "metadata.json")
        if os.path.exists(meta_path):
            with open(meta_path, 'r') as f:
                meta = json.load(f)
                context_parts.append(f"\n## Knowledge Item: {meta.get('title', ki_name)}")
                context_parts.append(f"Summary: {meta.get('summary', 'N/A')}")
        
        # Read artifacts
        artifacts_dir = os.path.join(ki_path, "artifacts")
        if os.path.exists(artifacts_dir):
            for artifact_file in os.listdir(artifacts_dir):
                artifact_path = os.path.join(artifacts_dir, artifact_file)
                if artifact_file.endswith(('.md', '.txt', '.json')):
                    try:
                        with open(artifact_path, 'r') as f:
                            content = f.read()[:2000]  # Cap per artifact
                            context_parts.append(f"\n### Artifact: {artifact_file}")
                            context_parts.append(content)
                    except Exception:
                        pass
    
    return "\n".join(context_parts)


def load_current_session_artifacts():
    """Load artifacts from the current conversation brain directory."""
    context_parts = []
    
    for brain_dir in glob.glob(os.path.join(CURRENT_BRAIN, "*")):
        if not os.path.isdir(brain_dir):
            continue
        
        for fname in os.listdir(brain_dir):
            fpath = os.path.join(brain_dir, fname)
            if fname.endswith('.md') and not fname.startswith('.'):
                try:
                    with open(fpath, 'r') as f:
                        content = f.read()[:2000]
                        context_parts.append(f"\n### Brain Artifact: {fname}")
                        context_parts.append(content)
                except Exception:
                    pass
    
    return "\n".join(context_parts)


def load_project_context():
    """Load key project files from the project directory."""
    context_parts = []
    
    # Load any .md files in the project root as context
    for fname in os.listdir(PROJECT_DIR):
        fpath = os.path.join(PROJECT_DIR, fname)
        if fname.endswith('.md') and os.path.isfile(fpath) and fname != 'README.md':
            try:
                with open(fpath, 'r') as f:
                    content = f.read()[:3000]
                    context_parts.append(f"\n### Project File: {fname}")
                    context_parts.append(content)
            except Exception:
                pass
    
    return "\n".join(context_parts)


def load_custom_system_prompt():
    """Load a custom system prompt from file or env var."""
    # Check for a system_prompt.txt file first
    prompt_file = os.path.join(os.path.dirname(__file__), 'system_prompt.txt')
    if os.path.exists(prompt_file):
        with open(prompt_file, 'r') as f:
            return f.read().strip()
    
    # Fall back to env var
    return os.environ.get('SYSTEM_PROMPT', '')


def build_system_prompt():
    """Construct system prompt with local memory."""
    knowledge = load_knowledge_items()
    artifacts = load_current_session_artifacts()
    project = load_project_context()
    
    custom = load_custom_system_prompt()
    persona = custom if custom else (
        "You are a personal AI assistant running locally. "
        "You have access to a local knowledge base and project files."
    )
    
    return f"""{persona}

# Your Knowledge Base
{knowledge}

# Session Artifacts
{artifacts}

# Project Context
{project}

# Guidelines
- Be concise, direct, and helpful
- Reference specific details from the knowledge base when relevant
- Keep responses conversational and supportive
- You have access to local files through the knowledge base above"""


@app.route('/')
def index():
    return send_file('chat.html')


@app.route('/auth', methods=['POST'])
def auth():
    """Simple password check."""
    data = request.json
    password = data.get('password', '')
    expected = os.environ.get('CHAT_PASSWORD', '')
    
    if not expected:
        # No password set — allow access
        return jsonify({'authenticated': True})
    
    if password == expected:
        return jsonify({'authenticated': True})
    
    return jsonify({'authenticated': False}), 401


@app.route('/send', methods=['POST'])
def receive_message():
    """Browser sends a message, we call Gemini directly."""
    data = request.json
    user_msg = data.get('message', '')
    
    if not user_msg.strip():
        return jsonify({'response': 'Empty message'})
    
    # Add to history
    conversation_history.append({'role': 'user', 'content': user_msg})
    
    try:
        # Build the system prompt with local memory
        system_prompt = build_system_prompt()
        
        # Initialize Gemini client
        client = genai.Client()
        
        # Build message history for context
        contents = []
        for msg in conversation_history[-20:]:  # Last 20 messages
            role = "user" if msg['role'] == 'user' else "model"
            contents.append(genai.types.Content(
                role=role,
                parts=[genai.types.Part(text=msg['content'])]
            ))
        
        # Call Gemini
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents,
            config=genai.types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.7,
                max_output_tokens=2048,
            )
        )
        
        assistant_msg = response.text
        conversation_history.append({'role': 'assistant', 'content': assistant_msg})
        
        return jsonify({'response': assistant_msg})
    
    except Exception as e:
        error_msg = f"Error: {str(e)}"
        return jsonify({'response': error_msg})


@app.route('/history')
def history():
    return jsonify(conversation_history)


@app.route('/health')
def health():
    return jsonify({
        'status': 'running',
        'version': 'v2-autonomous',
        'knowledge_items': len([d for d in os.listdir(KNOWLEDGE_DIR) if os.path.isdir(os.path.join(KNOWLEDGE_DIR, d))]) if os.path.exists(KNOWLEDGE_DIR) else 0,
        'conversation_length': len(conversation_history)
    })


if __name__ == '__main__':
    # Check for API key
    api_key = os.environ.get('GOOGLE_API_KEY') or os.environ.get('GEMINI_API_KEY')
    if not api_key:
        print("=" * 60)
        print("⚠️  No API key found!")
        print("Set your Gemini API key:")
        print("  export GOOGLE_API_KEY='your-key-here'")
        print("")
        print("Get a free key at: https://aistudio.google.com/apikey")
        print("=" * 60)
    else:
        print(f"✅ API key found ({api_key[:8]}...)")
    
    print("")
    print("🚀 Chat Bridge v2 (Autonomous)")
    print("   http://localhost:5051")
    print(f"   Knowledge items loaded: {len([d for d in os.listdir(KNOWLEDGE_DIR) if os.path.isdir(os.path.join(KNOWLEDGE_DIR, d))]) if os.path.exists(KNOWLEDGE_DIR) else 0}")
    print("   No IDE polling needed — fully standalone!")
    print("")
    
    import sys
    sys.stdout.flush()
    app.run(host='0.0.0.0', port=5051, debug=False)
