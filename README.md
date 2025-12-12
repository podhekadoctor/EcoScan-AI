# 🌿 EcoScan AI

**EcoScan AI** is an intelligent e-waste analysis platform designed to educate users about the hidden value and dangers inside discarded electronics. Powered by **Google Gemini Vision**, it identifies components, estimates recycling value, and locates nearby e-waste facilities.

![EcoScan Demo](static/images/scanner_demo.jpg)

##  Key Features
* ** AI Component Scanner:** Instantly identifies e-waste items via camera and breaks down their material composition (Gold, Copper, Lithium).
* **⚠️ Toxic & Value Analysis:** Educates users on hazardous components (Lead, Mercury) and estimated scrap value.
* **🌍 Facility Locator:** Uses geolocation to find nearby recycling centers.
* **🏆 Urban Miner Quiz:** A gamified quiz with a global leaderboard to test e-waste knowledge.
* **🔒 Secure Auth:** User login system to track quiz scores and progress.

## 🛠️ Tech Stack
* **Backend:** Python, Flask, SQLAlchemy
* **AI:** Google Gemini 2.5 Flash API
* **Frontend:** HTML5, CSS3 (Neon Cyberpunk Theme), JavaScript
* **Map:** Leaflet.js & OpenStreetMap

## ⚙️ Installation

1.  **Clone the repo:**
    ```bash
    git clone [https://github.com/YOUR_USERNAME/EcoScan-AI.git](https://github.com/YOUR_USERNAME/EcoScan-AI.git)
    cd EcoScan-AI
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

3.  **Set up Environment Variables:**
    Create a `.env` file and add your API key:
    ```ini
    GEMINI_API_KEY=your_api_key_here
    ```

4.  **Run the App:**
    ```bash
    python app.py
    ```

## 📜 License
This project was built for the **Buildathon 2025**. 