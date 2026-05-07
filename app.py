from flask import Flask, render_template, redirect, url_for, flash, request, jsonify, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, SubmitField, FloatField, IntegerField, TextAreaField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import os
import json

app = Flask(__name__)
app.config['SECRET_KEY'] = 'student-performance-prediction-karnataka-2024'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///student_performance.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# ==================== DATABASE MODELS ====================

class Faculty(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    institution = db.Column(db.String(200))
    department = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    students = db.relationship('Student', backref='faculty', lazy=True)
    
    def get_id(self):
        return f'faculty_{self.id}'

class Student(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    faculty_id = db.Column(db.Integer, db.ForeignKey('faculty.id'), nullable=True)
    
    # Education Details
    region = db.Column(db.String(100), nullable=True)
    education_level = db.Column(db.String(50), nullable=True)
    board_syllabus = db.Column(db.String(100), nullable=True)
    school_name = db.Column(db.String(200))
    district = db.Column(db.String(100))
    
    # Academic Data
    attendance_percentage = db.Column(db.Float, default=0.0)
    previous_grade_gpa = db.Column(db.Float, default=0.0)
    study_hours_per_day = db.Column(db.Float, default=0.0)
    tuition_attendance = db.Column(db.String(20), default='No')
    internet_access = db.Column(db.String(20), default='No')
    library_usage = db.Column(db.Float, default=0.0)
    participation_score = db.Column(db.Float, default=0.0)
    assignment_score = db.Column(db.Float, default=0.0)
    exam_score = db.Column(db.Float, default=0.0)
    
    # Prediction Results
    predicted_performance = db.Column(db.String(50), nullable=True)
    predicted_score = db.Column(db.Float, nullable=True)
    risk_level = db.Column(db.String(20), nullable=True)
    strengths = db.Column(db.Text)
    weaknesses = db.Column(db.Text)
    suggestions = db.Column(db.Text)
    area_to_improve = db.Column(db.Text)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def get_id(self):
        return f'student_{self.id}'

@login_manager.user_loader
def load_user(user_id):
    # Handle prefixed IDs (e.g., 'faculty_1' or 'student_1')
    if isinstance(user_id, str) and '_' in user_id:
        user_type, id_str = user_id.split('_', 1)
        try:
            user_id_int = int(id_str)
            if user_type == 'faculty':
                return Faculty.query.get(user_id_int)
            elif user_type == 'student':
                return Student.query.get(user_id_int)
        except ValueError:
            return None
    
    # Fallback for legacy numeric IDs - check both tables
    try:
        user_id_int = int(user_id)
        faculty = Faculty.query.get(user_id_int)
        if faculty:
            return faculty
        return Student.query.get(user_id_int)
    except ValueError:
        return None

# ==================== FORMS ====================

class FacultyRegistrationForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    institution = StringField('Institution Name', validators=[DataRequired()])
    department = StringField('Department', validators=[DataRequired()])
    phone = StringField('Phone Number')
    submit = SubmitField('Register')

class StudentRegistrationForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Register')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Login')

class ProfileEditForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    phone = StringField('Phone Number')
    new_password = PasswordField('New Password (leave blank to keep current)', validators=[Length(min=6)])
    confirm_password = PasswordField('Confirm New Password', validators=[EqualTo('new_password')])
    submit = SubmitField('Update Profile')

class StudentDataForm(FlaskForm):
    name = StringField('Student Name', validators=[DataRequired()])
    email = StringField('Student Email', validators=[DataRequired(), Email()])
    region = SelectField('Region', choices=[
        ('Bangalore Urban', 'Bangalore Urban'),
        ('Bangalore Rural', 'Bangalore Rural'),
        ('Mysore', 'Mysore'),
        ('Mangalore', 'Mangalore'),
        ('Hubli-Dharwad', 'Hubli-Dharwad'),
        ('Belgaum', 'Belgaum'),
        ('Gulbarga', 'Gulbarga'),
        ('Bidar', 'Bidar'),
        ('Shimoga', 'Shimoga'),
        ('Davangere', 'Davangere'),
        ('Bellary', 'Bellary'),
        ('Tumkur', 'Tumkur'),
        ('Hassan', 'Hassan'),
        ('Mandya', 'Mandya'),
        ('Kolar', 'Kolar'),
        ('Chikkamagaluru', 'Chikkamagaluru'),
        ('Udupi', 'Udupi'),
        ('Raichur', 'Raichur'),
        ('Koppal', 'Koppal'),
        ('Gadag', 'Gadag'),
        ('Haveri', 'Haveri'),
        ('Dharwad', 'Dharwad'),
        ('Uttara Kannada', 'Uttara Kannada'),
        ('Chitradurga', 'Chitradurga'),
        ('Anantapur', 'Anantapur'),
        ('Others', 'Others')
    ], validators=[DataRequired()])
    
    education_level = SelectField('Education Level', choices=[
        ('Primary (1-5)', 'Primary (Class 1-5)'),
        ('Upper Primary (6-8)', 'Upper Primary (Class 6-8)'),
        ('Secondary (9-10)', 'Secondary (Class 9-10)'),
        ('Higher Secondary PUC (11-12)', 'Higher Secondary / PUC (Class 11-12)'),
        ('Undergraduate (UG)', 'Undergraduate (Graduation)'),
        ('Postgraduate (PG)', 'Postgraduate')
    ], validators=[DataRequired()])
    
    board_syllabus = SelectField('Board / Syllabus', choices=[
        ('Karnataka State Board (SSLC/PUC)', 'Karnataka State Board (SSLC/PUC)'),
        ('CBSE', 'CBSE (Central Board)'),
        ('ICSE/ISC', 'ICSE/ISC'),
        ('IB (International Baccalaureate)', 'IB (International Baccalaureate)'),
        ('Cambridge (IGCSE/A-Level)', 'Cambridge (IGCSE/A-Level)'),
        ('NIOS', 'NIOS (National Institute of Open Schooling)'),
        ('Karnataka Open School', 'Karnataka Open School'),
        ('Technical (ITI/Diploma)', 'Technical (ITI/Diploma)'),
        ('University - VTU', 'VTU (Visvesvaraya Technological University)'),
        ('University - Bangalore University', 'Bangalore University'),
        ('University - Mysore University', 'Mysore University'),
        ('University - Gulbarga University', 'Gulbarga University'),
        ('University - Karnatak University', 'Karnatak University Dharwad'),
        ('University - KUVEMPU', 'KUVEMPU University'),
        ('University - Mangalore University', 'Mangalore University'),
        ('Others', 'Others')
    ], validators=[DataRequired()])
    
    school_name = StringField('School/College Name')
    district = StringField('District')
    
    attendance_percentage = FloatField('Attendance Percentage', validators=[NumberRange(min=0, max=100)])
    previous_grade_gpa = FloatField('Previous Grade/GPA', validators=[NumberRange(min=0, max=10)])
    study_hours_per_day = FloatField('Study Hours Per Day', validators=[NumberRange(min=0, max=24)])
    tuition_attendance = SelectField('Tuition/Coaching', choices=[
        ('Yes', 'Yes'), ('No', 'No')
    ])
    internet_access = SelectField('Internet Access', choices=[
        ('Yes', 'Yes'), ('No', 'No')
    ])
    library_usage = FloatField('Library Usage (hours/week)', validators=[NumberRange(min=0, max=168)])
    participation_score = FloatField('Class Participation Score (0-100)', validators=[NumberRange(min=0, max=100)])
    assignment_score = FloatField('Assignment Score (0-100)', validators=[NumberRange(min=0, max=100)])
    exam_score = FloatField('Exam/Test Score (0-100)', validators=[NumberRange(min=0, max=100)])
    
    submit = SubmitField('Save Student Data')

# ==================== PREDICTION MODEL ====================

def predict_student_performance(data):
    """Predict student performance using a rule-based model based on Karnataka education data"""
    features = [
        data['attendance_percentage'],
        data['previous_grade_gpa'],
        data['study_hours_per_day'],
        data['library_usage'],
        data['participation_score'],
        data['assignment_score'],
        data['exam_score']
    ]
    
    tuition_bonus = 5 if data['tuition_attendance'] == 'Yes' else 0
    internet_bonus = 3 if data['internet_access'] == 'Yes' else 0
    
    # Weighted scoring
    weighted_score = (
        features[0] * 0.15 +        # Attendance: 15%
        features[1] * 0.15 +        # Previous GPA: 15%
        features[2] * 0.10 +        # Study hours: 10%
        features[3] * 0.05 +        # Library usage: 5%
        features[4] * 0.10 +        # Participation: 10%
        features[5] * 0.15 +        # Assignment score: 15%
        features[6] * 0.25 +        # Exam score: 25%
        tuition_bonus +
        internet_bonus
    )
    
    # Determine performance level
    if weighted_score >= 85:
        performance = 'Excellent'
        risk = 'Low'
    elif weighted_score >= 70:
        performance = 'Good'
        risk = 'Low'
    elif weighted_score >= 55:
        performance = 'Average'
        risk = 'Medium'
    elif weighted_score >= 40:
        performance = 'Below Average'
        risk = 'High'
    else:
        performance = 'At Risk'
        risk = 'Critical'
    
    # Generate suggestions
    suggestions = generate_suggestions(data, weighted_score)
    strengths = identify_strengths(data)
    weaknesses = identify_weaknesses(data)
    area_to_improve = identify_area_to_improve(data)
    
    return {
        'predicted_score': round(weighted_score, 2),
        'predicted_performance': performance,
        'risk_level': risk,
        'suggestions': suggestions,
        'strengths': strengths,
        'weaknesses': weaknesses,
        'area_to_improve': area_to_improve
    }

def generate_suggestions(data, score):
    suggestions = []
    
    if data['attendance_percentage'] < 75:
        suggestions.append("Improve attendance - aim for at least 75% attendance as per Karnataka education board requirements.")
    if data['study_hours_per_day'] < 2:
        suggestions.append("Increase daily study hours to at least 2-3 hours for better academic performance.")
    if data['participation_score'] < 50:
        suggestions.append("Increase class participation - actively engage in classroom discussions and activities.")
    if data['assignment_score'] < 60:
        suggestions.append("Focus on completing assignments on time with better quality.")
    if data['exam_score'] < 60:
        suggestions.append("Practice more exam-style questions and work on exam preparation strategies.")
    if data['library_usage'] < 2:
        suggestions.append("Utilize library resources more frequently for self-study and research.")
    if data['tuition_attendance'] == 'No' and data['exam_score'] < 70:
        suggestions.append("Consider enrolling in tuition/coaching classes for additional support.")
    if data['internet_access'] == 'No':
        suggestions.append("Access online educational resources through school/college computer lab or public libraries.")
    if data['previous_grade_gpa'] < 6:
        suggestions.append("Review previous semester topics to strengthen foundational knowledge.")
    
    if not suggestions:
        suggestions.append("Maintain your current excellent performance. Keep up the good work!")
        suggestions.append("Consider participating in extra-curricular activities and competitions.")
    
    return '\n'.join(suggestions)

def identify_strengths(data):
    strengths = []
    if data['attendance_percentage'] >= 85:
        strengths.append("Excellent attendance record")
    if data['study_hours_per_day'] >= 3:
        strengths.append("Strong study habits")
    if data['participation_score'] >= 75:
        strengths.append("Active class participation")
    if data['assignment_score'] >= 80:
        strengths.append("High quality assignment submission")
    if data['exam_score'] >= 80:
        strengths.append("Strong exam performance")
    if data['library_usage'] >= 5:
        strengths.append("Good library usage for self-study")
    if data['previous_grade_gpa'] >= 8:
        strengths.append("Consistent academic performance")
    
    if not strengths:
        strengths.append("Dedication to studies")
    
    return '\n'.join(strengths)

def identify_weaknesses(data):
    weaknesses = []
    if data['attendance_percentage'] < 75:
        weaknesses.append("Low attendance")
    if data['study_hours_per_day'] < 2:
        weaknesses.append("Insufficient study time")
    if data['participation_score'] < 50:
        weaknesses.append("Low class participation")
    if data['assignment_score'] < 60:
        weaknesses.append("Poor assignment scores")
    if data['exam_score'] < 60:
        weaknesses.append("Weak exam performance")
    if data['library_usage'] < 2:
        weaknesses.append("Minimal library usage")
    if data['previous_grade_gpa'] < 6:
        weaknesses.append("Below average previous grades")
    
    if not weaknesses:
        weaknesses.append("None identified")
    
    return '\n'.join(weaknesses)

def identify_area_to_improve(data):
    scores = {
        'Attendance': data['attendance_percentage'],
        'Study Hours': data['study_hours_per_day'] * 10,
        'Participation': data['participation_score'],
        'Assignments': data['assignment_score'],
        'Exams': data['exam_score'],
        'Library Usage': data['library_usage'] * 10
    }
    return min(scores, key=scores.get)

# ==================== ROUTES ====================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/faculty/register', methods=['GET', 'POST'])
def faculty_register():
    form = FacultyRegistrationForm()
    if form.validate_on_submit():
        if Faculty.query.filter_by(email=form.email.data).first():
            flash('Email already registered. Please login.', 'warning')
            return redirect(url_for('login'))
        
        faculty = Faculty(
            name=form.name.data,
            email=form.email.data,
            password_hash=generate_password_hash(form.password.data),
            institution=form.institution.data,
            department=form.department.data,
            phone=form.phone.data
        )
        db.session.add(faculty)
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('faculty_register.html', form=form)

@app.route('/student/register', methods=['GET', 'POST'])
def student_register():
    form = StudentRegistrationForm()
    if form.validate_on_submit():
        # Check if student already exists (added by faculty)
        existing_student = Student.query.filter_by(email=form.email.data).first()
        if existing_student:
            flash('This email is already registered. Your faculty may have added you. Please login with your credentials. If you don\'t know your password, use the default: student123', 'warning')
            return redirect(url_for('login'))
        
        student = Student(
            name=form.name.data,
            email=form.email.data,
            password_hash=generate_password_hash(form.password.data)
        )
        db.session.add(student)
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('student_register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        faculty = Faculty.query.filter_by(email=form.email.data).first()
        if faculty and check_password_hash(faculty.password_hash, form.password.data):
            login_user(faculty)
            return redirect(url_for('faculty_dashboard'))
        
        student = Student.query.filter_by(email=form.email.data).first()
        if student and check_password_hash(student.password_hash, form.password.data):
            login_user(student)
            return redirect(url_for('student_dashboard'))
        
        flash('Invalid email or password.', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('index'))

# Faculty Profile Routes
@app.route('/faculty/profile', methods=['GET', 'POST'])
@login_required
def faculty_profile():
    if not isinstance(current_user, Faculty):
        return redirect(url_for('student_dashboard'))
    
    form = ProfileEditForm()
    if request.method == 'GET':
        form.name.data = current_user.name
        form.email.data = current_user.email
        form.phone.data = current_user.phone
    
    if form.validate_on_submit():
        # Check if email is taken by another faculty
        existing_faculty = Faculty.query.filter_by(email=form.email.data).first()
        if existing_faculty and existing_faculty.id != current_user.id:
            flash('This email is already registered.', 'warning')
            return render_template('faculty_profile.html', form=form)
        
        current_user.name = form.name.data
        current_user.email = form.email.data
        current_user.phone = form.phone.data
        
        # Update password if provided
        if form.new_password.data:
            current_user.password_hash = generate_password_hash(form.new_password.data)
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('faculty_profile'))
    
    return render_template('faculty_profile.html', form=form)

# Student Profile Routes
@app.route('/student/profile', methods=['GET', 'POST'])
@login_required
def student_profile():
    if not isinstance(current_user, Student):
        return redirect(url_for('faculty_dashboard'))
    
    form = ProfileEditForm()
    if request.method == 'GET':
        form.name.data = current_user.name
        form.email.data = current_user.email
        form.phone.data = ''
    
    if form.validate_on_submit():
        # Check if email is taken by another student
        existing_student = Student.query.filter_by(email=form.email.data).first()
        if existing_student and existing_student.id != current_user.id:
            flash('This email is already registered.', 'warning')
            return render_template('student_profile.html', form=form)
        
        current_user.name = form.name.data
        current_user.email = form.email.data
        
        # Update password if provided
        if form.new_password.data:
            current_user.password_hash = generate_password_hash(form.new_password.data)
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('student_profile'))
    
    return render_template('student_profile.html', form=form)

