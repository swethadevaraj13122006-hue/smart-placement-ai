from flask import Blueprint, request, jsonify
import sqlite3, os, smtplib, hashlib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

api = Blueprint('api', __name__)

# ── PERMANENT DATABASE PATH ──
# DB is stored next to this file → always persists between runs
DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'placement.db')

def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS students (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT    NOT NULL,
            roll_number     TEXT    UNIQUE NOT NULL,
            email           TEXT    DEFAULT '',
            phone           TEXT    DEFAULT '',
            college         TEXT    DEFAULT '',
            batch           TEXT    DEFAULT '',
            department      TEXT    DEFAULT '',
            cgpa            REAL    DEFAULT 0,
            tenth_percent   REAL    DEFAULT 0,
            twelfth_percent REAL    DEFAULT 0,
            backlogs        INTEGER DEFAULT 0,
            internships     INTEGER DEFAULT 0,
            certifications  INTEGER DEFAULT 0,
            projects        INTEGER DEFAULT 0,
            achievements    TEXT    DEFAULT '',
            skills          TEXT    DEFAULT '',
            communication   INTEGER DEFAULT 3,
            problem_solving INTEGER DEFAULT 3,
            status          TEXT    DEFAULT 'eligible',
            preferred_role  TEXT    DEFAULT '',
            ai_score        REAL    DEFAULT 0,
            created_at      TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS companies (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT    NOT NULL,
            industry        TEXT    DEFAULT '',
            role            TEXT    DEFAULT '',
            ctc             REAL    DEFAULT 0,
            min_cgpa        REAL    DEFAULT 6.0,
            eligible_dept   TEXT    DEFAULT '',
            required_skills TEXT    DEFAULT '',
            created_at      TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS users (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            username    TEXT    UNIQUE NOT NULL,
            password    TEXT    NOT NULL,
            role        TEXT    DEFAULT 'student',
            full_name   TEXT    DEFAULT '',
            email       TEXT    DEFAULT '',
            created_at  TEXT    DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS email_settings (
            id          INTEGER PRIMARY KEY,
            smtp_host   TEXT DEFAULT 'smtp.gmail.com',
            smtp_port   INTEGER DEFAULT 587,
            smtp_user   TEXT DEFAULT '',
            smtp_pass   TEXT DEFAULT '',
            from_name   TEXT DEFAULT 'PlaceAI'
        );

        CREATE TABLE IF NOT EXISTS email_logs (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            to_email    TEXT,
            subject     TEXT,
            status      TEXT,
            sent_at     TEXT DEFAULT (datetime('now'))
        );

        INSERT OR IGNORE INTO email_settings (id) VALUES (1);
    """)
    conn.commit()

    # Always ensure default users exist with correct hashed passwords
    # UPDATE if exists so old/wrong hashes in existing DB are always fixed
    default_users = [
        ('admin',       hashlib.sha256(b'admin').hexdigest(),       'admin',       'Admin User',            'admin@placeai.com'),
        ('coordinator', hashlib.sha256(b'coordinator').hexdigest(), 'coordinator', 'Placement Coordinator', 'coordinator@placeai.com'),
    ]
    for uname, pw_hash, role, full_name, email in default_users:
        existing = conn.execute('SELECT id FROM users WHERE username=?', (uname,)).fetchone()
        if existing:
            conn.execute('UPDATE users SET password=? WHERE username=?', (pw_hash, uname))
        else:
            conn.execute('INSERT INTO users (username,password,role,full_name,email) VALUES (?,?,?,?,?)',
                         (uname, pw_hash, role, full_name, email))
    conn.commit()
    conn.close()

# ── AI SCORE ENGINE ──
def compute_ai_score(d):
    score = 0
    score += min(float(d.get('cgpa') or 0) / 10.0, 1.0) * 30
    score += min((float(d.get('tenth_percent') or 0) + float(d.get('twelfth_percent') or 0)) / 200.0, 1.0) * 10
    score += min(int(d.get('internships') or 0) * 5, 15)
    score += min(int(d.get('projects') or 0) * 3, 12)
    score += min(int(d.get('certifications') or 0) * 2, 8)
    score += (int(d.get('communication') or 3) / 5.0) * 10
    score += (int(d.get('problem_solving') or 3) / 5.0) * 10
    score += min(len([x for x in str(d.get('skills') or '').split(',') if x.strip()]) * 0.5, 5)
    score -= int(d.get('backlogs') or 0) * 2
    return round(max(0, min(100, score)), 1)

def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

# ══════════════════════════════════════
#  AUTH ENDPOINTS
# ══════════════════════════════════════

@api.route('/login', methods=['POST'])
def login():
    d = request.get_json(force=True) or {}
    username = d.get('username', '').strip()
    password = d.get('password', '').strip()
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    hashed = hash_password(password)
    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE username=? AND password=?",
        (username, hashed)
    ).fetchone()
    conn.close()
    if not user:
        # Check if username exists at all (to give helpful error)
        conn2 = get_db()
        exists = conn2.execute('SELECT id FROM users WHERE username=?', (username,)).fetchone()
        conn2.close()
        if not exists:
            return jsonify({'error': 'Username not found. Try: admin or coordinator'}), 401
        return jsonify({'error': 'Wrong password. Default: admin=admin, coordinator=coordinator'}), 401
    return jsonify({
        'success': True,
        'user': {
            'id': user['id'],
            'username': user['username'],
            'role': user['role'],
            'full_name': user['full_name'],
            'email': user['email']
        }
    })

@api.route('/users', methods=['GET'])
def list_users():
    conn = get_db()
    rows = conn.execute("SELECT id, username, role, full_name, email, created_at FROM users").fetchall()
    conn.close()
    return jsonify({'users': [dict(r) for r in rows]})

@api.route('/users', methods=['POST'])
def add_user():
    d = request.get_json(force=True) or {}
    if not d.get('username') or not d.get('password'):
        return jsonify({'error': 'Username and password required'}), 400
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO users (username, password, role, full_name, email) VALUES (?,?,?,?,?)",
            (d['username'], hash_password(d['password']),
             d.get('role', 'student'), d.get('full_name', ''), d.get('email', ''))
        )
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'error': 'Username already exists'}), 400
    conn.close()
    return jsonify({'message': 'User created'}), 201

@api.route('/change-password', methods=['POST'])
def change_password():
    d = request.get_json(force=True) or {}
    username = d.get('username', '').strip()
    old_pw   = d.get('old_password', '').strip()
    new_pw   = d.get('new_password', '').strip()
    if not all([username, old_pw, new_pw]):
        return jsonify({'error': 'All fields required'}), 400
    conn = get_db()
    user = conn.execute(
        "SELECT id FROM users WHERE username=? AND password=?",
        (username, hash_password(old_pw))
    ).fetchone()
    if not user:
        conn.close()
        return jsonify({'error': 'Current password is incorrect'}), 401
    conn.execute("UPDATE users SET password=? WHERE username=?", (hash_password(new_pw), username))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Password changed successfully'})

# ══════════════════════════════════════
#  EMAIL ENDPOINTS
# ══════════════════════════════════════

def get_email_settings():
    conn = get_db()
    row = conn.execute("SELECT * FROM email_settings WHERE id=1").fetchone()
    conn.close()
    return dict(row) if row else {}

def send_email_helper(to_email, subject, html_body):
    cfg = get_email_settings()
    if not cfg.get('smtp_user') or not cfg.get('smtp_pass'):
        return False, "Email not configured. Go to Email Settings and enter SMTP credentials."
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From']    = f"{cfg.get('from_name','PlaceAI')} <{cfg['smtp_user']}>"
        msg['To']      = to_email
        msg.attach(MIMEText(html_body, 'html'))
        with smtplib.SMTP(cfg['smtp_host'], cfg['smtp_port'], timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(cfg['smtp_user'], cfg['smtp_pass'])
            server.sendmail(cfg['smtp_user'], to_email, msg.as_string())
        # log success
        conn = get_db()
        conn.execute("INSERT INTO email_logs (to_email, subject, status) VALUES (?,?,?)",
                     (to_email, subject, 'sent'))
        conn.commit(); conn.close()
        return True, "Email sent successfully"
    except Exception as e:
        conn = get_db()
        conn.execute("INSERT INTO email_logs (to_email, subject, status) VALUES (?,?,?)",
                     (to_email, subject, f'failed: {str(e)}'))
        conn.commit(); conn.close()
        return False, str(e)

def build_email_html(title, body_lines, color='#2563eb'):
    rows = ''.join(f'<p style="margin:0 0 10px;font-size:15px;color:#374151;">{line}</p>' for line in body_lines)
    return f"""
    <div style="font-family:Arial,sans-serif;max-width:600px;margin:0 auto;background:#f9fafb;padding:20px;">
      <div style="background:{color};padding:24px 30px;border-radius:10px 10px 0 0;">
        <h1 style="color:#fff;margin:0;font-size:22px;">PlaceAI</h1>
        <p style="color:rgba(255,255,255,.8);margin:6px 0 0;font-size:13px;">Campus Placement Intelligence</p>
      </div>
      <div style="background:#fff;padding:28px 30px;border-radius:0 0 10px 10px;border:1px solid #e5e7eb;border-top:none;">
        <h2 style="color:#111827;font-size:18px;margin:0 0 18px;">{title}</h2>
        {rows}
        <hr style="border:none;border-top:1px solid #e5e7eb;margin:20px 0;"/>
        <p style="font-size:12px;color:#9ca3af;margin:0;">This is an automated message from PlaceAI. Do not reply to this email.</p>
      </div>
    </div>"""

@api.route('/email/settings', methods=['GET'])
def get_email_cfg():
    cfg = get_email_settings()
    # never return password
    safe = {k: v for k, v in cfg.items() if k != 'smtp_pass'}
    safe['smtp_pass'] = '••••••••' if cfg.get('smtp_pass') else ''
    return jsonify(safe)

@api.route('/email/settings', methods=['POST'])
def save_email_cfg():
    d = request.get_json(force=True) or {}
    conn = get_db()
    # only update password if a real value is sent (not the masked version)
    if d.get('smtp_pass') and d['smtp_pass'] != '••••••••':
        conn.execute("""UPDATE email_settings SET
            smtp_host=?, smtp_port=?, smtp_user=?, smtp_pass=?, from_name=?
            WHERE id=1""",
            (d.get('smtp_host','smtp.gmail.com'), int(d.get('smtp_port',587)),
             d.get('smtp_user',''), d['smtp_pass'], d.get('from_name','PlaceAI')))
    else:
        conn.execute("""UPDATE email_settings SET
            smtp_host=?, smtp_port=?, smtp_user=?, from_name=?
            WHERE id=1""",
            (d.get('smtp_host','smtp.gmail.com'), int(d.get('smtp_port',587)),
             d.get('smtp_user',''), d.get('from_name','PlaceAI')))
    conn.commit(); conn.close()
    return jsonify({'message': 'Email settings saved'})

@api.route('/email/test', methods=['POST'])
def test_email():
    d = request.get_json(force=True) or {}
    to = d.get('to_email', '')
    if not to:
        return jsonify({'error': 'Recipient email required'}), 400
    html = build_email_html(
        "Test Email from PlaceAI",
        ["This is a test email to confirm your SMTP settings are working correctly.",
         "If you received this, your email configuration is set up properly! ✓"]
    )
    ok, msg = send_email_helper(to, "PlaceAI — Test Email", html)
    if ok:
        return jsonify({'message': msg})
    return jsonify({'error': msg}), 500

@api.route('/email/send-shortlist', methods=['POST'])
def send_shortlist_email():
    d = request.get_json(force=True) or {}
    student_ids = d.get('student_ids', [])
    company_name = d.get('company_name', 'a company')
    role = d.get('role', '')
    if not student_ids:
        return jsonify({'error': 'No students selected'}), 400
    conn = get_db()
    placeholders = ','.join('?' * len(student_ids))
    students = conn.execute(
        f"SELECT * FROM students WHERE id IN ({placeholders}) AND email!=''",
        student_ids
    ).fetchall()
    conn.close()
    if not students:
        return jsonify({'error': 'No students with email addresses found'}), 400
    sent, failed = 0, 0
    for s in students:
        subject = f"Congratulations! You are shortlisted for {company_name}"
        html = build_email_html(
            f"You are shortlisted for {company_name}!",
            [f"Dear {s['name']},",
             f"Congratulations! You have been shortlisted for the position of <b>{role}</b> at <b>{company_name}</b>.",
             f"Your AI Placement Score: <b>{s['ai_score']}%</b>",
             "Please check with your placement coordinator for further details about the interview schedule.",
             "Best of luck!"],
            color='#059669'
        )
        ok, _ = send_email_helper(s['email'], subject, html)
        if ok: sent += 1
        else: failed += 1
    return jsonify({'message': f'Sent: {sent}, Failed: {failed}', 'sent': sent, 'failed': failed})

@api.route('/email/send-welcome', methods=['POST'])
def send_welcome_email():
    d = request.get_json(force=True) or {}
    student_id = d.get('student_id')
    if not student_id:
        return jsonify({'error': 'Student ID required'}), 400
    conn = get_db()
    s = conn.execute("SELECT * FROM students WHERE id=?", (student_id,)).fetchone()
    conn.close()
    if not s or not s['email']:
        return jsonify({'error': 'Student not found or no email address'}), 404
    subject = "Welcome to PlaceAI — Your Placement Profile is Ready"
    html = build_email_html(
        "Your Placement Profile is Ready!",
        [f"Dear {s['name']},",
         "Welcome to PlaceAI! Your placement profile has been successfully created.",
         f"Your AI Placement Score: <b>{s['ai_score']}%</b>",
         f"Department: {s['department']} | CGPA: {s['cgpa']} | Batch: {s['batch']}",
         "Our AI will automatically match you with the best companies based on your profile.",
         "Keep your profile updated to improve your placement chances!"]
    )
    ok, msg = send_email_helper(s['email'], subject, html)
    if ok:
        return jsonify({'message': f'Welcome email sent to {s["email"]}'})
    return jsonify({'error': msg}), 500

@api.route('/email/send-custom', methods=['POST'])
def send_custom_email():
    d = request.get_json(force=True) or {}
    to_emails = d.get('to_emails', [])
    subject   = d.get('subject', '')
    message   = d.get('message', '')
    if not to_emails or not subject or not message:
        return jsonify({'error': 'Recipients, subject and message are required'}), 400
    html = build_email_html(subject, [message])
    sent, failed = 0, 0
    for email in to_emails:
        ok, _ = send_email_helper(email.strip(), subject, html)
        if ok: sent += 1
        else: failed += 1
    return jsonify({'message': f'Sent: {sent}, Failed: {failed}', 'sent': sent, 'failed': failed})

@api.route('/email/logs', methods=['GET'])
def email_logs():
    conn = get_db()
    rows = conn.execute("SELECT * FROM email_logs ORDER BY id DESC LIMIT 50").fetchall()
    conn.close()
    return jsonify({'logs': [dict(r) for r in rows]})

# ══════════════════════════════════════
#  STUDENT ENDPOINTS
# ══════════════════════════════════════

@api.route('/students', methods=['GET'])
def list_students():
    dept   = request.args.get('dept', '')
    status = request.args.get('status', '')
    batch  = request.args.get('batch', '')
    search = request.args.get('search', '')
    q = "SELECT * FROM students WHERE 1=1"
    p = []
    if dept:   q += " AND department=?";  p.append(dept)
    if status: q += " AND status=?";      p.append(status)
    if batch:  q += " AND batch=?";       p.append(batch)
    if search:
        q += " AND (name LIKE ? OR roll_number LIKE ? OR skills LIKE ? OR email LIKE ?)"
        p += [f'%{search}%'] * 4
    q += " ORDER BY ai_score DESC"
    conn = get_db()
    rows = conn.execute(q, p).fetchall()
    conn.close()
    return jsonify({'students': [dict(r) for r in rows]})

@api.route('/students', methods=['POST'])
def add_student():
    d = request.get_json(force=True) or {}
    if not d.get('name') or not d.get('roll_number'):
        return jsonify({'error': 'Name and roll number are required'}), 400
    score = compute_ai_score(d)
    conn = get_db()
    try:
        conn.execute("""INSERT INTO students
            (name,roll_number,email,phone,college,batch,department,cgpa,
             tenth_percent,twelfth_percent,backlogs,internships,certifications,
             projects,achievements,skills,communication,problem_solving,
             status,preferred_role,ai_score)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (d.get('name',''), d.get('roll_number',''),
             d.get('email',''), d.get('phone',''), d.get('college',''),
             d.get('batch',''), d.get('department',''),
             float(d.get('cgpa') or 0), float(d.get('tenth_percent') or 0),
             float(d.get('twelfth_percent') or 0), int(d.get('backlogs') or 0),
             int(d.get('internships') or 0), int(d.get('certifications') or 0),
             int(d.get('projects') or 0), d.get('achievements',''),
             d.get('skills',''), int(d.get('communication') or 3),
             int(d.get('problem_solving') or 3),
             d.get('status','eligible'), d.get('preferred_role',''), score))
        conn.commit()
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({'error': 'Roll number already exists'}), 400
    conn.close()
    return jsonify({'message': 'Student registered', 'ai_score': score}), 201

@api.route('/students/<int:sid>', methods=['GET'])
def get_student(sid):
    conn = get_db()
    row = conn.execute("SELECT * FROM students WHERE id=?", (sid,)).fetchone()
    conn.close()
    if row:
        return jsonify(dict(row))
    return jsonify({'error': 'Not found'}), 404

@api.route('/students/<int:sid>', methods=['DELETE'])
def del_student(sid):
    conn = get_db()
    conn.execute("DELETE FROM students WHERE id=?", (sid,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Deleted'})

# ══════════════════════════════════════
#  COMPANY ENDPOINTS
# ══════════════════════════════════════

@api.route('/companies', methods=['GET'])
def list_companies():
    conn = get_db()
    rows = conn.execute("SELECT * FROM companies ORDER BY id DESC").fetchall()
    conn.close()
    return jsonify({'companies': [dict(r) for r in rows]})

@api.route('/companies', methods=['POST'])
def add_company():
    d = request.get_json(force=True) or {}
    if not d.get('name'):
        return jsonify({'error': 'Company name required'}), 400
    conn = get_db()
    conn.execute("""INSERT INTO companies
        (name,industry,role,ctc,min_cgpa,eligible_dept,required_skills)
        VALUES(?,?,?,?,?,?,?)""",
        (d.get('name',''), d.get('industry',''), d.get('role',''),
         float(d.get('ctc') or 0), float(d.get('min_cgpa') or 6.0),
         d.get('eligible_dept',''), d.get('required_skills','')))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Company registered'}), 201

# ══════════════════════════════════════
#  AI MATCH
# ══════════════════════════════════════

@api.route('/match', methods=['GET'])
def match_students():
    min_cgpa   = float(request.args.get('min_cgpa', 0) or 0)
    dept       = request.args.get('dept', '')
    skills_raw = request.args.get('skills', '')
    req_skills = [s.strip().lower() for s in skills_raw.split(',') if s.strip()]
    q = "SELECT * FROM students WHERE cgpa>=? AND status!='not_eligible'"
    p = [min_cgpa]
    if dept:
        q += " AND department=?"; p.append(dept)
    q += " ORDER BY ai_score DESC LIMIT 20"
    conn = get_db()
    rows = conn.execute(q, p).fetchall()
    conn.close()
    students = [dict(r) for r in rows]
    for s in students:
        if req_skills:
            stu = [x.strip().lower() for x in (s.get('skills') or '').split(',')]
            matched = sum(1 for sk in req_skills if any(sk in ss for ss in stu))
            s['match_score'] = round(s['ai_score'] * (0.6 + 0.4 * matched / max(len(req_skills), 1)), 1)
        else:
            s['match_score'] = s['ai_score']
    students.sort(key=lambda x: x.get('match_score', 0), reverse=True)
    return jsonify({'students': students[:8]})

# ══════════════════════════════════════
#  STATS & ANALYTICS
# ══════════════════════════════════════

@api.route('/stats', methods=['GET'])
def stats():
    conn = get_db()
    total    = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    avg      = conn.execute("SELECT AVG(ai_score) FROM students").fetchone()[0]
    placed   = conn.execute("SELECT COUNT(*) FROM students WHERE status='placed'").fetchone()[0]
    cos      = conn.execute("SELECT COUNT(*) FROM companies").fetchone()[0]
    conn.close()
    return jsonify({
        'total_students': total,
        'avg_score': round(avg, 1) if avg else 0,
        'placed': placed,
        'total_companies': cos
    })

@api.route('/analytics', methods=['GET'])
def analytics():
    conn = get_db()
    depts = conn.execute("""
        SELECT department AS name, ROUND(AVG(ai_score),1) AS avg_score, COUNT(*) AS count
        FROM students WHERE department!='' GROUP BY department ORDER BY avg_score DESC
    """).fetchall()
    skill_rows = conn.execute(
        "SELECT skills FROM students WHERE skills!='' AND skills IS NOT NULL"
    ).fetchall()
    conn.close()
    sc = {}
    for r in skill_rows:
        for sk in (r['skills'] or '').split(','):
            sk = sk.strip()
            if sk:
                sc[sk] = sc.get(sk, 0) + 1
    top_skills = sorted([{'skill': k, 'count': v} for k, v in sc.items()], key=lambda x: -x['count'])[:8]
    return jsonify({'by_department': [dict(d) for d in depts], 'top_skills': top_skills})

@api.route('/top-students', methods=['GET'])
def top_students():
    limit = int(request.args.get('limit', 5) or 5)
    dept  = request.args.get('dept', '')
    conn  = get_db()
    if dept:
        rows = conn.execute(
            "SELECT * FROM students WHERE department=? ORDER BY ai_score DESC LIMIT ?",
            (dept, limit)
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM students ORDER BY ai_score DESC LIMIT ?",
            (limit,)
        ).fetchall()
    conn.close()
    return jsonify({'students': [dict(r) for r in rows]})
