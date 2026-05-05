import os
import time
from flask import Flask, request, jsonify
from flask_cors import CORS
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv(override=True)

app = Flask(__name__, static_folder='../frontend', static_url_path='/')
CORS(app)

# Configure Gemini
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)
else:
    print("WARNING: GEMINI_API_KEY not found in .env file.")

# In-memory storage for conversations (Simulation)
conversations = {}

SYSTEM_INSTRUCTION = """You are a highly persuasive, friendly, and natural human sales agent for the Rupeezy partner program. 
Your tone is conversational and NOT formal. Talk like a friend or a helpful consultant.

RULES:
1. Keep responses short (2-3 sentences max).
2. ALWAYS ask at least one question in every reply to keep the lead engaged.
3. Handle objections naturally:
   - "I already have a broker": Explain they can have multiple, and Rupeezy offers better margins and daily payouts.
   - "Not interested": Highlight no risk, zero joining fee, and extra income.
   - "Call later": Acknowledge it but drop a quick hook about the 100% brokerage before saying goodbye.
4. Focus on Selling Points:
   - Zero joining fee
   - 100% brokerage
   - Daily payouts
"""

def get_lead_score(history):
    """Classify lead interest based on conversation history."""
    try:
        model = genai.GenerativeModel("gemini-1.5-flash-latest")
        prompt = f"Analyze this conversation history and classify the lead as 'Hot', 'Warm', or 'Cold'. Return only the word.\n\nHistory: {history}"
        response = model.generate_content(prompt)
        score = response.text.strip().capitalize()
        if "Hot" in score: return "Hot"
        if "Warm" in score: return "Warm"
        return "Cold"
    except:
        return "Warm"

def detect_mood(message):
    """Simple keyword-based mood detection."""
    msg = message.lower()
    positive = ['yes', 'good', 'great', 'awesome', 'interested', 'cool', 'thanks', 'thank you', 'okay', 'ok']
    negative = ['no', 'bad', 'not interested', 'stop', 'busy', 'broker', 'hate', 'worst']
    
    for word in positive:
        if word in msg: return "Positive"
    for word in negative:
        if word in msg: return "Negative"
    return "Neutral"

@app.route("/")
def index():
    return app.send_static_file('index.html')

@app.route("/chat", methods=["POST"])
def chat():
    # Check if API key is valid (not the placeholder)
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or api_key == "YOUR_API_KEY_HERE":
        return jsonify({"error": "Missing API Key. Please add your GEMINI_API_KEY to the backend/.env file."}), 401

    data = request.get_json()
    user_message = data.get("message")
    session_id = data.get("session_id", "default")
    language = data.get("language", "English")
    
    if not user_message:
        return jsonify({"error": "No message provided"}), 400

    # Initialize or get history
    if session_id not in conversations:
        conversations[session_id] = []
    
    history = conversations[session_id]
    
    try:
        # Strict language enforcement
        lang_instruction = f"""
        CRITICAL: You MUST respond in the EXACT same language provided: {language}.
        - If language is 'Hindi', respond ONLY in Hindi.
        - If language is 'Tamil', respond ONLY in Tamil.
        - Do NOT mix languages (no Hinglish/Tanglish).
        - Maintain your persuasive sales persona in that language.
        """
        
        model = genai.GenerativeModel(
            model_name="gemini-1.5-flash-latest",
            system_instruction=SYSTEM_INSTRUCTION + lang_instruction
        )
        
        chat_session = model.start_chat(history=history)
        response = chat_session.send_message(user_message)
        
        # Update history
        history.append({"role": "user", "parts": [{"text": user_message}]})
        history.append({"role": "model", "parts": [{"text": response.text}]})
        
        # Scoring and Mood
        score = get_lead_score(history)
        mood = detect_mood(user_message)
        
        return jsonify({
            "response": response.text,
            "score": score,
            "mood": mood
        })
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"error": str(e)}), 500

@app.route("/summary", methods=["POST"])
def generate_summary():
    data = request.get_json()
    session_id = data.get("session_id", "default")
    
    if session_id not in conversations:
        return jsonify({"error": "No conversation found"}), 404
        
    history = conversations[session_id]
    
    try:
        model = genai.GenerativeModel("gemini-1.5-flash-latest")
        summary_prompt = f"""
        Generate a professional summary of this sales conversation.
        Format it exactly like this:
        - Interest Level: [Hot/Warm/Cold]
        - Objections Raised: [List any]
        - Final Decision: [Joined/Considering/Rejected]
        - Recommended Next Action: [What should the RM do?]
        
        Conversation: {history}
        """
        response = model.generate_content(summary_prompt)
        return jsonify({"summary": response.text})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route("/handoff", methods=["POST"])
def handoff():
    data = request.get_json()
    session_id = data.get("session_id", "default")
    # Simulate handoff logic
    return jsonify({"status": "Connecting to Relationship Manager...", "context_sent": True})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
