// static/js/chat.js
const chatEl = document.getElementById('chat');
const inputEl = document.getElementById('input');
const sendBtn = document.getElementById('send');
const micBtn = document.getElementById('mic');
const clientTTSCb = document.getElementById('client-tts');

function appendMessage(who, text) {
  const d = document.createElement('div');
  d.className = `msg ${who}`;
  d.textContent = text;
  chatEl.appendChild(d);
  chatEl.scrollTop = chatEl.scrollHeight;
}

async function sendMessage(text) {
  appendMessage('user', text);
  const res = await fetch('/api/query', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({text, speak: false})
  });
  const data = await res.json();
  appendMessage('bot', data.reply || 'Sorry, no response.');
  if (clientTTSCb.checked) {
    const ut = new SpeechSynthesisUtterance(data.reply || '');
    speechSynthesis.speak(ut);
  }
}

sendBtn.addEventListener('click', () => {
  const text = inputEl.value.trim();
  if (!text) return;
  inputEl.value = '';
  sendMessage(text);
});

inputEl.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') sendBtn.click();
});

// Web Speech API for voice input (client-side)
let recognition = null;
if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  recognition = new SR();
  recognition.continuous = false;
  recognition.interimResults = false;
  recognition.lang = 'en-US';

  recognition.onresult = (e) => {
    const text = e.results[0][0].transcript;
    appendMessage('user', text);
    sendMessage(text);
  };
  recognition.onerror = (e) => {
    console.error('Speech error', e);
  };
} else {
  micBtn.disabled = true;
  micBtn.title = 'Speech recognition not supported in this browser';
}

micBtn.addEventListener('click', () => {
  if (!recognition) return alert('Speech recognition not supported in this browser.');
  recognition.start();
});
