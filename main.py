"""
EduPilot - Flask app with SQLite database integration
"""

import sqlite3
import os
import uuid
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, g, jsonify
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

# Import Gemini integration (optional)
try:
    from gemini_integration import (
        is_gemini_available,
        generate_personalized_content,
        generate_quiz_question,
        get_ai_tutoring_assistance,
        generate_study_plan
    )
    GEMINI_ENABLED = True
except ImportError:
    GEMINI_ENABLED = False
    print("Note: Gemini integration not available. Install google-generativeai to enable AI features.")

app = Flask(__name__)
app.secret_key = 'edupilot-demo-secret-key-change-in-production'  # TODO: Use environment variable in production

# Database configuration
DATABASE = 'edupilot.db'

# Authentication helper functions
def login_required(f):
    """Decorator to require login for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def onboarding_required(f):
    """Decorator to require onboarding completion for routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if not session.get('onboarded'):
            return redirect(url_for('onboarding'))
        return f(*args, **kwargs)
    return decorated_function

def get_current_user():
    """Get current logged-in user data"""
    if 'user_id' not in session:
        return None
    
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))
    user = cursor.fetchone()
    return user

def get_db():
    """Get database connection"""
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row  # Return rows as dictionaries
    return db

@app.teardown_appcontext
def close_db(exception):
    """Close database connection"""
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    """Initialize database with schema"""
    with app.app_context():
        db = get_db()
        cursor = db.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                onboarded BOOLEAN DEFAULT 0
            )
        ''')
        
        # Onboarding table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS onboarding (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                learning_style TEXT NOT NULL,
                subject TEXT NOT NULL,
                topic TEXT NOT NULL,
                difficulty_level TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # Curriculum days table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS curriculum_days (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day_number INTEGER UNIQUE NOT NULL,
                topic TEXT NOT NULL,
                summary TEXT NOT NULL,
                video_url TEXT,
                recorded_url TEXT,
                live_info TEXT
            )
        ''')
        
        # Quiz questions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS quiz_questions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                curriculum_day_id INTEGER NOT NULL,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                FOREIGN KEY (curriculum_day_id) REFERENCES curriculum_days(id) ON DELETE CASCADE
            )
        ''')
        
        # User progress table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS user_progress (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                curriculum_day_id INTEGER NOT NULL,
                completed BOOLEAN DEFAULT 0,
                completed_at TIMESTAMP,
                UNIQUE(user_id, curriculum_day_id),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (curriculum_day_id) REFERENCES curriculum_days(id) ON DELETE CASCADE
            )
        ''')
        
        db.commit()
        
        # Seed curriculum data if not exists
        seed_curriculum_data(cursor, db)