# Faculty Routes
@app.route('/faculty/dashboard')
@login_required
def faculty_dashboard():
    if not isinstance(current_user, Faculty):
        return redirect(url_for('student_dashboard'))
    students = Student.query.filter_by(faculty_id=current_user.id).all()
    return render_template('faculty_dashboard.html', students=students)

@app.route('/faculty/student/add', methods=['GET', 'POST'])
@login_required
def add_student():
    if not isinstance(current_user, Faculty):
        return redirect(url_for('student_dashboard'))
    form = StudentDataForm()
    if form.validate_on_submit():
        # Check if email already exists
        existing_student = Student.query.filter_by(email=form.email.data).first()
        if existing_student:
            flash('A student with this email already exists. Please use a different email.', 'warning')
            return render_template('add_student.html', form=form)
        
        student = Student(
            name=form.name.data,
            email=form.email.data,
            password_hash=generate_password_hash('student123'),
            faculty_id=current_user.id,
            region=form.region.data,
            education_level=form.education_level.data,
            board_syllabus=form.board_syllabus.data,
            school_name=form.school_name.data,
            district=form.district.data,
            attendance_percentage=form.attendance_percentage.data,
            previous_grade_gpa=form.previous_grade_gpa.data,
            study_hours_per_day=form.study_hours_per_day.data,
            tuition_attendance=form.tuition_attendance.data,
            internet_access=form.internet_access.data,
            library_usage=form.library_usage.data,
            participation_score=form.participation_score.data,
            assignment_score=form.assignment_score.data,
            exam_score=form.exam_score.data
        )
        
        # Run prediction
        prediction = predict_student_performance({
            'attendance_percentage': form.attendance_percentage.data,
            'previous_grade_gpa': form.previous_grade_gpa.data,
            'study_hours_per_day': form.study_hours_per_day.data,
            'tuition_attendance': form.tuition_attendance.data,
            'internet_access': form.internet_access.data,
            'library_usage': form.library_usage.data,
            'participation_score': form.participation_score.data,
            'assignment_score': form.assignment_score.data,
            'exam_score': form.exam_score.data
        })
        
        student.predicted_performance = prediction['predicted_performance']
        student.predicted_score = prediction['predicted_score']
        student.risk_level = prediction['risk_level']
        student.suggestions = prediction['suggestions']
        student.strengths = prediction['strengths']
        student.weaknesses = prediction['weaknesses']
        student.area_to_improve = prediction['area_to_improve']
        
        db.session.add(student)
        try:
            db.session.commit()
            flash('Student added and performance predicted successfully!', 'success')
            return redirect(url_for('faculty_dashboard'))
        except Exception as e:
            db.session.rollback()
            if 'UNIQUE constraint' in str(e) and 'email' in str(e):
                flash('A student with this email already exists. Please use a different email.', 'warning')
            else:
                flash(f'Error adding student: {str(e)}', 'danger')
            return render_template('add_student.html', form=form)
    return render_template('add_student.html', form=form)

