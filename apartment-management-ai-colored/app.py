
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from werkzeug.utils import secure_filename
from config import SECRET_KEY, DATABASE_URL, DEBUG, UPLOAD_FOLDER, QR_FOLDER
from db import (get_conn, init_schema, insert_chat, insert_feedback, fetch_feedback,
                create_ticket, list_tickets, get_ticket, update_ticket_status,
                create_visitor, get_visitor, list_visitors,
                create_announcement, list_announcements)
from sentiment import score_text
from ai_faq import best_answer
import os, re, uuid, json, qrcode
from flask import session
from flask import Flask, render_template, request

app = Flask(__name__)

ALLOWED_EXTENSIONS = {'png','jpg','jpeg','gif'}

app = Flask(__name__)
app.config['SECRET_KEY'] = SECRET_KEY
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

conn = get_conn(DATABASE_URL)
init_schema(conn)

NLP_RULES = [
    (r"\b(hi|hello|hey)\b", "Hello! I'm your apartment assistant. How can I help today?"),
    (r"\b(maintenance|repair|fix|leak|plumber|electrician)\b", "To log maintenance, use Tickets or tell me the issue + flat + preferred time."),
    (r"\b(complaint|noise|disturbance|security)\b", "Sorry to hear that. Describe the issue and location; I'll record a complaint."),
    (r"\b(rent|due date|payment|fees)\b", "Rent is due on the 5th with a 3-day grace period. Pay online or at the office."),
    (r"\b(amenities|gym|pool|clubhouse|parking)\b", "Amenities: Gym 6am–10pm, Pool 7am–7pm (Mon closed), Clubhouse 9am–9pm."),
    (r"\b(guest|visitor|pass|gate)\b", "Create a visitor QR pass from the Visitors page."),
    (r"\b(event|community|meeting|notice|announcement)\b", "See the Announcements page for events and notices."),
]

def match_intent(text: str) -> str | None:
    for pattern, response in NLP_RULES:
        if re.search(pattern, text, re.IGNORECASE):
            return response
    return None

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.',1)[1].lower() in ALLOWED_EXTENSIONS


@app.get('/')
def home():
    anns = list_announcements(conn)[:5]
    latest_tickets = list_tickets(conn)[:5]
    return render_template('home.html', anns=anns, latest_tickets=latest_tickets)

@app.get('/chat')
def chat_page():
    return render_template('chat.html')

@app.post('/api/chat')
def api_chat():
    data = request.get_json(force=True, silent=True) or {}
    message = (data.get('message') or '').strip()
    user_name = (data.get('user_name') or '').strip() or None
    flat_no = (data.get('flat_no') or '').strip() or None
    if not message:
        return jsonify({'ok': False, 'error': 'Message cannot be empty'}), 400

    # 1) Regex intent
    response = match_intent(message)

    # 2) TF-IDF FAQ fallback
    if not response:
        response = best_answer(message)

    # 3) Default
    if not response:
        response = "I’m not sure yet. Try asking about tickets, visitors, rent, or amenities."

    insert_chat(conn, user_name, flat_no, message, response)
    return jsonify({'ok': True, 'response': response})

# ---- Feedback ----
@app.post('/api/feedback')
def api_feedback():
    data = request.get_json(force=True, silent=True) or {}
    message = (data.get('message') or '').strip()
    rating = int(data.get('rating') or 0)
    user_name = (data.get('user_name') or '').strip() or None
    email = (data.get('email') or '').strip() or None
    if not message or not (1 <= rating <= 5):
        return jsonify({'ok': False, 'error': 'Provide feedback and rating (1-5).'}), 400
    label, score = score_text(message)
    insert_feedback(conn, user_name, email, rating, message, label, score)
    return jsonify({'ok': True, 'sentiment': label, 'score': score})

@app.get('/admin/feedback')
def admin_feedback():
    rows = fetch_feedback(conn)
    return render_template('admin_feedback.html', rows=rows)

@app.get('/api/analytics/feedback-summary')
def api_feedback_summary():
    rows = fetch_feedback(conn)
    total = len(rows)
    by_sent = {'Positive':0,'Neutral':0,'Negative':0}
    ratings = {}
    for r in rows:
        by_sent[r['sentiment']] = by_sent.get(r['sentiment'],0)+1
        ratings[r['rating']] = ratings.get(r['rating'],0)+1
    return jsonify({'ok': True, 'total': total, 'by_sentiment': by_sent, 'by_rating': ratings})

@app.get('/admin/analytics')
def admin_analytics():
    return render_template('admin_analytics.html')

# ---- Tickets ----
from flask import send_from_directory
@app.get('/tickets')
def tickets_page():
    q = request.args.get('q') or ""
    status = request.args.get('status') or "All"
    rows = list_tickets(conn, q=q, status=status)
    return render_template('tickets.html', rows=rows, q=q, status=status)

@app.post('/tickets/new')
def tickets_new():
    user_name = request.form.get('user_name') or None
    flat_no = request.form.get('flat_no') or None
    issue = (request.form.get('issue') or '').strip()
    preferred_time = request.form.get('preferred_time') or None
    if not issue:
        flash('Issue is required', 'error')
        return redirect(url_for('tickets_page'))
    photo = request.files.get('photo')
    photo_path = None
    if photo and photo.filename and allowed_file(photo.filename):
        fname = secure_filename(photo.filename)
        unique = f"{uuid.uuid4().hex}_{fname}"
        dest = os.path.join(UPLOAD_FOLDER, unique)
        photo.save(dest)
        photo_path = os.path.relpath(dest, os.path.dirname(__file__))
    tid = create_ticket(conn, user_name, flat_no, issue, preferred_time, photo_path=photo_path)
    flash(f'Ticket #{tid} created', 'ok')
    return redirect(url_for('ticket_detail', ticket_id=tid))