def seed_curriculum_data(cursor, db):
    """Seed curriculum data into database"""
    # Check if curriculum already exists
    cursor.execute('SELECT COUNT(*) as count FROM curriculum_days')
    if cursor.fetchone()['count'] > 0:
        return  # Already seeded
    
    topics = [
        "Introduction to Python Basics",
        "Variables and Data Types",
        "Control Flow: If/Else",
        "Loops: For and While",
        "Functions and Parameters",
        "Lists and List Methods",
        "Dictionaries and Sets",
        "String Manipulation",
        "File Handling",
        "Error Handling with Try/Except",
        "Object-Oriented Programming Basics",
        "Classes and Objects",
        "Inheritance and Polymorphism",
        "Modules and Packages",
        "Working with JSON",
        "API Requests with Requests Library",
        "Web Scraping Basics",
        "Database Connections",
        "SQL Basics",
        "Flask Web Framework",
        "Flask Routes and Templates",
        "Flask Forms and Validation",
        "User Authentication",
        "RESTful APIs",
        "Testing with pytest",
        "Version Control with Git",
        "Deployment Basics",
        "Performance Optimization",
        "Security Best Practices",
        "Final Project: Build a Web App"
    ]
    
    summaries = [
        "Get started with Python programming fundamentals",
        "Learn about different data types and variable assignment",
        "Master conditional statements for decision making",
        "Understand iteration with loops",
        "Create reusable code blocks with functions",
        "Work with ordered collections of items",
        "Store and retrieve data using key-value pairs",
        "Manipulate and format text strings",
        "Read from and write to files",
        "Handle errors gracefully in your code",
        "Introduction to OOP concepts",
        "Create and use classes in Python",
        "Extend functionality through inheritance",
        "Organize code into reusable modules",
        "Parse and generate JSON data",
        "Make HTTP requests to APIs",
        "Extract data from web pages",
        "Connect to databases",
        "Write SQL queries",
        "Build web applications with Flask",
        "Create routes and render templates",
        "Handle form submissions",
        "Implement user login and sessions",
        "Design RESTful API endpoints",
        "Write and run tests",
        "Track changes with Git",
        "Deploy applications to production",
        "Improve code efficiency",
        "Secure your applications",
        "Apply all concepts in a real project"
    ]
    
    for day in range(1, 31):
        # Insert curriculum day
        cursor.execute('''
            INSERT INTO curriculum_days (day_number, topic, summary, video_url, recorded_url, live_info)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            day,
            topics[day - 1],
            summaries[day - 1],
            'https://www.youtube.com/embed/dQw4w9WgXcQ',  # Sample YouTube embed URL
            '/static/sample_recorded.pdf',
            f'Live session scheduled for Day {day} at 6:00 PM EST. Join via Zoom link provided in email.'
        ))
        
        # Get the inserted curriculum day ID
        curriculum_day_id = cursor.lastrowid
        
        # Insert quiz questions
        cursor.execute('''
            INSERT INTO quiz_questions (curriculum_day_id, question, answer)
            VALUES (?, ?, ?)
        ''', (
            curriculum_day_id,
            f'What is the main concept covered in Day {day}?',
            f'The main concept is {topics[day - 1].lower()}.'
        ))
        
        cursor.execute('''
            INSERT INTO quiz_questions (curriculum_day_id, question, answer)
            VALUES (?, ?, ?)
        ''', (
            curriculum_day_id,
            f'How would you apply this knowledge?',
            'Practice by building small projects and solving coding challenges.'
        ))
    
    db.commit()

def get_curriculum_day(day_number):
    """Get curriculum day data with quiz questions"""
    db = get_db()
    cursor = db.cursor()
    
    # Get curriculum day
    cursor.execute('SELECT * FROM curriculum_days WHERE day_number = ?', (day_number,))
    day_row = cursor.fetchone()
    
    if not day_row:
        return None
    
    # Get quiz questions
    cursor.execute('SELECT question, answer FROM quiz_questions WHERE curriculum_day_id = ?', (day_row['id'],))
    quiz_rows = cursor.fetchall()
    
    return {
        'id': day_row['id'],
        'day_number': day_row['day_number'],
        'topic': day_row['topic'],
        'summary': day_row['summary'],
        'modes': ['Video', 'Recorded', 'Live'],
        'video_url': day_row['video_url'],
        'recorded_url': day_row['recorded_url'],
        'live_info': day_row['live_info'],
        'quiz': [{'question': q['question'], 'answer': q['answer']} for q in quiz_rows]
    }

def get_all_curriculum_days():
    """Get all curriculum days"""
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT day_number FROM curriculum_days ORDER BY day_number')
    days = [row['day_number'] for row in cursor.fetchall()]
    return days

def get_user_progress(user_id):
    """Get user's progress for all curriculum days"""
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''
        SELECT cd.day_number, up.completed
        FROM curriculum_days cd
        LEFT JOIN user_progress up ON cd.id = up.curriculum_day_id AND up.user_id = ?
        ORDER BY cd.day_number
    ''', (user_id,))
    return {row['day_number']: bool(row['completed']) for row in cursor.fetchall()}

def mark_day_complete(user_id, day_number):
    """Mark a curriculum day as complete for a user"""
    db = get_db()
    cursor = db.cursor()
    
    # Get curriculum day ID
    cursor.execute('SELECT id FROM curriculum_days WHERE day_number = ?', (day_number,))
    day_row = cursor.fetchone()
    if not day_row:
        return False
    
    curriculum_day_id = day_row['id']
    
    # Insert or update progress
    cursor.execute('''
        INSERT INTO user_progress (user_id, curriculum_day_id, completed, completed_at)
        VALUES (?, ?, 1, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id, curriculum_day_id) 
        DO UPDATE SET completed = 1, completed_at = CURRENT_TIMESTAMP
    ''', (user_id, curriculum_day_id))
    
    db.commit()
    return True

