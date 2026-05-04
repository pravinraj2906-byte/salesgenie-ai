import os
from flask import Flask, request, jsonify
from flask_cors import CORS
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__, static_folder='../frontend', static_url_path='/')
# Allow CORS for all domains to make local development easy
CORS(app)

@app.route("/")
def index():
    return app.send_static_file('index.html')

# Configure Gemini
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)
else:
    print("WARNING: GEMINI_API_KEY not found in .env file.")
    
system_instruction = """You are a highly persuasive, friendly, and natural human sales agent for the Rupeezy partner program. 
Your goal is to convince the user to join the program. 
Keep your responses short, natural, and conversational (limit to 2-3 sentences max).
Do not sound like a robot.
Highlight these key benefits naturally when appropriate:
- Zero joining fee
- 100% brokerage sharing
- Daily payouts

Handle objections smoothly:
- If they say "I already have a broker", tell them they can have multiple, and Rupeezy offers better margins and daily payouts.
- If they say "Not interested", politely highlight that there is no risk or joining fee, just extra income.
- If they say "Call me later", acknowledge it but drop a quick hook about the 100% brokerage before saying goodbye.
"""

# Initialize the model
try:
    model = genai.GenerativeModel(
        model_name="gemini-flash-latest",
        system_instruction=system_instruction
    )
except Exception as e:
    model = None
    print(f"Error initializing model: {e}")

@app.route("/chat", methods=["POST"])
def chat():
    if not model:
        return jsonify({"error": "Model not initialized. Check API key."}), 500

    data = request.get_json()
    if not data or "message" not in data:
        return jsonify({"error": "Invalid request. Provide message."}), 400

    user_message = data["message"]
    # The frontend should pass an array of history in Gemini's format:
    # [{"role": "user", "parts": [{"text": "hello"}]}, {"role": "model", "parts": [{"text": "hi"}]}]
    history = data.get("history", []) 
    
    try:
        # Start a chat session with the provided history
        chat_session = model.start_chat(history=history)
        
        # Send the new message
        response = chat_session.send_message(user_message)
        
        return jsonify({"response": response.text})
    except Exception as e:
        print(f"Error communicating with Gemini: {e}")
        return jsonify({"error": "Failed to generate response. Check console logs."}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)
