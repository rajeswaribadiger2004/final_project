
const chatWindow = document.getElementById('chat-window');
const sendBtn = document.getElementById('sendBtn');
const msgInput = document.getElementById('message');

function addBubble(text, who='bot') {
  if (!chatWindow) return;
  const b = document.createElement('div');
  b.className = 'bubble ' + (who === 'user' ? 'user' : 'bot');
  b.textContent = text;
  chatWindow.appendChild(b);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

sendBtn?.addEventListener('click', async () => {
  const message = msgInput.value.trim();
  if (!message) return;
  addBubble(message, 'user');
  msgInput.value = '';

  const payload = {
    message,
    user_name: document.getElementById('name')?.value,
    flat_no: document.getElementById('flat')?.value
  };

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (data.ok) addBubble(data.response, 'bot');
    else addBubble('Error: ' + (data.error || 'Unknown'), 'bot');
  } catch (e) {
    addBubble('Network error.', 'bot');
  }
});

msgInput?.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') sendBtn.click();
});

// Feedback
const fbBtn = document.getElementById('fbBtn');
fbBtn?.addEventListener('click', async () => {
  const status = document.getElementById('fb-status');
  status.textContent = '';
  const payload = {
    user_name: document.getElementById('fb-name')?.value,
    email: document.getElementById('fb-email')?.value,
    rating: document.getElementById('fb-rating')?.value,
    message: document.getElementById('fb-message')?.value
  };
  try {
    const res = await fetch('/api/feedback', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
    const data = await res.json();
    if (data.ok) {
      status.textContent = `Thanks! Sentiment: ${data.sentiment} (score ${data.score.toFixed(3)})`;
      document.getElementById('fb-message').value = '';
      document.getElementById('fb-rating').value = '';
    } else {
      status.textContent = 'Error: ' + (data.error || 'Unknown');
    }
  } catch (e) {
    status.textContent = 'Network error.';
  }
});