# Initialize database on app start
if not os.path.exists(DATABASE):
    init_db()
else:
    # Ensure database is initialized (in case schema changed)
    with app.app_context():
        init_db()

@app.route('/')
def index():
    """Landing page"""
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page with authentication"""
    # If already logged in, redirect to dashboard
    if 'user_id' in session:
        if session.get('onboarded'):
            return redirect(url_for('dashboard'))
        else:
            return redirect(url_for('onboarding'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        remember_me = request.form.get('remember') == 'on'
        
        if not email or not password:
            return render_template('login.html', error='Please fill in all fields')
        
        db = get_db()
        cursor = db.cursor()
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        user = cursor.fetchone()
        
        if user and check_password_hash(user['password_hash'], password):
            # Set session
            session['user_id'] = user['id']
            session['user_email'] = user['email']
            session['onboarded'] = bool(user['onboarded'])
            
            # Set permanent session if "remember me" is checked
            if remember_me:
                session.permanent = True
                app.permanent_session_lifetime = timedelta(days=30)  # 30 days
            
            # Redirect based on onboarding status
            if session['onboarded']:
                return redirect(url_for('dashboard'))
            else:
                return redirect(url_for('onboarding'))
        else:
            return render_template('login.html', error='Invalid email or password')
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    """Signup page with user registration"""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not email or not password:
            return render_template('signup.html', error='Please fill in all required fields')
        
        if password != confirm_password:
            return render_template('signup.html', error='Passwords do not match')
        
        if len(password) < 6:
            return render_template('signup.html', error='Password must be at least 6 characters')
        
        db = get_db()
        cursor = db.cursor()
        
        # Check if user already exists
        cursor.execute('SELECT id FROM users WHERE email = ?', (email,))
        if cursor.fetchone():
            return render_template('signup.html', error='Email already registered')
        
        # Create new user
        password_hash = generate_password_hash(password)
        cursor.execute('''
            INSERT INTO users (email, password_hash, onboarded)
            VALUES (?, ?, 0)
        ''', (email, password_hash))
        db.commit()
        
        # Set session
        user_id = cursor.lastrowid
        session['user_id'] = user_id
        session['user_email'] = email
        session['onboarded'] = False
        
        return redirect(url_for('onboarding'))
    
    return render_template('signup.html')

@app.route('/onboarding', methods=['GET', 'POST'])
@login_required
def onboarding():
    """Onboarding page to collect user preferences"""
    # If user already completed onboarding, redirect to dashboard
    if session.get('onboarded'):
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        learning_style = request.form.get('learning_style', '').strip()
        subject = request.form.get('subject', '').strip()
        topic = request.form.get('topic', '').strip()
        difficulty_level = request.form.get('difficulty_level', '').strip()
        
        if not all([learning_style, subject, topic, difficulty_level]):
            return render_template('onboarding.html', error='Please fill in all fields')
        
        db = get_db()
        cursor = db.cursor()
        
        # Check if onboarding already exists
        cursor.execute('SELECT id FROM onboarding WHERE user_id = ?', (session['user_id'],))
        existing = cursor.fetchone()
        
        if existing:
            # Update existing onboarding
            cursor.execute('''
                UPDATE onboarding 
                SET learning_style = ?, subject = ?, topic = ?, difficulty_level = ?
                WHERE user_id = ?
            ''', (learning_style, subject, topic, difficulty_level, session['user_id']))
        else:
            # Insert new onboarding
            cursor.execute('''
                INSERT INTO onboarding (user_id, learning_style, subject, topic, difficulty_level)
                VALUES (?, ?, ?, ?, ?)
            ''', (session['user_id'], learning_style, subject, topic, difficulty_level))
        
        # Update user onboarded status
        cursor.execute('UPDATE users SET onboarded = 1 WHERE id = ?', (session['user_id'],))
        db.commit()
        
        session['onboarded'] = True
        return redirect(url_for('dashboard'))
    
    return render_template('onboarding.html')

@app.route('/dashboard')
@onboarding_required
def dashboard():
    """Main dashboard showing progress and 30-day grid"""
    user_id = session['user_id']
    
    # Get user progress
    progress = get_user_progress(user_id)
    
    # Calculate progress
    completed_days = sum(1 for completed in progress.values() if completed)
    total_days = 30
    progress_percentage = int((completed_days / total_days) * 100) if total_days > 0 else 0
    
    # Get current day (for highlighting today)
    today = datetime.now().day % 30
    if today == 0:
        today = 30
    
    # Calculate stats
    incomplete_days = total_days - completed_days
    days_remaining = max(0, total_days - completed_days)
    
    # Get onboarding data
    db = get_db()
    cursor = db.cursor()
    cursor.execute('''
        SELECT learning_style, subject, topic, difficulty_level 
        FROM onboarding 
        WHERE user_id = ?
    ''', (user_id,))
    onboarding_row = cursor.fetchone()
    
    onboarding_data = {}
    if onboarding_row:
        onboarding_data = {
            'learning_style': onboarding_row['learning_style'],
            'subject': onboarding_row['subject'],
            'topic': onboarding_row['topic'],
            'difficulty_level': onboarding_row['difficulty_level']
        }
    
    # Get all curriculum days for the grid
    curriculum_days = get_all_curriculum_days()
    curriculum = {}
    for day_num in curriculum_days:
        day_data = get_curriculum_day(day_num)
        if day_data:
            curriculum[day_num] = {
                'topic': day_data['topic'],
                'summary': day_data['summary'],
                'completed': progress.get(day_num, False)
            }
    
    # Generate AI study plan if available
    study_plan = None
    if GEMINI_ENABLED and is_gemini_available() and onboarding_data:
        study_plan = generate_study_plan(onboarding_data, progress)
    
    return render_template('dashboard.html',
                         progress_percentage=progress_percentage,
                         completed_days=completed_days,
                         incomplete_days=incomplete_days,
                         days_remaining=days_remaining,
                         today=today,
                         curriculum=curriculum,
                         onboarding=onboarding_data,
                         study_plan=study_plan,
                         gemini_available=GEMINI_ENABLED and is_gemini_available())

@app.route('/day/<int:day>', methods=['GET', 'POST'])
@onboarding_required
def day_detail(day):
    """Day detail page with mode selection and completion"""
    if day < 1 or day > 30:
        return redirect(url_for('dashboard'))
    
    user_id = session['user_id']
    
    # Get curriculum day data
    day_data = get_curriculum_day(day)
    if not day_data:
        return redirect(url_for('dashboard'))
    
    # Handle POST request (mark as complete)
    if request.method == 'POST':
        if mark_day_complete(user_id, day):
            return redirect(url_for('dashboard'))
        else:
            return redirect(url_for('dashboard'))
    
    # Handle GET request (display day content)
    selected_mode = request.args.get('mode', '')
    mode_content = None
    
    if selected_mode == 'Video':
        mode_content = {'type': 'video', 'url': day_data['video_url']}
    elif selected_mode == 'Recorded':
        mode_content = {'type': 'recorded', 'url': day_data['recorded_url']}
    elif selected_mode == 'Live':
        mode_content = {'type': 'live', 'info': day_data['live_info']}
    
    # Check if day is completed
    progress = get_user_progress(user_id)
    day_data['completed'] = progress.get(day, False)
    
    # Get user onboarding for personalized content
    db = get_db()
    cursor = db.cursor()
    cursor.execute('SELECT * FROM onboarding WHERE user_id = ?', (user_id,))
    onboarding_row = cursor.fetchone()
    
    personalized_content = None
    if GEMINI_ENABLED and is_gemini_available() and onboarding_row:
        user_prefs = {
            'learning_style': onboarding_row['learning_style'],
            'subject': onboarding_row['subject'],
            'topic': onboarding_row['topic'],
            'difficulty_level': onboarding_row['difficulty_level']
        }
        personalized_content = generate_personalized_content(
            user_prefs, 
            day_data['topic'], 
            day_data['summary']
        )
    
    return render_template('day.html',
                         day=day,
                         day_data=day_data,
                         selected_mode=selected_mode,
                         mode_content=mode_content,
                         personalized_content=personalized_content,
                         gemini_available=GEMINI_ENABLED and is_gemini_available())

@app.route('/quiz')
@onboarding_required
def quiz():
    """Quiz overview page"""
    user_id = session['user_id']
    db = get_db()
    cursor = db.cursor()
    
    # Get quiz statistics
    cursor.execute('''
        SELECT 
            COUNT(DISTINCT qr.quiz_question_id) as total_answered,
            SUM(CASE WHEN qr.is_correct = 1 THEN 1 ELSE 0 END) as correct_answers
        FROM quiz_responses qr
        WHERE qr.user_id = ?
    ''', (user_id,))
    stats = cursor.fetchone()
    
    total_answered = stats['total_answered'] or 0
    correct_answers = stats['correct_answers'] or 0
    accuracy = int((correct_answers / total_answered * 100)) if total_answered > 0 else 0
    
    return render_template('quiz.html', 
                         total_answered=total_answered,
                         correct_answers=correct_answers,
                         accuracy=accuracy)

@app.route('/profile', methods=['GET', 'POST'])
@onboarding_required
def profile():
    """User profile page"""
    user_id = session['user_id']
    db = get_db()
    cursor = db.cursor()
    
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        bio = request.form.get('bio', '').strip()
        
        # Update or create profile
        cursor.execute('SELECT id FROM user_profiles WHERE user_id = ?', (user_id,))
        existing = cursor.fetchone()
        
        if existing:
            cursor.execute('''
                UPDATE user_profiles 
                SET full_name = ?, bio = ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            ''', (full_name, bio, user_id))
        else:
            cursor.execute('''
                INSERT INTO user_profiles (user_id, full_name, bio)
                VALUES (?, ?, ?)
            ''', (user_id, full_name, bio))
        
        db.commit()
        return redirect(url_for('profile'))
    
    # Get user profile
    cursor.execute('SELECT * FROM user_profiles WHERE user_id = ?', (user_id,))
    profile = cursor.fetchone()
    
    # Get user stats
    progress = get_user_progress(user_id)
    completed_days = sum(1 for v in progress.values() if v)
    
    cursor.execute('''
        SELECT COUNT(*) as total_quizzes, 
               SUM(CASE WHEN is_correct = 1 THEN 1 ELSE 0 END) as correct_quizzes
        FROM quiz_responses WHERE user_id = ?
    ''', (user_id,))
    quiz_stats = cursor.fetchone()
    
    # Get onboarding data
    cursor.execute('SELECT * FROM onboarding WHERE user_id = ?', (user_id,))
    onboarding_data = cursor.fetchone()
    
    # Check for certificate
    cursor.execute('SELECT * FROM certificates WHERE user_id = ?', (user_id,))
    certificate = cursor.fetchone()
    
    return render_template('profile.html',
                         profile=profile,
                         completed_days=completed_days,
                         quiz_stats=quiz_stats,
                         onboarding_data=onboarding_data,
                         certificate=certificate,
                         gemini_available=GEMINI_ENABLED and is_gemini_available())

@app.route('/ai-tutor', methods=['GET', 'POST'])
@onboarding_required
def ai_tutor():
    """AI tutoring assistant"""
    if not GEMINI_ENABLED or not is_gemini_available():
        return render_template('ai_tutor.html', 
                             error='AI tutoring is currently unavailable. Please install google-generativeai and set GEMINI_API_KEY.',
                             gemini_available=False)
    
    user_id = session['user_id']
    db = get_db()
    
    if request.method == 'POST':
        question = request.form.get('question', '').strip()
        context = request.form.get('context', '').strip()
        
        if question:
            # Get AI response
            response = get_ai_tutoring_assistance(question, context)
            
            # Store interaction
            cursor = db.cursor()
            cursor.execute('''
                INSERT INTO ai_interactions (user_id, interaction_type, prompt, response)
                VALUES (?, 'tutoring', ?, ?)
            ''', (user_id, question, response))
            db.commit()
            
            return render_template('ai_tutor.html', question=question, response=response, gemini_available=True)
    
    # Get recent interactions
    cursor = db.cursor()
    cursor.execute('''
        SELECT prompt, response, created_at 
        FROM ai_interactions 
        WHERE user_id = ? AND interaction_type = 'tutoring'
        ORDER BY created_at DESC 
        LIMIT 5
    ''', (user_id,))
    recent_interactions = cursor.fetchall()
    
    return render_template('ai_tutor.html', recent_interactions=recent_interactions, gemini_available=True)

@app.route('/logout')
def logout():
    """Logout user"""
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)