@app.route('/faculty/student/<int:id>/edit', methods=['GET', 'POST'])
@login_required
def edit_student(id):
    if not isinstance(current_user, Faculty):
        return redirect(url_for('student_dashboard'))
    student = Student.query.get_or_404(id)
    if student.faculty_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('faculty_dashboard'))
    
    form = StudentDataForm()
    if request.method == 'GET':
        form.name.data = student.name
        form.email.data = student.email
        form.region.data = student.region
        form.education_level.data = student.education_level
        form.board_syllabus.data = student.board_syllabus
        form.school_name.data = student.school_name
        form.district.data = student.district
        form.attendance_percentage.data = student.attendance_percentage
        form.previous_grade_gpa.data = student.previous_grade_gpa
        form.study_hours_per_day.data = student.study_hours_per_day
        form.tuition_attendance.data = student.tuition_attendance
        form.internet_access.data = student.internet_access
        form.library_usage.data = student.library_usage
        form.participation_score.data = student.participation_score
        form.assignment_score.data = student.assignment_score
        form.exam_score.data = student.exam_score
    
    if form.validate_on_submit():
        student.name = form.name.data
        student.email = form.email.data
        student.region = form.region.data
        student.education_level = form.education_level.data
        student.board_syllabus = form.board_syllabus.data
        student.school_name = form.school_name.data
        student.district = form.district.data
        student.attendance_percentage = form.attendance_percentage.data
        student.previous_grade_gpa = form.previous_grade_gpa.data
        student.study_hours_per_day = form.study_hours_per_day.data
        student.tuition_attendance = form.tuition_attendance.data
        student.internet_access = form.internet_access.data
        student.library_usage = form.library_usage.data
        student.participation_score = form.participation_score.data
        student.assignment_score = form.assignment_score.data
        student.exam_score = form.exam_score.data
        
        # Re-run prediction
        prediction = predict_student_performance({
            'attendance_percentage': form.attendance_percentage.data,
            'previous_grade_gpa': form.previous_grade_gpa.data,
            'study_hours_per_day': form.study_hours_per_day.data,
            'tuition_attendance': form.tuition_attendance.data,
            'internet_access': form.internet_access.data,
            'library_usage': form.library_usage.data,
            'participation_score': form.participation_score.data,
            'assignment_score': form.assignment_score.data,
            'exam_score': form.exam_score.data
        })
        
        student.predicted_performance = prediction['predicted_performance']
        student.predicted_score = prediction['predicted_score']
        student.risk_level = prediction['risk_level']
        student.suggestions = prediction['suggestions']
        student.strengths = prediction['strengths']
        student.weaknesses = prediction['weaknesses']
        student.area_to_improve = prediction['area_to_improve']
        
        db.session.commit()
        flash('Student updated and performance re-predicted!', 'success')
        return redirect(url_for('faculty_dashboard'))
    
    return render_template('edit_student.html', form=form, student=student)