@app.get('/tickets/<int:ticket_id>')
def ticket_detail(ticket_id):
    t = get_ticket(conn, ticket_id)
    if not t: return "Not found", 404
    return render_template('ticket_detail.html', t=t)

@app.post('/tickets/<int:ticket_id>/status')
def ticket_status_update(ticket_id):
    status = request.form.get('status') or 'Open'
    update_ticket_status(conn, ticket_id, status)
    flash('Status updated', 'ok')
    return redirect(url_for('ticket_detail', ticket_id=ticket_id))

# ---- Visitors (QR) ----
@app.get('/visitors')
def visitors_page():
    q = request.args.get('q') or ""
    rows = list_visitors(conn, q=q)
    return render_template('visitors.html', rows=rows, q=q)

@app.post('/visitors/new')
def visitors_new():
    guest_name = (request.form.get('guest_name') or '').strip()
    phone = request.form.get('phone') or None
    visit_time = request.form.get('visit_time') or None
    host_name = request.form.get('host_name') or None
    flat_no = request.form.get('flat_no') or None
    if not guest_name:
        flash('Guest name required', 'error')
        return redirect(url_for('visitors_page'))
    code = uuid.uuid4().hex[:10].upper()
    data = {'guest_name': guest_name, 'phone': phone, 'visit_time': visit_time,
            'host_name': host_name, 'flat_no': flat_no, 'code': code}
    img = qrcode.make(json.dumps(data))
    qr_filename = f"{code}.png"
    qr_path = os.path.join(QR_FOLDER, qr_filename)
    img.save(qr_path)
    rel_qr = os.path.relpath(qr_path, os.path.dirname(__file__))
    vid = create_visitor(conn, guest_name, phone, visit_time, host_name, flat_no, code, rel_qr)
    flash('Visitor pass created', 'ok')
    return redirect(url_for('visitor_detail', visitor_id=vid))

@app.get('/visitors/<int:visitor_id>')
def visitor_detail(visitor_id):
    v = get_visitor(conn, visitor_id)
    if not v: return "Not found", 404
    return render_template('visitor_detail.html', v=v)

# ---- Announcements ----
@app.get('/announcements')
def announcements_page():
    rows = list_announcements(conn)
    return render_template('announcements.html', rows=rows)

@app.post('/admin/announcements/new')
def admin_ann_new():
    title = (request.form.get('title') or '').strip()
    body = (request.form.get('body') or '').strip()
    event_time = request.form.get('event_time') or None
    if not title or not body:
        flash('Title and body required', 'error')
        return redirect(url_for('announcements_page'))
    create_announcement(conn, title, body, event_time)
    flash('Announcement published', 'ok')
    return redirect(url_for('announcements_page'))

# ---- Dashboards ----

@app.get('/user/dashboard')
def user_dashboard():
    """User dashboard with quick summary."""
    user_name = request.args.get('user_name', 'Guest')

    anns = list_announcements(conn)[:5]
    q = user_name if user_name != 'Guest' else ""
    tickets = list_tickets(conn, q=q)[:5]
    visitors = list_visitors(conn, q=q)[:5]
    feedbacks = fetch_feedback(conn)

    return render_template(
        'user_dashboard.html',
        user_name=user_name,
        anns=anns,
        tickets=tickets,
        visitors=visitors,
        feedbacks=feedbacks
    )


@app.get('/admin/dashboard')
def admin_dashboard():
    """Admin dashboard with summary statistics."""
    anns = list_announcements(conn)
    tickets = list_tickets(conn)
    visitors = list_visitors(conn)
    feedbacks = fetch_feedback(conn)
    total_users = len(set(t['user_name'] for t in tickets if t['user_name']))
    summary = {
        'announcements': len(anns),
        'tickets': len(tickets),
        'visitors': len(visitors),
        'feedback': len(feedbacks),
        'users': total_users
    }
    return render_template('admin_dashboard.html',
                        summary=summary,
                        anns=anns[:5],
                        tickets=tickets[:5],
                        visitors=visitors[:5],
                        feedbacks=feedbacks[:5])
@app.get('/login')
def login_page():
    return render_template('login.html')


@app.post('/login')
def login_submit():
    username = (request.form.get('username') or '').strip()
    password = (request.form.get('password') or '').strip()

    # Simple hardcoded roles (replace later with DB check)
    if username == 'admin' and password == 'admin123':
        session['role'] = 'admin'
        session['username'] = username
        flash('Welcome Admin!', 'ok')
        return redirect(url_for('admin_dashboard'))

    elif username and password:
        session['role'] = 'user'
        session['username'] = username
        flash(f'Welcome {username}!', 'ok')
        return redirect(url_for('user_dashboard', user_name=username))

    flash('Invalid credentials', 'error')
    return redirect(url_for('login_page'))


@app.get('/logout')
def logout():
    session.clear()
    flash('You have been logged out', 'ok')
    return redirect(url_for('login_page'))
if __name__ == '__main__':
    app.run(debug=DEBUG)
