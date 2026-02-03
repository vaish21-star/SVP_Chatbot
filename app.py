from flask import Flask, render_template, request, redirect, session, jsonify, send_file
from flask_mysqldb import MySQL
from fuzzywuzzy import process, fuzz
import json
import logging
import os
import uuid
import smtplib
import random
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "svp_secret"

# Upload configuration
UPLOAD_FOLDER = 'static/uploads'
# Allow images, common video formats and common document formats
ALLOWED_EXTENSIONS = {
    'png', 'jpg', 'jpeg', 'gif', 'bmp', 'webp',
    'mp4', 'mov', 'avi', 'mkv', 'webm', 'flv',
    'pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'txt', 'csv', 'zip', 'rar'
}
# Increase max upload size to allow videos (128MB)
app.config['MAX_CONTENT_LENGTH'] = 128 * 1024 * 1024  # 128MB max

# Email configuration
EMAIL_ADDRESS = 'aishu8114@gmail.com'  # Change this to your email
EMAIL_PASSWORD = 'wahg jrsb iopj hegx'    # Change this to your app-specific password
SMTP_SERVER = 'smtp.gmail.com'
SMTP_PORT = 587

# Create upload folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# logging
logging.basicConfig(level=logging.INFO)
app.logger.setLevel(logging.INFO)

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = 'Root@123'
app.config['MYSQL_DB'] = 'svp_chatbot'
app.config['MYSQL_CHARSET'] = 'utf8mb4'

mysql = MySQL(app)

# In-memory fallback answers when DB is unavailable
FALLBACK_QA = {
    'fees': 'The annual diploma fee is ₹15,000 (approx). For exact breakdown, contact accounts.',
    'courses': 'Courses: Civil, Mechanical, Electrical, Electronics, Computer Science.',
    'exams': 'Semester exams run per the board schedule; internals are scheduled by departments.',
    'holidays': 'Holidays are announced on the notice board and official calendar.'
}

def send_otp_email(email, otp):
    """Send OTP to user email"""
    try:
        msg = MIMEMultipart()
        msg['From'] = EMAIL_ADDRESS
        msg['To'] = email
        msg['Subject'] = 'SVP Chatbot - Password Reset OTP'
        
        body = f"""
        <html>
            <body style="font-family: Arial, sans-serif;">
                <h2>Password Reset Request</h2>
                <p>Your OTP for password reset is:</p>
                <h1 style="color: #667eea; letter-spacing: 5px;">{otp}</h1>
                <p>This OTP will expire in 10 minutes.</p>
                <p>If you didn't request this, please ignore this email.</p>
                <hr>
                <p><small>Sri Venkateshwara Polytechnic - Intelligent College Assistant</small></p>
            </body>
        </html>
        """
        
        msg.attach(MIMEText(body, 'html'))
        
        # Send email
        server = smtplib.SMTP(SMTP_SERVER, SMTP_PORT)
        server.starttls()
        server.login(EMAIL_ADDRESS, EMAIL_PASSWORD)
        server.send_message(msg)
        server.quit()
        
        return True
    except Exception as e:
        app.logger.error(f"Failed to send email: {str(e)}")
        return False

