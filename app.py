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

# 1. Setup
load_dotenv()
app = Flask(__name__)
app.config['SECRET_KEY'] = 'ecoscansupersecretkey' # Change for production
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'

# 2. Database & Login Manager
db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# 3. Gemini API
api_key = os.getenv("GEMINI_API_KEY")
if api_key:
    genai.configure(api_key=api_key)

# 4. User Model
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# 5. FULL MATERIAL DATABASE
DATABASE = {
    # ELECTRONICS
    "smartphone": {"Display": "Indium (ITO)", "Rare Earths": "Neodymium", "Logic Board": "Gold, Copper", "Value": "$0.50 - $1.00"},
    "motherboard": {"Precious Metals": "Gold, Palladium", "Rare Earths": "Tantalum", "Base Metals": "Copper", "Value": "$3.50 - $5.00"},
    "laptop": {"Screen": "Europium", "HDD": "Neodymium", "Battery": "Lithium, Cobalt", "Value": "$5.00 - $15.00"},
    "tablet": {"Screen": "Indium", "Battery": "Lithium Polymer", "Casing": "Aluminum", "Value": "$2.00 - $4.00"},
    "smartwatch": {"Screen": "OLED", "Sensors": "Gold traces", "Battery": "Li-Ion", "Value": "$0.10"},
    "headphones": {"Speakers": "Neodymium", "Wiring": "Copper", "Casing": "Plastic", "Value": "$0.20/lb"},
    "camera": {"Lens": "Glass", "Sensor": "Silicon, Gold", "Circuitry": "Copper", "Value": "$2.00"},
    "printer": {"Motors": "Copper", "Board": "Gold traces", "Casing": "ABS Plastic", "Value": "$0.05/lb"},
    "router": {"Antennas": "Copper", "Board": "Gold pins", "Casing": "Plastic", "Value": "$0.50"},
    "console": {"GPU": "Silicon, Gold", "Cooling": "Copper", "Drive": "Steel", "Value": "$4.00"},
    "cable": {"Core": "Copper (90%)", "Insulation": "PVC", "Value": "$1.20/lb"},
    "mouse": {"Casing": "ABS Plastic", "Electronics": "Copper", "Value": "$0.10"},
    "keyboard": {"Keycaps": "ABS Plastic", "Membrane": "Silicone", "Value": "$0.20"},
    # NON-ELECTRONIC
    "bottle": {"Material": "PET Plastic", "Action": "Recycle Bin", "Value": "$0.05"},
    "wood": {"Material": "Organic Cellulose", "Action": "Compost", "Value": "None"},
    "paper": {"Material": "Wood Pulp", "Action": "Recycle Bin", "Value": "$0.01"},
    "plastic": {"Material": "Polymers", "Action": "Recycle Bin", "Value": "$0.05/lb"},
    "metal": {"Material": "Steel/Iron", "Action": "Scrap Yard", "Value": "$0.10/lb"},
    # FALLBACK
    "generic_ewaste": {"Composition": "Mixed e-waste", "Action": "Recycle at facility", "Value": "Varies"}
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
            return redirect(url_for('dashboard'))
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
    return render_template('dashboard.html', user=current_user)

# --- API LOGIC ---
def analyze_image(image_b64):
    try:
        if "base64," in image_b64: image_b64 = image_b64.split(",")[1]
        image_data = base64.b64decode(image_b64)
        image = Image.open(io.BytesIO(image_data))
        model = genai.GenerativeModel('gemini-2.5-flash')
        prompt = "Identify the item. Return strictly one word from known electronics or 'wood', 'plastic', 'paper', 'metal'. If unclear, return 'generic_ewaste'."
        response = model.generate_content([prompt, image])
        result = response.text.strip().lower()
        if result not in DATABASE: result = "generic_ewaste"
        return result
    except: return "generic_ewaste"

@app.route('/scan', methods=['POST'])
@login_required
def scan():
    data = request.json
    detected_object = analyze_image(data.get('image'))
    materials = DATABASE.get(detected_object, DATABASE['generic_ewaste'])
    return jsonify({"object": detected_object, "materials": materials})

@app.route('/manual', methods=['POST'])
@login_required
def manual():
    key = request.json.get('query', '').lower().strip()
    # Simple alias map
    aliases = {"phone": "smartphone", "wire": "cable", "pc": "laptop", "screen": "tablet"}
    key = aliases.get(key, key)
    
    if key in DATABASE: return jsonify({"object": key, "materials": DATABASE[key]})
    return jsonify({"object": "Unidentified", "materials": DATABASE['generic_ewaste']})

@app.route('/record_score', methods=['POST'])
@login_required
def record_score():
    print(f"🏆 QUIZ: {current_user.username} scored {request.json.get('score')}")
    return jsonify({"status": "success"})

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    # This enables HTTPS so phones can use the camera!
    app.run(host='0.0.0.0', port=5000, debug=True, ssl_context='adhoc')