@app.route('/faculty/student/<int:id>/delete', methods=['POST'])
@login_required
def delete_student(id):
    if not isinstance(current_user, Faculty):
        return redirect(url_for('student_dashboard'))
    student = Student.query.get_or_404(id)
    if student.faculty_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('faculty_dashboard'))
    
    db.session.delete(student)
    db.session.commit()
    flash('Student deleted successfully.', 'success')
    return redirect(url_for('faculty_dashboard'))

@app.route('/faculty/student/<int:id>/predict', methods=['POST'])
@login_required
def predict_student(id):
    if not isinstance(current_user, Faculty):
        return redirect(url_for('student_dashboard'))
    student = Student.query.get_or_404(id)
    if student.faculty_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('faculty_dashboard'))
    
    prediction = predict_student_performance({
        'attendance_percentage': student.attendance_percentage,
        'previous_grade_gpa': student.previous_grade_gpa,
        'study_hours_per_day': student.study_hours_per_day,
        'tuition_attendance': student.tuition_attendance,
        'internet_access': student.internet_access,
        'library_usage': student.library_usage,
        'participation_score': student.participation_score,
        'assignment_score': student.assignment_score,
        'exam_score': student.exam_score
    })
    
    student.predicted_performance = prediction['predicted_performance']
    student.predicted_score = prediction['predicted_score']
    student.risk_level = prediction['risk_level']
    student.suggestions = prediction['suggestions']
    student.strengths = prediction['strengths']
    student.weaknesses = prediction['weaknesses']
    student.area_to_improve = prediction['area_to_improve']
    
    db.session.commit()
    flash('Performance prediction updated!', 'success')
    return redirect(url_for('faculty_student_detail', id=id))

