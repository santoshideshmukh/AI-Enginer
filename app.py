# app.py
from flask import Flask, request, jsonify, render_template
from assistant import handle_query, reminders, safe_eval
import pyttsx3
import threading

app = Flask(__name__, template_folder="templates", static_folder="static")

# Optional: server-side TTS engine (pyttsx3)
tts_engine = pyttsx3.init()
tts_lock = threading.Lock()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/api/query", methods=["POST"])
def api_query():
    data = request.json or {}
    text = data.get("text", "")
    speak = data.get("speak", False)
    if not text:
        return jsonify({"error": "No text provided."}), 400
    response = handle_query(text)
    # optionally speak server-side
    if speak:
        with tts_lock:
            tts_engine.say(response.get("reply", ""))
            tts_engine.runAndWait()
    return jsonify(response)

@app.route("/api/reminders", methods=["GET"])
def api_reminders():
    return jsonify({"reminders": reminders})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