@app.route('/', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        cur = mysql.connection.cursor()
        cur.execute("SELECT * FROM users WHERE email=%s AND password=%s",(email,password))
        user = cur.fetchone()
        if user:
            session['user'] = user[1]
            return redirect('/chat')
        else:
            # Return 401 for invalid credentials
            return render_template('login.html'), 401
    return render_template('login.html')

@app.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        cur = mysql.connection.cursor()
        cur.execute(
            "INSERT INTO users(name,email,password) VALUES(%s,%s,%s)",
            (request.form['name'], request.form['email'], request.form['password'])
        )
        mysql.connection.commit()
        return redirect('/')
    return render_template('signup.html')

@app.route('/api/forgot-password', methods=['POST'])
def forgot_password():
    try:
        email = request.json.get('email', '').strip()
        
        if not email:
            return jsonify({'success': False, 'error': 'Email is required'}), 400
        
        # Check if user exists
        cur = mysql.connection.cursor()
        cur.execute("SELECT id FROM users WHERE email=%s", (email,))
        user = cur.fetchone()
        
        if not user:
            return jsonify({'success': False, 'error': 'Email not found'}), 404
        
        # Generate OTP
        otp = str(random.randint(100000, 999999))
        expires_at = datetime.now() + timedelta(minutes=10)
        
        # Save OTP to database
        cur.execute(
            "INSERT INTO password_reset(email, otp, expires_at) VALUES(%s, %s, %s)",
            (email, otp, expires_at)
        )
        mysql.connection.commit()
        
        # Send OTP via email
        if send_otp_email(email, otp):
            return jsonify({'success': True, 'message': 'OTP sent to your email'})
        else:
            return jsonify({'success': False, 'error': 'Failed to send OTP. Please check email configuration'}), 500
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/verify-otp', methods=['POST'])
def verify_otp():
    try:
        email = request.json.get('email', '').strip()
        otp = request.json.get('otp', '').strip()
        
        if not email or not otp:
            return jsonify({'success': False, 'error': 'Email and OTP are required'}), 400
        
        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT id FROM password_reset WHERE email=%s AND otp=%s AND expires_at > NOW() ORDER BY created_at DESC LIMIT 1",
            (email, otp)
        )
        result = cur.fetchone()
        
        if not result:
            return jsonify({'success': False, 'error': 'Invalid or expired OTP'}), 400
        
        return jsonify({'success': True, 'message': 'OTP verified'})
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/reset-password', methods=['POST'])
def reset_password():
    try:
        email = request.json.get('email', '').strip()
        otp = request.json.get('otp', '').strip()
        new_password = request.json.get('password', '').strip()
        
        if not email or not otp or not new_password:
            return jsonify({'success': False, 'error': 'All fields are required'}), 400
        
        if len(new_password) < 6:
            return jsonify({'success': False, 'error': 'Password must be at least 6 characters'}), 400
        
        cur = mysql.connection.cursor()
        
        # Verify OTP
        cur.execute(
            "SELECT id FROM password_reset WHERE email=%s AND otp=%s AND expires_at > NOW() ORDER BY created_at DESC LIMIT 1",
            (email, otp)
        )
        result = cur.fetchone()
        
        if not result:
            return jsonify({'success': False, 'error': 'Invalid or expired OTP'}), 400
        
        # Update password
        cur.execute("UPDATE users SET password=%s WHERE email=%s", (new_password, email))
        mysql.connection.commit()
        
        # Clean up OTP record
        cur.execute("DELETE FROM password_reset WHERE email=%s", (email,))
        mysql.connection.commit()
        
        return jsonify({'success': True, 'message': 'Password reset successfully'})
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Strong admin credentials
        ADMIN_USERNAME = 'admin'
        ADMIN_PASSWORD = 'Admin@SVP2026'  # Changed to a stronger password
        
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin'] = username
            return redirect('/admin/dashboard')
        else:
            return render_template('admin_login.html'), 401
    return render_template('admin_login.html')

@app.route('/admin/dashboard')
def admin_dashboard():
    if 'admin' not in session:
        return redirect('/admin/login')
    return render_template('admin_dashboard.html')

@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect('/admin/login')