@app.route('/faculty/student/<int:id>')
@login_required
def faculty_student_detail(id):
    if not isinstance(current_user, Faculty):
        return redirect(url_for('student_dashboard'))
    student = Student.query.get_or_404(id)
    if student.faculty_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('faculty_dashboard'))
    return render_template('faculty_student_detail.html', student=student)

@app.route('/faculty/analytics')
@login_required
def faculty_analytics():
    if not isinstance(current_user, Faculty):
        return redirect(url_for('student_dashboard'))
    students = Student.query.filter_by(faculty_id=current_user.id).all()
    
    # Analytics calculations
    total_students = len(students)
    if total_students > 0:
        avg_score = sum(s.predicted_score or 0 for s in students) / total_students
        excellent_count = sum(1 for s in students if s.predicted_performance == 'Excellent')
        good_count = sum(1 for s in students if s.predicted_performance == 'Good')
        average_count = sum(1 for s in students if s.predicted_performance == 'Average')
        below_avg_count = sum(1 for s in students if s.predicted_performance == 'Below Average')
        at_risk_count = sum(1 for s in students if s.predicted_performance == 'At Risk')
        
        # Region-wise distribution
        region_counts = {}
        for s in students:
            region_counts[s.region] = region_counts.get(s.region, 0) + 1
        
        # Level-wise distribution
        level_counts = {}
        for s in students:
            level_counts[s.education_level] = level_counts.get(s.education_level, 0) + 1
    else:
        avg_score = 0
        excellent_count = good_count = average_count = below_avg_count = at_risk_count = 0
        region_counts = {}
        level_counts = {}
    
    return render_template('faculty_analytics.html', 
                          students=students,
                          total_students=total_students,
                          avg_score=avg_score,
                          excellent_count=excellent_count,
                          good_count=good_count,
                          average_count=average_count,
                          below_avg_count=below_avg_count,
                          at_risk_count=at_risk_count,
                          region_counts=region_counts,
                          level_counts=level_counts)

