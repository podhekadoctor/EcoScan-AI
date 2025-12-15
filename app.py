import os
import io
import base64
import google.generativeai as genai
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from dotenv import load_dotenv
from PIL import Image
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.sql import func

# 1. SETUP
load_dotenv()
app = Flask(__name__)
app.config['SECRET_KEY'] = 'ecoscansupersecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'

# 2. DATABASE & LOGIN
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# 3. GEMINI API
api_key = os.getenv("GEMINI_API_KEY")
if api_key: genai.configure(api_key=api_key)

# 4. DATABASE MODELS
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

class QuizResult(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    score = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, default=150)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# 5. UPGRADED MATERIAL DATABASE (Now with CO2 and Dual Pricing)
DATABASE = {
    "smartphone": {
        "Materials": "Gold, Copper, Palladium, Indium",
        "Hazards": "Lithium Battery, Lead in Solder",
        "CO2_Saved": "14 kg",
        "Scrap_Price": "$1.50",
        "Resale_Price": "$45.00"
    },
    "laptop": {
        "Materials": "Gold, Aluminum, Steel, Copper",
        "Hazards": "Mercury (screen), Lithium, Flame Retardants",
        "CO2_Saved": "45 kg",
        "Scrap_Price": "$5.00",
        "Resale_Price": "$120.00"
    },
    "tablet": {
        "Materials": "Aluminum, Indium, Gold",
        "Hazards": "Lithium Battery",
        "CO2_Saved": "20 kg",
        "Scrap_Price": "$2.00",
        "Resale_Price": "$35.00"
    },
    "smartwatch": {
        "Materials": "Gold, Lithium, Silicon",
        "Hazards": "Lithium Battery",
        "CO2_Saved": "3 kg",
        "Scrap_Price": "$0.50",
        "Resale_Price": "$15.00"
    },
    "headphones": {
        "Materials": "Copper, Plastic, Magnets",
        "Hazards": "PVC Plastic",
        "CO2_Saved": "1.5 kg",
        "Scrap_Price": "$0.20",
        "Resale_Price": "$10.00"
    },
    "generic_ewaste": {
        "Materials": "Plastic, Mixed Metal",
        "Hazards": "Unknown - Handle with care",
        "CO2_Saved": "2 kg",
        "Scrap_Price": "$0.20",
        "Resale_Price": "$0.50"
    }
}

# --- AUTH ROUTES ---
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if User.query.filter_by(username=username).first():
            flash('Username taken.', 'error')
            return redirect(url_for('register'))
        new_user = User(username=username, password=generate_password_hash(password, method='pbkdf2:sha256'))
        db.session.add(new_user)
        db.session.commit()
        login_user(new_user)
        return redirect(url_for('dashboard'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('home'))
        else:
            flash('Invalid credentials.', 'error')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))

# --- APP ROUTES ---
@app.route('/')
def home():
    return render_template('home.html', user=current_user)

@app.route('/app')
@login_required
def dashboard():
    # CALCULATE GLOBAL AVERAGE
    avg_score = db.session.query(func.avg(QuizResult.score)).scalar()
    total_takers = QuizResult.query.count()
    
    if avg_score is None: avg_score = 0
    else: avg_score = int(avg_score)
    
    return render_template('dashboard.html', user=current_user, avg_score=avg_score, total_takers=total_takers)

# --- API LOGIC (UPGRADED AI) ---
def analyze_image(image_b64):
    try:
        if "base64," in image_b64: image_b64 = image_b64.split(",")[1]
        image_data = base64.b64decode(image_b64)
        image = Image.open(io.BytesIO(image_data))
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        # UPGRADED PROMPT: Ask for Item AND Condition
        prompt = """
        Analyze this image. 
        1. Identify the electronic device (smartphone, laptop, tablet, etc.).
        2. Assess its condition: Is it 'broken' (cracked screen, exposed wires, smashed) or 'working' (looks intact, good condition)?
        
        Return the result strictly in this format: "item, condition"
        Example: "smartphone, broken" or "laptop, working"
        If unclear, return "generic_ewaste, broken".
        """
        
        response = model.generate_content([prompt, image])
        result_text = response.text.strip().lower()
        
        if "," in result_text:
            item, condition = result_text.split(",", 1)
            item = item.strip()
            condition = condition.strip()
        else:
            item = result_text
            condition = "broken" # Fallback
            
        if item not in DATABASE: item = "generic_ewaste"
        return item, condition
        
    except: return "generic_ewaste", "broken"

@app.route('/scan', methods=['POST'])
@login_required
def scan():
    data = request.json
    detected_object, condition = analyze_image(data.get('image'))
    
    info = DATABASE.get(detected_object, DATABASE['generic_ewaste'])
    
    # PRICE LOGIC
    if condition == "working":
        final_price = info['Resale_Price']
        status_msg = "Device appears functional (High Value)"
        color_code = "success" # Green text
    else:
        final_price = info['Scrap_Price']
        status_msg = "Recycle as Scrap (Material Value Only)"
        color_code = "warning" # Yellow/Orange text
        
    response_data = {
        "object": detected_object.title(),
        "condition": condition.title(),
        "materials": info['Materials'],
        "hazards": info['Hazards'],
        "co2": info['CO2_Saved'],
        "value": final_price,
        "message": status_msg,
        "color": color_code
    }
    return jsonify(response_data)

@app.route('/manual', methods=['POST'])
@login_required
def manual():
    key = request.json.get('query', '').lower().strip()
    aliases = {"phone": "smartphone", "wire": "cable", "pc": "laptop", "screen": "tablet"}
    key = aliases.get(key, key)
    
    if key in DATABASE: 
        info = DATABASE[key]
        return jsonify({
            "object": key.title(),
            "condition": "Manual Search",
            "materials": info['Materials'],
            "hazards": info['Hazards'],
            "co2": info['CO2_Saved'],
            "value": info['Scrap_Price'], # Default to scrap price for manual
            "message": "Standard Scrap Value",
            "color": "info"
        })
    
    # Fallback for manual
    info = DATABASE['generic_ewaste']
    return jsonify({
        "object": "Unidentified",
        "condition": "Unknown",
        "materials": info['Materials'],
        "hazards": info['Hazards'],
        "co2": info['CO2_Saved'],
        "value": info['Scrap_Price'],
        "message": "Item not in database",
        "color": "danger"
    })

@app.route('/record_score', methods=['POST'])
@login_required
def record_score():
    data = request.json
    score = data.get('score', 0)
    new_result = QuizResult(user_id=current_user.id, score=score)
    db.session.add(new_result)
    db.session.commit()
    return jsonify({"status": "success"})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=True)
