from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from difflib import SequenceMatcher
import re

try:
    from fuzzywuzzy import fuzz
except ImportError:
    fuzz = None  # fallback if fuzzywuzzy not installed

FAQS = [
    ("What are office hours?", "Office hours are 9:30am–6:00pm (Mon–Sat). You can email office@example.com."),
    ("When is rent due?", "Rent is due on the 5th of each month with a 3-day grace period."),
    ("How to request maintenance?", "Go to the Tickets page and submit your issue with your flat number and preferred time."),
    ("What are gym timings?", "Gym is open 6am–10pm daily."),
    ("Pool schedule", "Pool is open 7am–7pm; closed on Mondays for cleaning."),
    ("How do I get a visitor pass?", "Use the Visitors page to generate a QR pass for your guest."),
    ("Parking rules", "Parking is by permit only; one spot per flat unless otherwise approved."),
    ("Community events", "Check the Announcements page for the latest events and notices."),
    ("How can I contact security?", "You can reach the security desk anytime at +91-9876543210."),
    ("Is there CCTV surveillance?", "Yes, CCTV cameras cover all common areas for resident safety."),
    ("How to pay maintenance charges?", "Payments can be made through the Payments section using UPI, card, or net banking."),
    ("Can I pay maintenance offline?", "Yes, you can pay by cash or cheque at the office during working hours."),
    ("Where can I see my payment history?", "Visit the Payments page to view and download past receipts."),
    ("Water supply timings", "Regular water supply is from 6am–10am and 6pm–9pm daily."),
    ("Garbage collection time", "Garbage is collected every morning between 7:30am–9:00am."),
    ("Are pets allowed?", "Yes, pets are allowed but must be registered with the association."),
    ("hi", "Hello! 👋 I’m Smart Horizon, your apartment assistant. How can I help you today?"),
    ("hello", "Hi there! Welcome to Smart Horizon. What would you like to do today?"),
    ("good morning", "Good morning! ☀️ Hope you have a great day ahead. How can I help?"),
    ("good evening", "Good evening! 🌇 I’m here to help you with any apartment-related queries."),
    ("how are you", "I’m great and ready to assist you! How are you today?"),
]

# Precompute TF-IDF matrix
_docs = [q.lower() for q, _ in FAQS]
_answers = [a for _, a in FAQS]
_vectorizer = TfidfVectorizer(stop_words='english')
_matrix = _vectorizer.fit_transform(_docs)

def clean_text(text):
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s]', '', text)
    return text.strip()

def sequence_match_ratio(a, b):
    return SequenceMatcher(None, a, b).ratio()

def fuzzy_ratio(a, b):
    if fuzz:
        return fuzz.ratio(a, b) / 100.0
    return sequence_match_ratio(a, b)

def best_answer(query: str, threshold: float = 0.3):
    if not query:
        return None

    query = clean_text(query)

    # --- Step 1: Hybrid fuzzy matching ---
    best_score = 0
    best_idx = -1
    for i, q_text in enumerate(_docs):
        seq_score = sequence_match_ratio(query, q_text)
        fuzz_score = fuzzy_ratio(query, q_text)
        hybrid_score = (seq_score * 0.5) + (fuzz_score * 0.5)  # weighted average

        if hybrid_score > best_score:
            best_score = hybrid_score
            best_idx = i

    if best_score > 0.65:  # stronger threshold
        return _answers[best_idx]

    # --- Step 2: Fall back to TF-IDF cosine similarity ---
    vec = _vectorizer.transform([query])
    sims = cosine_similarity(vec, _matrix)[0]
    best_idx = sims.argmax()
    if sims[best_idx] >= threshold:
        return _answers[best_idx]

    return "Sorry, I couldn’t find that. Could you rephrase your question?"

# Test Loop
if __name__ == "__main__":
    print("Smart Horizon Chatbot 🤖 Ready to chat! (type 'bye' to exit)")
    while True:
        user_input = input("You: ")
        if user_input.lower() in ["exit", "quit", "bye"]:
            print("Bot: Goodbye! 👋 Have a great day!")
            break
        print("Bot:", best_answer(user_input))