@app.route('/admin/api/get-info', methods=['GET'])
def get_info():
    if 'admin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT id, question, answer FROM college_info")
        data = cur.fetchall()
        
        # Get statistics
        cur.execute("SELECT COUNT(*) FROM users")
        total_users = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM chat_history")
        total_messages = cur.fetchone()[0]
        
        info_list = [{'id': row[0], 'question': row[1], 'answer': row[2]} for row in data]
        
        return jsonify({
            'success': True,
            'info': info_list,
            'stats': {
                'users': total_users,
                'messages': total_messages
            }
        })
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/admin/api/update-info', methods=['POST'])
def update_info():
    if 'admin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        question = data.get('question', '').strip()
        answer = data.get('answer', '').strip()
        
        if not question or not answer:
            return jsonify({'success': False, 'error': 'Question and answer are required'}), 400
        
        cur = mysql.connection.cursor()
        
        # Check if question already exists
        cur.execute("SELECT id FROM college_info WHERE question=%s", (question,))
        existing = cur.fetchone()
        
        if existing:
            # Update existing
            cur.execute("UPDATE college_info SET answer=%s WHERE question=%s", (answer, question))
        else:
            # Insert new
            cur.execute("INSERT INTO college_info(question, answer) VALUES(%s, %s)", (question, answer))
        
        mysql.connection.commit()
        return jsonify({'success': True, 'message': 'Information saved successfully'})
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/admin/api/delete-info', methods=['POST'])
def delete_info():
    if 'admin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        info_id = data.get('id')
        
        if not info_id:
            return jsonify({'success': False, 'error': 'ID is required'}), 400
        
        cur = mysql.connection.cursor()
        cur.execute("DELETE FROM college_info WHERE id=%s", (info_id,))
        mysql.connection.commit()
        
        return jsonify({'success': True, 'message': 'Information deleted successfully'})
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/admin/api/upload-file', methods=['POST'])
def upload_file():
    if 'admin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    try:
        if 'files' not in request.files:
            return jsonify({'success': False, 'error': 'No files provided'}), 400

        files = request.files.getlist('files')
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()

        if not files or files[0].filename == '':
            return jsonify({'success': False, 'error': 'No files selected'}), 400

        uploaded_count = 0
        cur = mysql.connection.cursor()

        # Ensure files table exists
        cur.execute('''
            CREATE TABLE IF NOT EXISTS files(
                id INT AUTO_INCREMENT PRIMARY KEY,
                original_name VARCHAR(255),
                stored_name VARCHAR(255),
                mime_type VARCHAR(255),
                category VARCHAR(255),
                description TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        mysql.connection.commit()

        for file in files:
            if file and file.filename != '':
                if not allowed_file(file.filename):
                    continue

                orig = secure_filename(file.filename)
                stored = secure_filename(f"{uuid.uuid4()}_{orig}")
                filepath = os.path.join(UPLOAD_FOLDER, stored)
                file.save(filepath)

                mime = file.mimetype or ''
                cur.execute(
                    "INSERT INTO files(original_name, stored_name, mime_type, category, description) VALUES(%s,%s,%s,%s,%s)",
                    (orig, stored, mime, category, description)
                )
                uploaded_count += 1

        mysql.connection.commit()

        if uploaded_count == 0:
            return jsonify({'success': False, 'error': 'No valid files uploaded'}), 400

        return jsonify({'success': True, 'message': f'{uploaded_count} file(s) uploaded successfully', 'count': uploaded_count})
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/admin/api/get-files', methods=['GET'])
def get_files():
    if 'admin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    try:
        cur = mysql.connection.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS files(id INT AUTO_INCREMENT PRIMARY KEY, original_name VARCHAR(255), stored_name VARCHAR(255), mime_type VARCHAR(255), category VARCHAR(255), description TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        mysql.connection.commit()
        cur.execute("SELECT id, original_name, stored_name, mime_type, category, description, created_at FROM files ORDER BY created_at DESC")
        rows = cur.fetchall()

        files = [{'id': r[0], 'original_name': r[1], 'stored_name': r[2], 'mime_type': r[3], 'category': r[4], 'description': r[5], 'created_at': str(r[6])} for r in rows]

        return jsonify({'success': True, 'files': files})
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/download-file/<int:file_id>', methods=['GET'])
def download_file(file_id):
    # Allow download for logged-in users or admin
    if 'user' not in session and 'admin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT stored_name, original_name FROM files WHERE id=%s", (file_id,))
        result = cur.fetchone()

        if not result:
            return jsonify({'error': 'File not found'}), 404

        stored_name = result[0]
        original_name = result[1] or stored_name
        file_path = os.path.join(UPLOAD_FOLDER, stored_name)

        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found'}), 404

        return send_file(file_path, as_attachment=True, download_name=original_name)
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'error': str(e)}), 500


@app.route('/api/files', methods=['GET'])
def api_files():
    # Return list of uploaded files for logged-in students
    if 'user' not in session and 'admin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    try:
        cur = mysql.connection.cursor()
        cur.execute("CREATE TABLE IF NOT EXISTS files(id INT AUTO_INCREMENT PRIMARY KEY, original_name VARCHAR(255), stored_name VARCHAR(255), mime_type VARCHAR(255), category VARCHAR(255), description TEXT, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        mysql.connection.commit()
        cur.execute("SELECT id, original_name, stored_name, mime_type, category, description, created_at FROM files ORDER BY created_at DESC")
        rows = cur.fetchall()

        files = []
        for r in rows:
            fid = r[0]
            files.append({
                'id': fid,
                'original_name': r[1],
                'mime_type': r[3],
                'category': r[4],
                'description': r[5],
                'created_at': str(r[6]),
                'download_url': f"/download-file/{fid}"
            })

        return jsonify({'success': True, 'files': files})
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/admin/api/delete-file', methods=['POST'])
def delete_file():
    if 'admin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401

    try:
        data = request.get_json()
        file_id = data.get('id')

        if not file_id:
            return jsonify({'success': False, 'error': 'ID is required'}), 400

        cur = mysql.connection.cursor()
        cur.execute("SELECT stored_name FROM files WHERE id=%s", (file_id,))
        result = cur.fetchone()

        if result:
            filepath = os.path.join(UPLOAD_FOLDER, result[0])
            if os.path.exists(filepath):
                os.remove(filepath)

        cur.execute("DELETE FROM files WHERE id=%s", (file_id,))
        mysql.connection.commit()

        return jsonify({'success': True, 'message': 'File deleted successfully'})
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/admin/api/upload-photo', methods=['POST'])
def upload_photo():
    if 'admin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        if 'photos' not in request.files:
            return jsonify({'success': False, 'error': 'No photos provided'}), 400
        
        files = request.files.getlist('photos')
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        
        if not category:
            return jsonify({'success': False, 'error': 'Category is required'}), 400
        
        if not files or files[0].filename == '':
            return jsonify({'success': False, 'error': 'No files selected'}), 400
        
        uploaded_count = 0
        cur = mysql.connection.cursor()
        
        # Process each file
        for file in files:
            if file and file.filename != '':
                if not allowed_file(file.filename):
                    continue
                
                # Generate unique filename
                filename = secure_filename(f"{uuid.uuid4()}_{file.filename}")
                filepath = os.path.join(UPLOAD_FOLDER, filename)
                file.save(filepath)
                
                # Save to database
                cur.execute(
                    "INSERT INTO photos(category, photo_path, description) VALUES(%s, %s, %s)",
                    (category, filename, description)
                )
                uploaded_count += 1
        
        mysql.connection.commit()
        
        if uploaded_count == 0:
            return jsonify({'success': False, 'error': 'No valid image files uploaded'}), 400
        
        return jsonify({'success': True, 'message': f'{uploaded_count} photo(s) uploaded successfully', 'count': uploaded_count})
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/admin/api/get-photos', methods=['GET'])
def get_photos():
    if 'admin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT id, category, photo_path, description FROM photos ORDER BY created_at DESC")
        data = cur.fetchall()
        
        photos = [{'id': row[0], 'category': row[1], 'photo_path': row[2], 'description': row[3]} for row in data]
        
        return jsonify({'success': True, 'photos': photos})
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/download-photo/<int:photo_id>', methods=['GET'])
def download_photo(photo_id):
    try:
        cur = mysql.connection.cursor()
        cur.execute("SELECT photo_path, category FROM photos WHERE id=%s", (photo_id,))
        result = cur.fetchone()
        
        if not result:
            return jsonify({'error': 'Photo not found'}), 404
        
        photo_path = result[0]
        category = result[1]
        file_path = os.path.join(UPLOAD_FOLDER, photo_path)
        
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found'}), 404
        
        # Get file extension
        file_ext = os.path.splitext(photo_path)[1]
        download_filename = f"{category}{file_ext}"
        
        return send_file(file_path, as_attachment=True, download_name=download_filename)
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'error': str(e)}), 500

@app.route('/admin/api/delete-photo', methods=['POST'])
def delete_photo():
    if 'admin' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        data = request.get_json()
        photo_id = data.get('id')
        
        if not photo_id:
            return jsonify({'success': False, 'error': 'ID is required'}), 400
        
        cur = mysql.connection.cursor()
        cur.execute("SELECT photo_path FROM photos WHERE id=%s", (photo_id,))
        result = cur.fetchone()
        
        if result:
            filepath = os.path.join(UPLOAD_FOLDER, result[0])
            if os.path.exists(filepath):
                os.remove(filepath)
        
        cur.execute("DELETE FROM photos WHERE id=%s", (photo_id,))
        mysql.connection.commit()
        
        return jsonify({'success': True, 'message': 'Photo deleted successfully'})
    except Exception as e:
        app.logger.error(str(e))
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/chat')
def chat():
    if 'user' not in session:
        return redirect('/')
    # Do not preload previous conversations here; conversations are saved as threads.
    return render_template('chat.html', user=session['user'], history=[])


def simple_intent(msg):
    msg_l = msg.lower()
    if any(w in msg_l for w in ['photo', 'pic', 'picture', 'image', 'photo']):
        return 'photos'
    if any(w in msg_l for w in ['document', 'documents', 'file', 'files', 'result', 'results', 'pdf', 'download']):
        return 'documents'
    if any(w in msg_l for w in ['fee', 'fees', 'tuition', 'hostel', 'exam fee']):
        return 'fees'
    if any(w in msg_l for w in ['course', 'branch', 'department', 'engineering', 'diploma']):
        return 'courses'
    if any(w in msg_l for w in ['exam', 'timetable', 'internal', 'internals', 'semester']):
        return 'exams'
    if any(w in msg_l for w in ['holiday', 'holidays', 'working day', 'work day']):
        return 'holidays'
    if any(w in msg_l for w in ['scholar', 'scholarship', 'deadline']):
        return 'scholarships'
    return None

@app.route('/ask', methods=['POST'])
def ask():
    try:
        if 'user' not in session:
            return jsonify({'error':'not_logged_in','message':'Please login first.'}), 401

        msg = request.json.get('message','').strip().lower()
        if not msg:
            return jsonify({'reply':'Please enter a message.'})

        user = session['user']

        cur = mysql.connection.cursor()
        # Ensure chat_history table exists with photos_data column
        cur.execute("CREATE TABLE IF NOT EXISTS chat_history(id INT AUTO_INCREMENT PRIMARY KEY, user VARCHAR(255), message TEXT, sender VARCHAR(10), photos_data LONGTEXT)")
        mysql.connection.commit()
        cur.execute("INSERT INTO chat_history(user,message,sender) VALUES(%s,%s,'user')",(user,msg))
        mysql.connection.commit()
        # quick greetings
        if any(g in msg for g in ['hi','hello','hey','hii','helo']):
            reply = "Hello 😊 How can I help you today? You can ask about courses, fees, exams, holidays, or contacts."
        else:
            # handle pending follow-up state
            pending = session.get('pending')
            if pending == 'fees':
                # user is answering the follow-up about which fee
                if any(k in msg for k in ['tuition','tuition fee']):
                    cur.execute("SELECT answer FROM college_info WHERE question LIKE %s", ("%tuition%",))
                    row = cur.fetchone()
                    reply = row[0] if row else "Tuition fee details are available at the accounts office. Do you want contact details?"
                    session.pop('pending', None)
                elif any(k in msg for k in ['hostel']):
                    cur.execute("SELECT answer FROM college_info WHERE question LIKE %s", ("%hostel%",))
                    row = cur.fetchone()
                    reply = row[0] if row else "Hostel fee details are managed by the hostel office. Need contact info?"
                    session.pop('pending', None)
                elif any(k in msg for k in ['exam']):
                    cur.execute("SELECT answer FROM college_info WHERE question LIKE %s", ("%exam%",))
                    row = cur.fetchone()
                    reply = row[0] if row else "Exam fee dates are announced by the exam cell. Want the timetable info?"
                    session.pop('pending', None)
                else:
                    reply = "Which fee are you asking about — tuition, exam, or hostel?"
            else:
                # intent detection + fuzzy match
                intent = simple_intent(msg)
                cur.execute("SELECT question,answer FROM college_info")
                data = cur.fetchall()
                questions = [q[0] for q in data]
                best = None
                if questions:
                    best = process.extractOne(msg, questions, scorer=fuzz.token_set_ratio)

                handled = False
                if best and best[1] > 70:
                    # return matched answer
                    mapping = {q[0]: q[1] for q in data}
                    reply = mapping.get(best[0], "Sorry, I couldn't find a suitable answer.")
                    handled = True
                else:
                    # If no Q&A match, try to find matching files (documents, results, etc.)
                    cur.execute("SELECT id, original_name, stored_name, mime_type, category, description FROM files ORDER BY created_at DESC")
                    files_list = cur.fetchall()
                    
                    if files_list:
                        # Fuzzy match on file names, categories, and descriptions
                        file_names = [f[1] or "" for f in files_list]
                        file_categories = [f[4] or "" for f in files_list]
                        all_searchable = file_names + file_categories
                        
                        # Try to find best match with fuzzy scoring
                        best_file_match = None
                        if all_searchable:
                            best_file_match = process.extractOne(msg, all_searchable, scorer=fuzz.token_set_ratio)
                        
                        # Also check for exact substring matches (more reliable)
                        msg_lower = msg.lower()
                        exact_matches = []
                        for i, file in enumerate(files_list):
                            file_id = file[0]
                            original_name = (file[1] or "").lower()
                            category = (file[4] or "").lower()
                            description = (file[5] or "").lower()
                            
                            # Extract key words (longer than 2 chars) from message
                            words = [w for w in msg_lower.split() if len(w) > 2]
                            
                            # Check for word matches
                            for word in words:
                                if word in original_name or word in category or word in description:
                                    exact_matches.append({
                                        'id': file_id,
                                        'name': file[1],
                                        'mime_type': file[3],
                                        'category': file[4],
                                        'description': file[5],
                                        'download_url': f"/download-file/{file_id}",
                                        'score': 100
                                    })
                                    break
                        
                        # Use exact matches if found, otherwise try fuzzy match
                        if exact_matches:
                            filtered_files = exact_matches
                            reply_text = f"Found {len(filtered_files)} document(s) for you! 📄"
                            files_json = json.dumps(filtered_files)
                            cur.execute("INSERT INTO chat_history(user,message,sender,photos_data) VALUES(%s,%s,'bot',%s)",(user,reply_text,files_json))
                            mysql.connection.commit()
                            return jsonify({"reply": reply_text, "files": filtered_files})
                        elif best_file_match and best_file_match[1] > 60:
                            # Fuzzy match found above threshold
                            matched_name = best_file_match[0]
                            matching_files = [f for f in files_list if f[1] == matched_name or f[4] == matched_name]
                            if matching_files:
                                filtered_files = [{
                                    'id': f[0],
                                    'name': f[1],
                                    'mime_type': f[3],
                                    'category': f[4],
                                    'description': f[5],
                                    'download_url': f"/download-file/{f[0]}"
                                } for f in matching_files]
                                reply_text = f"Found {len(filtered_files)} document(s) for you! 📄"
                                files_json = json.dumps(filtered_files)
                                cur.execute("INSERT INTO chat_history(user,message,sender,photos_data) VALUES(%s,%s,'bot',%s)",(user,reply_text,files_json))
                                mysql.connection.commit()
                                return jsonify({"reply": reply_text, "files": filtered_files})
                
                # If we get here and intent is documents, handle it
                if handled:
                    pass
                elif intent == 'documents':
                    # Fetch files from database
                    cur.execute("SELECT id, original_name, stored_name, mime_type, category, description FROM files ORDER BY created_at DESC")
                    files_list = cur.fetchall()
                    
                    if files_list:
                        # Filter files based on user message keywords
                        filtered_files = []
                        msg_lower = msg.lower()
                        
                        for file in files_list:
                            file_id = file[0]
                            original_name = (file[1] or "").lower()
                            category = (file[4] or "").lower()
                            description = (file[5] or "").lower()
                            
                            # Check if any keyword from message matches file name, category or description
                            words = [w for w in msg_lower.split() if len(w) > 2]
                            match = False
                            for word in words:
                                if word in original_name or word in category or word in description:
                                    match = True
                                    break
                            
                            if match or not words:  # Show all if no specific keywords
                                filtered_files.append({
                                    'id': file_id,
                                    'name': file[1],
                                    'mime_type': file[3],
                                    'category': file[4],
                                    'description': file[5],
                                    'download_url': f"/download-file/{file_id}"
                                })
                        
                        # Save bot message to history with files data
                        reply_text = f"Found {len(filtered_files)} document(s) for you! 📄"
                        files_json = json.dumps(filtered_files)
                        cur.execute("INSERT INTO chat_history(user,message,sender,photos_data) VALUES(%s,%s,'bot',%s)",(user,reply_text,files_json))
                        mysql.connection.commit()
                        
                        return jsonify({"reply": reply_text, "files": filtered_files})
                    else:
                        reply = "Sorry, no documents available at the moment. Please check back later!"
                elif intent == 'photos':
                    # Fetch photos from database and filter based on user query
                    cur.execute("SELECT id, category, photo_path, description FROM photos ORDER BY created_at DESC")
                    photos = cur.fetchall()
                    
                    if photos:
                        # Filter photos based on user message keywords
                        filtered_photos = []
                        msg_lower = msg.lower()
                        
                        for photo in photos:
                            photo_id = photo[0]
                            category = photo[1].lower() if photo[1] else ""
                            description = (photo[3] or "").lower()
                            
                            # Check if any keyword from the message matches category or description
                            words = [w for w in msg_lower.split() if len(w) > 2]  # Filter short words
                            for word in words:
                                if word in category or word in description:
                                    filtered_photos.append({
                                        'id': photo_id,
                                        'category': photo[1],
                                        'path': f"/static/uploads/{photo[2]}",
                                        'description': photo[3]
                                    })
                                    break
                        
                        # If no matches found, show all photos
                        if not filtered_photos:
                            filtered_photos = [{
                                'id': photo[0],
                                'category': photo[1],
                                'path': f"/static/uploads/{photo[2]}",
                                'description': photo[3]
                            } for photo in photos]
                        
                        # Save bot message to history with photos data
                        reply_text = f"Found {len(filtered_photos)} photo(s) for you! 📸" if len(filtered_photos) < len(photos) else "Here are all campus photos! 📸"
                        photos_json = json.dumps(filtered_photos)
                        cur.execute("INSERT INTO chat_history(user,message,sender,photos_data) VALUES(%s,%s,'bot',%s)",(user,reply_text,photos_json))
                        mysql.connection.commit()
                        
                        return jsonify({"reply": reply_text, "photos": filtered_photos})
                    else:
                        reply = "Sorry, no photos available at the moment. Please check back later!"
                elif intent == 'fees':
                    session['pending'] = 'fees'
                    reply = "Which fee are you asking about — tuition, exam, or hostel?"
                elif intent:
                    # try to find a related Q&A
                    candidates = [q for q in data if intent in q[0].lower() or intent in q[1].lower()]
                    if candidates:
                        reply = candidates[0][1]
                    else:
                        reply = f"I can help with {intent}. Could you please clarify your question?"
                else:
                    # fallback friendly reply
                    reply = "Sorry, I couldn't understand that 😅 Please ask about courses, fees, exams, holidays, or contact details."

        cur.execute("INSERT INTO chat_history(user,message,sender) VALUES(%s,%s,'bot')",(user,reply))
        mysql.connection.commit()

        return jsonify({"reply": reply})
    except Exception as e:
        app.logger.exception('Error in /ask')
        # Try to respond with in-memory fallback answers when DB is down
        try:
            msg = request.json.get('message','').strip().lower()
        except Exception:
            msg = ''

        if any(g in msg for g in ['hi','hello','hey','hii','helo']):
            reply = "Hello 😊 How can I help you today? You can ask about courses, fees, exams, holidays, or contacts."
            return jsonify({'reply': reply})

        intent = simple_intent(msg) if msg else None
        if intent and intent in FALLBACK_QA:
            return jsonify({'reply': FALLBACK_QA[intent]})

        # final generic fallback
        return jsonify({'reply': "Sorry, I'm temporarily unable to reach the database. Try again later or ask general questions like 'courses' or 'fees'."})


@app.route('/api/threads')
def api_threads():
    user = session.get('user')
    cur = mysql.connection.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS threads(id INT AUTO_INCREMENT PRIMARY KEY, user_email VARCHAR(255), name VARCHAR(255), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    cur.execute("CREATE TABLE IF NOT EXISTS thread_messages(id INT AUTO_INCREMENT PRIMARY KEY, thread_id INT, message TEXT, sender VARCHAR(10), photos_data LONGTEXT)")
    mysql.connection.commit()
    cur.execute("SELECT id, name, created_at FROM threads WHERE user_email=%s ORDER BY created_at DESC", (user,))
    rows = cur.fetchall()
    threads = [{'id': r[0], 'name': r[1], 'created_at': str(r[2])} for r in rows]
    return jsonify({'threads': threads})


@app.route('/save_thread', methods=['POST'])
def save_thread():
    user = session.get('user')
    name = request.json.get('name') or None
    cur = mysql.connection.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS threads(id INT AUTO_INCREMENT PRIMARY KEY, user_email VARCHAR(255), name VARCHAR(255), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
    cur.execute("CREATE TABLE IF NOT EXISTS thread_messages(id INT AUTO_INCREMENT PRIMARY KEY, thread_id INT, message TEXT, sender VARCHAR(10), photos_data LONGTEXT)")
    mysql.connection.commit()
    # if no name provided, generate from timestamp and first words
    if not name:
        import datetime
        name = 'Conversation ' + datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
    cur.execute("INSERT INTO threads(user_email,name) VALUES(%s,%s)", (user, name))
    mysql.connection.commit()
    thread_id = cur.lastrowid
    cur.execute("SELECT message, sender, photos_data FROM chat_history WHERE user=%s ORDER BY id", (user,))
    rows = cur.fetchall()
    for r in rows:
        cur.execute("INSERT INTO thread_messages(thread_id,message,sender,photos_data) VALUES(%s,%s,%s,%s)", (thread_id, r[0], r[1], r[2]))
    mysql.connection.commit()
    # after saving, clear chat_history for the user so chat page starts fresh
    cur.execute("DELETE FROM chat_history WHERE user=%s", (user,))
    mysql.connection.commit()
    return jsonify({'status':'ok', 'thread_id': thread_id})


@app.route('/autosave_thread', methods=['POST'])
def autosave_thread():
    if 'user' not in session:
        return jsonify({'error':'not_logged_in'}), 401
    user = session['user']
    name = request.json.get('name') if request.is_json else None
    cur = mysql.connection.cursor()
    try:
        cur.execute("CREATE TABLE IF NOT EXISTS threads(id INT AUTO_INCREMENT PRIMARY KEY, user_email VARCHAR(255), name VARCHAR(255), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)")
        cur.execute("CREATE TABLE IF NOT EXISTS thread_messages(id INT AUTO_INCREMENT PRIMARY KEY, thread_id INT, message TEXT, sender VARCHAR(10), photos_data LONGTEXT)")
        mysql.connection.commit()

        cur.execute("SELECT message, sender, photos_data FROM chat_history WHERE user=%s ORDER BY id", (user,))
        rows = cur.fetchall()
        if not rows:
            return jsonify({'status':'empty'})

        thread_id = session.get('autosave_thread')
        # validate existing autosave thread belongs to user
        if thread_id:
            cur.execute("SELECT id FROM threads WHERE id=%s AND user_email=%s", (thread_id, user))
            if not cur.fetchone():
                thread_id = None

        if not thread_id:
            import datetime
            name = name or ('Auto - ' + datetime.datetime.now().strftime('%Y-%m-%d %H:%M'))
            cur.execute("INSERT INTO threads(user_email,name) VALUES(%s,%s)", (user, name))
            mysql.connection.commit()
            thread_id = cur.lastrowid
            session['autosave_thread'] = thread_id
        else:
            # clear previous messages for update
            cur.execute("DELETE FROM thread_messages WHERE thread_id=%s", (thread_id,))

        for r in rows:
            cur.execute("INSERT INTO thread_messages(thread_id,message,sender,photos_data) VALUES(%s,%s,%s,%s)", (thread_id, r[0], r[1], r[2]))
        mysql.connection.commit()
        return jsonify({'status':'ok','thread_id':thread_id})
    except Exception:
        app.logger.exception('autosave failed')
        return jsonify({'error':'server_error'}), 500


@app.route('/load_thread/<int:thread_id>')
def load_thread(thread_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT message, sender, photos_data FROM thread_messages WHERE thread_id=%s ORDER BY id", (thread_id,))
    rows = cur.fetchall()
    messages = []
    for r in rows:
        msg_dict = {'message': r[0], 'sender': r[1]}
        if r[2]:  # If photos_data exists
            try:
                data = json.loads(r[2])
                # Check if it's photos or files based on structure
                if isinstance(data, list) and len(data) > 0:
                    if 'path' in data[0]:
                        msg_dict['photos'] = data
                    elif 'download_url' in data[0]:
                        msg_dict['files'] = data
            except:
                pass
        messages.append(msg_dict)
    return jsonify({'messages': messages})


@app.route('/new_chat', methods=['POST'])
def new_chat():
    if 'user' not in session:
        return jsonify({'error':'not_logged_in'}), 401
    user = session['user']
    try:
        cur = mysql.connection.cursor()
        cur.execute("DELETE FROM chat_history WHERE user=%s", (user,))
        mysql.connection.commit()
        return jsonify({'status':'ok'})
    except Exception:
        app.logger.exception('Failed to start new chat')
        return jsonify({'error':'server_error'}), 500


@app.route('/delete_thread/<int:thread_id>', methods=['POST'])
def delete_thread(thread_id):
    if 'user' not in session:
        return jsonify({'error':'not_logged_in'}), 401
    user = session['user']
    try:
        cur = mysql.connection.cursor()
        # ensure thread belongs to user
        cur.execute("SELECT id FROM threads WHERE id=%s AND user_email=%s", (thread_id, user))
        if not cur.fetchone():
            return jsonify({'error':'not_found'}), 404
        cur.execute("DELETE FROM thread_messages WHERE thread_id=%s", (thread_id,))
        cur.execute("DELETE FROM threads WHERE id=%s", (thread_id,))
        mysql.connection.commit()
        return jsonify({'status':'ok'})
    except Exception:
        app.logger.exception('Failed to delete thread')
        return jsonify({'error':'server_error'}), 500

@app.route('/logout')
def logout():
    # Auto-save current conversation into a thread before logout
    user = session.get('user')
    try:
        if user:
            cur = mysql.connection.cursor()
            cur.execute("SELECT message, sender, photos_data FROM chat_history WHERE user=%s ORDER BY id", (user,))
            rows = cur.fetchall()
            if rows:
                # create thread
                import datetime
                name = 'Conversation ' + datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
                cur.execute("INSERT INTO threads(user_email,name) VALUES(%s,%s)", (user, name))
                mysql.connection.commit()
                thread_id = cur.lastrowid
                for r in rows:
                    cur.execute("INSERT INTO thread_messages(thread_id,message,sender,photos_data) VALUES(%s,%s,%s,%s)", (thread_id, r[0], r[1], r[2]))
                mysql.connection.commit()
                cur.execute("DELETE FROM chat_history WHERE user=%s", (user,))
                mysql.connection.commit()
    except Exception:
        app.logger.exception('Failed to auto-save on logout')
    session.clear()
    return redirect('/')

if __name__ == "__main__":
    app.run(debug=False)
