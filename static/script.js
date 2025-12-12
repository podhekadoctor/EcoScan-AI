const video = document.getElementById('video');
const canvas = document.createElement('canvas'); 
const scanBtn = document.getElementById('scan-btn');
const overlay = document.getElementById('scanner-overlay');
const resultsDiv = document.getElementById('results');
const resultsContent = document.getElementById('results-content');
const objectTitle = document.getElementById('object-title');
const manualInput = document.getElementById('manual-input');
const manualBtn = document.getElementById('manual-btn');
const mapStatus = document.getElementById('map-status');
let map;

// --- CAMERA FIX ---
async function initCamera() {
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ 
            video: { facingMode: 'environment' } 
        });
        video.srcObject = stream;
    } catch (err) {
        console.warn("Rear camera failed. Trying fallback...");
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ video: true });
            video.srcObject = stream;
        } catch (e) { 
            console.error(e);
            // Alert user if on HTTP
            if (window.location.protocol !== 'https:' && window.location.hostname !== 'localhost' && window.location.hostname !== '127.0.0.1') {
                alert("⚠️ CAMERA ERROR: Browsers block camera access on non-secure connections. Please switch to HTTPS or use Localhost.");
            } else {
                alert("Camera access denied. Please check permissions.");
            }
        }
    }
}

function renderResults(detectedName, materials) {
    resultsDiv.style.display = 'block';
    objectTitle.innerText = detectedName.toUpperCase();
    let html = '';
    for (const [key, value] of Object.entries(materials)) {
        html += `<div class="data-row"><span class="data-label">${key}</span><span class="data-value">${value}</span></div>`;
    }
    resultsContent.innerHTML = html;
}

// --- SCAN ---
scanBtn.addEventListener('click', async () => {
    scanBtn.disabled = true; scanBtn.innerText = "Analyzing...";
    overlay.style.display = 'block'; resultsDiv.style.display = 'none';
    canvas.width = video.videoWidth; canvas.height = video.videoHeight;
    canvas.getContext('2d').drawImage(video, 0, 0);
    const imageBase64 = canvas.toDataURL('image/jpeg');
    try {
        const response = await fetch('/scan', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({image: imageBase64}) });
        const data = await response.json(); renderResults(data.object, data.materials);
    } catch (e) { alert("Error connecting to AI."); }
    finally { scanBtn.disabled = false; scanBtn.innerText = "📸 Scan Device"; overlay.style.display = 'none'; }
});

// --- MANUAL ---
manualBtn.addEventListener('click', async () => {
    const query = manualInput.value.trim(); if (!query) return;
    try {
        const response = await fetch('/manual', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({query: query}) });
        const data = await response.json(); renderResults(data.object, data.materials);
    } catch (e) { console.error(e); }
});

initCamera();

// --- MAP ---
function initMap() {
    if (!navigator.geolocation) { mapStatus.innerText = "No Geo"; return; }
    navigator.geolocation.getCurrentPosition(pos => {
        const lat = pos.coords.latitude; const lon = pos.coords.longitude;
        mapStatus.innerText = "Searching...";
        map = L.map('map').setView([lat, lon], 13);
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(map);
        L.marker([lat, lon]).addTo(map).bindPopup("You").openPopup();
        findCenters(lat, lon);
    }, () => {
        mapStatus.innerText = "Location Denied";
        map = L.map('map').setView([20.59, 78.96], 5);
        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png').addTo(map);
    });
}
async function findCenters(lat, lon) {
    const query = `[out:json];(node["amenity"="recycling"](around:5000,${lat},${lon}););out;`;
    const url = `https://overpass-api.de/api/interpreter?data=${encodeURIComponent(query)}`;
    try {
        const res = await fetch(url); const data = await res.json();
        if (data.elements.length === 0) mapStatus.innerText = "No centers nearby.";
        else {
            mapStatus.innerText = `Found ${data.elements.length} centers.`;
            data.elements.forEach(p => L.marker([p.lat, p.lon]).addTo(map).bindPopup("Recycling Center"));
        }
    } catch (e) { mapStatus.innerText = "Map Error"; }
}
initMap();

// --- QUIZ (FULL 15 QUESTIONS) ---
const quizData = [
    {q:"Which precious metal is in SIM cards?", options:["Silver","Gold","Copper"], a:1, expl:"Gold resists corrosion."},
    {q:"Toxic in CRT TVs?", options:["Lead","Iron","Zinc"], a:0, expl:"Lead blocks X-rays."},
    {q:"Li-ion battery danger?", options:["Smell","Fire","None"], a:1, expl:"Punctures cause thermal runaway."},
    {q:"Crossed-out bin symbol means?", options:["Trash","Recycle Only","No Trash"], a:1, expl:"Do not throw in general trash."},
    {q:"Laptop mercury source?", options:["Battery","Screen","Keys"], a:1, expl:"Old LCDs use mercury vapor."},
    {q:"Gold in phones vs ore?", options:["Less","Same","300x More"], a:2, expl:"Urban mining is very efficient."},
    {q:"Most valuable CPU metal?", options:["Gold","Aluminum","Tin"], a:0, expl:"Pins are often gold-plated."},
    {q:"Plastic for bottles?", options:["PVC","PET","ABS"], a:1, expl:"PET is 100% recyclable."},
    {q:"Aluminum recycle code?", options:["41","10","01"], a:0, expl:"41 is the standard ALU code."},
    {q:"Best cable part to recycle?", options:["Plastic","Copper","Plug"], a:1, expl:"Copper can be reused infinitely."},
    {q:"Global e-waste recycled %?", options:["17.4%","50%","80%"], a:0, expl:"Most is dumped illegally."},
    {q:"Urban Mining means?", options:["City dig","Waste recovery","Bitcoin"], a:1, expl:"Extracting metals from trash."},
    {q:"Plastic decomposition time?", options:["10y","100y","450y+"], a:2, expl:"It turns into microplastics."},
    {q:"Top E-Waste Producer?", options:["USA","China","Norway"], a:1, expl:"China produces the most by volume."},
    {q:"Right to Repair?", options:["Fix it yourself","Free parts","Warranty"], a:0, expl:"Fighting against sealed devices."}
];