@app.route('/faculty/import-excel', methods=['GET', 'POST'])
@login_required
def import_excel():
    if not isinstance(current_user, Faculty):
        return redirect(url_for('student_dashboard'))
    
    if request.method == 'POST':
        if 'file' not in request.files:
            flash('No file selected.', 'danger')
            return redirect(request.url)
        
        file = request.files['file']
        if file.filename == '':
            flash('No file selected.', 'danger')
            return redirect(request.url)
        
        if file and (file.filename.endswith('.xlsx') or file.filename.endswith('.xls')):
            try:
                import pandas as pd
                df = pd.read_excel(file)
                imported_count = 0
                skipped_count = 0
                
                for _, row in df.iterrows():
                    student_email = row.get('email', f'{row.get("name", "unknown").lower().replace(" ", ".")}@example.com')
                    
                    # Check if email already exists
                    existing_student = Student.query.filter_by(email=student_email).first()
                    if existing_student:
                        skipped_count += 1
                        continue
                    
                    student = Student(
                        name=row.get('name', 'Unknown'),
                        email=student_email,
                        password_hash=generate_password_hash('student123'),
                        faculty_id=current_user.id,
                        region=row.get('region', 'Others'),
                        education_level=row.get('education_level', 'Secondary (9-10)'),
                        board_syllabus=row.get('board_syllabus', 'Karnataka State Board (SSLC/PUC)'),
                        school_name=row.get('school_name', ''),
                        district=row.get('district', ''),
                        attendance_percentage=float(row.get('attendance_percentage', 75)),
                        previous_grade_gpa=float(row.get('previous_grade_gpa', 7)),
                        study_hours_per_day=float(row.get('study_hours_per_day', 2)),
                        tuition_attendance=row.get('tuition_attendance', 'No'),
                        internet_access=row.get('internet_access', 'No'),
                        library_usage=float(row.get('library_usage', 2)),
                        participation_score=float(row.get('participation_score', 60)),
                        assignment_score=float(row.get('assignment_score', 65)),
                        exam_score=float(row.get('exam_score', 60))
                    )
                    
                    prediction = predict_student_performance({
                        'attendance_percentage': student.attendance_percentage,
                        'previous_grade_gpa': student.previous_grade_gpa,
                        'study_hours_per_day': student.study_hours_per_day,
                        'tuition_attendance': student.tuition_attendance,
                        'internet_access': student.internet_access,
                        'library_usage': student.library_usage,
                        'participation_score': student.participation_score,
                        'assignment_score': student.assignment_score,
                        'exam_score': student.exam_score
                    })
                    
                    student.predicted_performance = prediction['predicted_performance']
                    student.predicted_score = prediction['predicted_score']
                    student.risk_level = prediction['risk_level']
                    student.suggestions = prediction['suggestions']
                    student.strengths = prediction['strengths']
                    student.weaknesses = prediction['weaknesses']
                    student.area_to_improve = prediction['area_to_improve']
                    
                    db.session.add(student)
                    imported_count += 1
                
                db.session.commit()
                message = f'Successfully imported {imported_count} students from Excel!'
                if skipped_count > 0:
                    message += f' ({skipped_count} duplicates skipped)'
                flash(message, 'success')
            except Exception as e:
                flash(f'Error importing Excel file: {str(e)}', 'danger')
            
            return redirect(url_for('faculty_dashboard'))
        else:
            flash('Invalid file format. Please upload .xlsx or .xls file.', 'danger')
    
    return render_template('import_excel.html')

# Student Routes
@app.route('/student/dashboard')
@login_required
def student_dashboard():
    if not isinstance(current_user, Student):
        return redirect(url_for('faculty_dashboard'))
    return render_template('student_dashboard.html', student=current_user)

@app.route('/student/performance')
@login_required
def student_performance():
    if not isinstance(current_user, Student):
        return redirect(url_for('student_dashboard'))
    return render_template('student_performance.html', student=current_user)

@app.route('/student/suggestions')
@login_required
def student_suggestions():
    if not isinstance(current_user, Student):
        return redirect(url_for('student_dashboard'))
    return render_template('student_suggestions.html', student=current_user)

# ==================== INITIALIZE DATABASE ====================

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