let qIdx = 0, score = 0;
document.getElementById('start-quiz-btn').onclick = () => { document.getElementById('quiz-container').style.display='flex'; qIdx=0; score=0; loadQ(); };
document.getElementById('close-quiz-btn').onclick = () => document.getElementById('quiz-container').style.display='none';
document.getElementById('next-q-btn').onclick = () => { qIdx++; if(qIdx<quizData.length) loadQ(); else endQ(); };

function loadQ() {
    const d = quizData[qIdx];
    document.getElementById('quiz-question').innerText = d.q;
    document.getElementById('quiz-progress').innerText = `${qIdx+1}/${quizData.length}`; // Update Progress
    document.getElementById('quiz-feedback').innerText = "";
    document.getElementById('next-q-btn').style.display = "none";
    const opts = document.getElementById('quiz-options'); opts.innerHTML="";
    d.options.forEach((o,i) => {
        const b = document.createElement('div'); b.className='quiz-option'; b.innerText=o;
        b.onclick=()=>check(i,b); opts.appendChild(b);
    });
}
function check(i,b) {
    if (document.getElementById('next-q-btn').style.display === "block") return;
    const d = quizData[qIdx];
    if (i===d.a) { b.classList.add('correct'); score+=10; document.getElementById('quiz-feedback').innerText="✅ Correct! "+d.expl; }
    else { b.classList.add('wrong'); document.getElementById('quiz-feedback').innerText="❌ Wrong. "+d.expl; }
    document.getElementById('next-q-btn').style.display="block";
}
// ... (Your existing quizData array stays the same) ...

function endQ() {
    // 1. Calculate Statistics
    const totalQuestions = quizData.length;
    const maxScore = totalQuestions * 10;
    const accuracy = Math.round((score / maxScore) * 100);
    
    let rank, color, analysisText;

    // 2. Determine Rank & Analysis
    if (accuracy >= 90) {
        rank = "🌟 Master Urban Miner";
        color = "#39FF14"; // Neon Green
        analysisText = "Outstanding! You possess expert-level knowledge of e-waste management. You are ready to lead sustainability initiatives.";
    } else if (accuracy >= 70) {
        rank = "♻️ Eco-Warrior";
        color = "#00B3FF"; // Electric Blue
        analysisText = "Great job! You have a strong foundation in recycling. Review the missed questions to master the toxic components.";
    } else if (accuracy >= 40) {
        rank = "⚠️ Apprentice Scavenger";
        color = "#FFEA00"; // Yellow
        analysisText = "You are learning! Focus on understanding the difference between recyclable metals and hazardous toxins.";
    } else {
        rank = "🚫 E-Waste Novice";
        color = "#f85149"; // Red
        analysisText = "A critical score. E-waste is dangerous; please use the 'Search Tool' in this app to learn more before disposing of gadgets.";
    }

    // 3. Generate Analysis HTML
    const analysisHTML = `
        <div style="text-align:center; animation: fadeIn 0.5s;">
            <h2 style="color:${color}; text-transform:uppercase; font-size:1.4rem; margin-bottom:5px; text-shadow: 0 0 10px ${color};">
                ${rank}
            </h2>
            
            <div style="font-size:3.5rem; font-weight:800; color:white; margin:10px 0;">
                ${score} <span style="font-size:1rem; color:#888; font-weight:normal;">/ ${maxScore} PTS</span>
            </div>

            <div style="background:rgba(255,255,255,0.1); height:8px; border-radius:10px; margin:20px auto; width:80%; overflow:hidden;">
                <div style="width:${accuracy}%; height:100%; background:${color}; box-shadow: 0 0 10px ${color}; transition: width 1s ease;"></div>
            </div>

            <div style="display:flex; justify-content:center; gap:15px; margin:25px 0;">
                <div style="background:#111; padding:10px 15px; border-radius:8px; border:1px solid #333; min-width:80px;">
                    <div style="font-size:0.75rem; color:#888;">ACCURACY</div>
                    <div style="color:${color}; font-weight:bold; font-size:1.2rem;">${accuracy}%</div>
                </div>
                <div style="background:#111; padding:10px 15px; border-radius:8px; border:1px solid #333; min-width:80px;">
                    <div style="font-size:0.75rem; color:#888;">ANSWERED</div>
                    <div style="color:#fff; font-weight:bold; font-size:1.2rem;">${totalQuestions}</div>
                </div>
            </div>

            <p style="color:#ccc; font-size:0.95rem; line-height:1.5; padding:0 10px; border-top:1px solid #333; paddingTop:15px;">
                <strong>Analysis:</strong> ${analysisText}
            </p>

            <button onclick="location.reload()" class="btn-primary" style="margin-top:25px; background:linear-gradient(45deg, ${color}, #222); border:none;">
                🔄 Restart Quiz
            </button>
        </div>
    `;

    // 4. Inject into DOM
    document.getElementById('quiz-question').innerText = "📊 Performance Analysis";
    document.getElementById('quiz-options').innerHTML = analysisHTML;
    document.getElementById('quiz-feedback').innerText = ""; // Hide simple feedback
    document.getElementById('next-q-btn').style.display = "none"; // Hide next button
    document.getElementById('quiz-progress').innerText = ""; // Hide counter

    // 5. Send Score to Backend
    fetch('/record_score', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ score: score, total: maxScore })
    });
}