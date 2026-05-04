from .concepts_lab9 import CONCEPTS

INDEX_HTML = """
<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\">
  <title>Robo-TA - Lab 9 (Java)</title>
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
  <style>
    :root {
      --bg: #0f172a;
      --card-bg: #0b1120;
      --accent: #38bdf8;
      --accent-soft: rgba(56, 189, 248, 0.15);
      --accent-strong: #facc15;
      --border-subtle: #1e293b;
      --text-main: #e5e7eb;
      --text-muted: #9ca3af;
      --success: #4ade80;
      --warn: #f97316;
      --code-bg: #020617;
      --shadow-soft: 0 18px 40px rgba(15,23,42,0.7);
      --radius-lg: 18px;
    }
    * { box-sizing: border-box; }
    html, body {
      margin: 0;
      padding: 0;
      min-height: 100%;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, \"Segoe UI\", sans-serif;
      background: radial-gradient(circle at top, #1e293b, #020617);
      color: var(--text-main);
    }
    body { display: flex; align-items: center; justify-content: center; padding: 24px; }
    .shell {
      max-width: 1180px;
      width: 100%;
      background: linear-gradient(135deg, rgba(56,189,248,0.08), rgba(15,23,42,0.95));
      border-radius: 24px;
      padding: 2px;
    }
    .app {
      display: grid;
      grid-template-columns: minmax(0, 1.55fr) minmax(0, 1.15fr);
      gap: 24px;
      padding: 24px 28px;
      border-radius: 22px;
      background:
        radial-gradient(circle at top left, rgba(56,189,248,0.08), transparent 60%),
        radial-gradient(circle at bottom right, rgba(250,204,21,0.06), transparent 55%),
        var(--card-bg);
      box-shadow: var(--shadow-soft);
      border: 1px solid var(--border-subtle);
    }
    @media (max-width: 960px) { .app { grid-template-columns: minmax(0, 1fr); } }
    .header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 16px;
      margin-bottom: 18px;
    }
    .title-block h1 {
      margin: 0;
      font-size: 1.45rem;
      letter-spacing: 0.02em;
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }
    .badge {
      font-size: 0.68rem;
      text-transform: uppercase;
      letter-spacing: 0.12em;
      padding: 3px 9px;
      border-radius: 999px;
      background: var(--accent-soft);
      color: var(--accent);
      border: 1px solid rgba(56,189,248,0.5);
      white-space: nowrap;
    }
    .subtitle {
      margin: 6px 0 0;
      font-size: 0.92rem;
      color: var(--text-muted);
      max-width: 720px;
    }
    .status-chip {
      font-size: 0.8rem;
      padding: 6px 10px;
      border-radius: 999px;
      border: 1px solid rgba(148, 163, 184, 0.5);
      display: inline-flex;
      align-items: center;
      gap: 6px;
      color: var(--text-muted);
      background: rgba(15,23,42,0.8);
      white-space: nowrap;
    }
    .status-dot {
      width: 7px;
      height: 7px;
      border-radius: 999px;
      background: var(--success);
      box-shadow: 0 0 8px rgba(74,222,128,0.8);
    }
    .panel {
      background: rgba(15,23,42,0.85);
      border-radius: var(--radius-lg);
      padding: 16px 18px;
      border: 1px solid var(--border-subtle);
    }
    .panel-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;
      gap: 10px;
      flex-wrap: wrap;
    }
    .panel-title { font-size: 0.95rem; font-weight: 600; }
    .panel-tag {
      font-size: 0.7rem;
      padding: 3px 8px;
      border-radius: 999px;
      border: 1px solid rgba(148,163,184,0.4);
      color: var(--text-muted);
    }
    label {
      display: block;
      font-size: 0.8rem;
      margin: 10px 0 6px;
      color: var(--text-muted);
    }
    select, textarea, input {
      width: 100%;
      border-radius: 12px;
      border: 1px solid rgba(148,163,184,0.35);
      background: rgba(2,6,23,0.75);
      color: var(--text-main);
      padding: 10px 11px;
      outline: none;
      font-size: 0.92rem;
    }
    textarea { resize: vertical; line-height: 1.35; }
    #questionText { min-height: 92px; }
    #codeText {
      min-height: 190px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, \"Liberation Mono\", \"Courier New\", monospace;
      font-size: 0.85rem;
      background: var(--code-bg);
    }
    select:focus, textarea:focus, input:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 1px rgba(56,189,248,0.5);
    }
    .helper-text {
      margin-top: 8px;
      font-size: 0.76rem;
      color: var(--text-muted);
      line-height: 1.45;
    }
    .btn-row {
      display: flex;
      justify-content: flex-end;
      gap: 10px;
      margin-top: 12px;
      flex-wrap: wrap;
    }
    .btn {
      border-radius: 999px;
      border: none;
      padding: 8px 16px;
      font-size: 0.86rem;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.05s ease-out, box-shadow 0.1s ease-out, background 0.1s ease-out;
    }
    .btn-primary {
      background: linear-gradient(135deg, var(--accent), var(--accent-strong));
      color: #020617;
      box-shadow: 0 10px 20px rgba(56,189,248,0.35);
    }
    .btn-primary:hover {
      transform: translateY(-1px);
      box-shadow: 0 14px 26px rgba(56,189,248,0.55);
    }
    .btn-secondary {
      background: rgba(15,23,42,0.9);
      color: var(--text-muted);
      border: 1px solid rgba(148,163,184,0.4);
    }
    .btn-secondary:hover { background: rgba(15,23,42,1); }
    .response-box {
      margin-top: 6px;
      padding: 12px 12px;
      border-radius: 12px;
      background: radial-gradient(circle at top left, var(--accent-soft), rgba(15,23,42,0.95));
      border: 1px solid var(--border-subtle);
      min-height: 108px;
      font-size: 0.92rem;
      line-height: 1.5;
      color: var(--text-main);
      white-space: pre-wrap;
    }
    .meta {
      margin-top: 10px;
      font-size: 0.78rem;
      color: var(--text-muted);
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
    }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 4px 8px;
      border-radius: 999px;
      border: 1px solid rgba(148,163,184,0.4);
      background: rgba(15,23,42,0.6);
    }
    .pill strong { color: var(--accent-strong); font-weight: 700; }
    .robot-state-grid {
      margin-top: 14px;
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 10px;
    }
    .robot-card {
      padding: 10px 12px;
      border-radius: 12px;
      border: 1px solid rgba(148,163,184,0.2);
      background: rgba(2,6,23,0.45);
    }
    .robot-card .label {
      display: block;
      margin: 0 0 4px;
      font-size: 0.72rem;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      color: var(--text-muted);
    }
    .robot-card .value {
      font-size: 0.92rem;
      font-weight: 600;
      color: var(--text-main);
      word-break: break-word;
    }
    .warn-note {
      margin-top: 12px;
      padding: 10px 12px;
      border-radius: 12px;
      background: rgba(249,115,22,0.09);
      border: 1px solid rgba(249,115,22,0.28);
      color: #fdba74;
      font-size: 0.8rem;
      line-height: 1.45;
    }
    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }
  </style>
</head>
<body>
  <div class=\"shell\">
    <div class=\"app\">
      <section>
        <header class=\"header\">
          <div class=\"title-block\">
            <h1>Robo-TA <span class=\"badge\">Custom Lab - Java</span></h1>
            <p class=\"subtitle\">
              Ask your question about Lab 9 weather activities. Paste a small Java snippet if helpful.
              WebUI replies stay in the browser. YeRo speech is reserved for speech interactions and class announcements.
            </p>
          </div>
          <div class=\"status-chip\">
            <span class=\"status-dot\"></span>
            Connected to YeRo
          </div>
        </header>
        <div class=\"panel\">
          <div class=\"panel-header\">
            <span class=\"panel-title\">Student submission</span>
            <span class=\"panel-tag\">WebUI</span>
          </div>
          <label for=\"studentId\">Student</label>
          <select id=\"studentId\">
            <option>Student 1</option>
            <option>Student 2</option>
            <option>Student 3</option>
          </select>
          <label for=\"questionText\">Your question (in your own words)</label>
          <textarea id=\"questionText\" placeholder=\"Example: Why is my average temperature wrong when -999 is in the array?\"></textarea>
          <label for=\"codeText\">Relevant Java snippet (optional)</label>
          <textarea id=\"codeText\" placeholder=\"Paste a small relevant snippet here (optional)...\"></textarea>
          <div class=\"helper-text\">
            Robo-TA will give short hints. If you ask again, it will become more specific.
            If you demonstrate understanding in your own words without code for debugging,
            Robo-TA may mark that concept as completed.
          </div>
          <div class=\"btn-row\">
            <button class=\"btn btn-secondary\" type=\"button\" onclick=\"clearAll()\">Clear</button>
            <button class=\"btn btn-primary\" type=\"button\" onclick=\"submitNow()\">Ask Robo-TA</button>
          </div>
        </div>
      </section>
      <section>
        <div class=\"panel\">
          <div class=\"panel-header\">
            <span class=\"panel-title\">Robo-TA feedback</span>
            <span class=\"panel-tag\">Browser only</span>
          </div>
          <div id=\"response\" class=\"response-box\">Waiting for your question...</div>
          <div class=\"meta\">
            <span class=\"pill\">Detected: <strong id=\"qid\">-</strong></span>
            <span class=\"pill\">Attempt: <strong id=\"attempt\">-</strong></span>
            <span class=\"pill\">Completed: <strong id=\"completed\">-</strong></span>
            <span class=\"pill\">Latency: <strong id=\"lat\">-</strong> ms</span>
          </div>
          <div class=\"robot-state-grid\">
            <div class=\"robot-card\">
              <span class=\"label\">Robot mode</span>
              <span class=\"value\" id=\"robotMode\">-</span>
            </div>
            <div class=\"robot-card\">
              <span class=\"label\">Robot busy</span>
              <span class=\"value\" id=\"robotBusy\">-</span>
            </div>
            <div class=\"robot-card\">
              <span class=\"label\">Current student</span>
              <span class=\"value\" id=\"robotStudent\">-</span>
            </div>
            <div class=\"robot-card\">
              <span class=\"label\">Pending broadcast</span>
              <span class=\"value\" id=\"robotPending\">-</span>
            </div>
          </div>
          <div class=\"warn-note\">
            YeRo can only do one embodied task at a time. WebUI submissions still work while the robot is navigating,
            speaking to a student, or announcing to the class.
          </div>
        </div>
      </section>
    </div>
  </div>
<script>
function clearAll() {
  document.getElementById('questionText').value = '';
  document.getElementById('codeText').value = '';
  document.getElementById('response').textContent = 'Cleared. Ask a question when ready.';
  document.getElementById('qid').textContent = '-';
  document.getElementById('attempt').textContent = '-';
  document.getElementById('completed').textContent = '-';
  document.getElementById('lat').textContent = '-';
}
async function submitNow() {
  const student_id = document.getElementById('studentId').value;
  const question_text = document.getElementById('questionText').value;
  const code = document.getElementById('codeText').value;
  const respDiv = document.getElementById('response');
  respDiv.textContent = 'Sending to Robo-TA...';
  const t0 = performance.now();
  try {
    const res = await fetch('/submit', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ student_id, question_text, code })
    });
    const data = await res.json();
    const dt = Math.round(performance.now() - t0);
    if (data.error) {
      respDiv.textContent = 'Error: ' + data.error;
      return;
    }
    respDiv.textContent = data.reply || '';
    document.getElementById('qid').textContent = data.question_id || '-';
    document.getElementById('attempt').textContent = String(data.attempt_number || '-');
    document.getElementById('completed').textContent = data.completed ? 'yes' : 'no';
    document.getElementById('lat').textContent = String(data.latency_ms || dt);
  } catch (e) {
    respDiv.textContent = 'Network error: ' + e;
  }
}
async function pollRobot() {
  try {
    const res = await fetch('/robot/status', {cache: 'no-store'});
    const data = await res.json();
    document.getElementById('robotMode').textContent = data.mode || '-';
    document.getElementById('robotBusy').textContent = data.busy ? 'yes' : 'no';
    document.getElementById('robotStudent').textContent = data.current_student || '-';
    document.getElementById('robotPending').textContent = data.pending_broadcast ? 'yes' : 'no';
  } catch (e) {}
}
pollRobot();
setInterval(pollRobot, 1500);
</script>
</body>
</html>
"""

PROJECTOR_HTML = """
<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\">
  <title>Robo-TA Projector</title>
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">
  <style>
    body { margin:0; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; background: radial-gradient(circle at top, #1e293b, #020617); color:#e5e7eb; }
    .wrap { min-height:100vh; padding:56px 64px; display:flex; justify-content:center; }
    .card { width:min(1300px, 100%); border:1px solid #1e293b; background:rgba(17,24,39,0.72); border-radius:18px; padding:28px 30px; box-shadow:0 18px 44px rgba(0,0,0,0.35); }
    .title { margin:0 0 12px; font-size:48px; }
    .msg { margin-top:18px; font-size:34px; white-space:pre-wrap; }
    pre { margin-top:16px; padding:18px; border-radius:14px; border:1px solid #1e293b; background:rgba(2,6,23,0.75); font-size:22px; overflow-x:auto; }
    .idle { font-size:48px; font-weight:750; margin:0; }
    .idle-sub { margin-top:16px; color:#9ca3af; font-size:22px; }
  </style>
</head>
<body>
  <div class=\"wrap\"><div class=\"card\" id=\"card\"></div></div>
<script>
async function poll() {
  try {
    const res = await fetch("/broadcast/status", {cache:"no-store"});
    const data = await res.json();
    const el = document.getElementById("card");
    if (!data.active) {
      el.innerHTML = '<h1 class="idle">No class-wide announcement right now.</h1><div class="idle-sub">Waiting for an instructor broadcast.</div>';
      return;
    }
    const code = data.code_snippet ? ('<pre>' + data.code_snippet.replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;") + '</pre>') : '';
    el.innerHTML = '<h1 class="title">' + (data.title || 'Class Note') + '</h1><div class="msg">' + (data.message || '') + '</div>' + code;
  } catch (e) {}
}
poll();
setInterval(poll, 1500);
</script>
</body>
</html>
"""
INSTRUCTOR_HTML = """
<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\">
  <title>Robo-TA Instructor</title>
  <meta http-equiv=\"refresh\" content=\"3\">
  <style>
    body { margin:0; padding:24px; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; background: radial-gradient(circle at top, #1e293b, #020617); color:#e5e7eb; }
    .wrap { max-width:1280px; margin:0 auto; display:grid; gap:20px; }
    .hero, .panel { background: rgba(15,23,42,0.85); border-radius:18px; padding:20px; border:1px solid #1e293b; box-shadow:0 18px 40px rgba(15,23,42,0.7); }
    .hero h1 { margin:0 0 8px; font-size:1.5rem; }
    .sub { color:#9ca3af; margin:0; }
    table { width:100%; border-collapse:collapse; }
    th, td { border:1px solid #1e293b; padding:10px 12px; text-align:center; }
    th { background:#111827; }
    td.label { text-align:left; background:#111827; font-weight:650; }
    .ok { background: rgba(74,222,128,0.12); }
    .stuck { background: rgba(250,204,21,0.10); }
    .none { background: rgba(148,163,184,0.06); color:#9ca3af; }
    select, textarea, input { width:100%; padding:10px; border-radius:10px; background:#020617; color:#e5e7eb; border:1px solid #1e293b; }
    textarea { min-height:90px; resize:vertical; }
    .form-grid { display:grid; grid-template-columns:1fr 1fr; gap:12px; }
    .controls, .row { display:flex; gap:10px; flex-wrap:wrap; margin-top:12px; align-items:center; }
    .btn { border-radius:999px; padding:8px 14px; cursor:pointer; font-weight:700; border:1px solid #1e293b; background:rgba(2,6,23,0.6); color:#9ca3af; }
    .btn-primary { border:none; background:linear-gradient(135deg,#38bdf8,#facc15); color:#020617; }
    .btn-danger { border:1px solid rgba(249,115,115,0.45); background:rgba(249,115,115,0.12); color:#f97373; }
    .status { color:#9ca3af; font-size:0.9rem; }
    a { color:#38bdf8; text-decoration:none; } a:hover { text-decoration:underline; }
    @media (max-width:900px) { .form-grid { grid-template-columns:1fr; } }
  </style>
</head>
<body>
  <div class=\"wrap\">
    <section class=\"hero\">
      <h1>Robo-TA Instructor</h1>
      <p class=\"sub\">Monitor progress, identify hot concepts, and send class-wide broadcasts. Refreshes every 3 seconds.</p>
    </section>
    <section class=\"panel\">
      <h3>Completion grid + attempt pressure</h3>
      <table>
        <thead><tr><th>Student</th>{% for c in concepts %}<th>{{ c.qid }}</th>{% endfor %}</tr></thead>
        <tbody>
        {% for s in students %}
          <tr><td class=\"label\">{{ s }}</td>{% for c in concepts %}{% set cell = grid[s][c.qid] %}<td class=\"{{ cell['cls'] }}\">{{ cell['txt'] }}</td>{% endfor %}</tr>
        {% endfor %}
        </tbody>
      </table>
    </section>
    <section class=\"panel\">
      <h3>Broadcast to projector</h3>
      <div class=\"form-grid\">
        <div>
          <div class=\"status\">Question (optional)</div>
          <select id=\"bcQid\"><option value=\"\">(no specific question)</option>{% for c in concepts %}<option value=\"{{ c.qid }}\">{{ c.qid }} - {{ c.title }}</option>{% endfor %}</select>
        </div>
        <div>
          <div class=\"status\">Title (optional)</div>
          <input id=\"bcTitle\" placeholder=\"Example: Quick reminder\">
        </div>
      </div>
      <div style=\"margin-top:12px;\"><div class=\"status\">Message</div><textarea id=\"bcMsg\" placeholder=\"Type the whole-class message...\"></textarea></div>
      <div style=\"margin-top:12px;\"><div class=\"status\">Optional example snippet</div><textarea id=\"bcCode\" placeholder=\"Example snippet (optional)...\"></textarea></div>
      <div class=\"controls\">
        <button class=\"btn\" onclick=\"fillSuggestion()\">Use suggestion</button>
        <button class=\"btn btn-danger\" onclick=\"clearBroadcast()\">Clear broadcast</button>
        <button class=\"btn btn-primary\" onclick=\"sendBroadcast()\">Broadcast</button>
        <span id=\"bcStatus\" class=\"status\"></span>
      </div>
      <div class=\"controls\">
        <label style=\"display:flex; gap:8px; align-items:center; cursor:pointer;\"><input id=\"autoEnabled\" type=\"checkbox\" checked><span class=\"status\">Auto-broadcast shared difficulty</span></label>
        <span class=\"status\">Delay</span>
        <input id=\"autoDelay\" type=\"number\" min=\"0\" max=\"60\" value=\"0\" style=\"width:90px;\">
        <span class=\"status\">sec</span>
        <button class=\"btn\" onclick=\"saveAutoCfg()\">Save</button>
        <span id=\"autoStatus\" class=\"status\"></span>
      </div>
    </section>
    <section class=\"panel\">
      <h3>Hot concepts</h3>
      {% for item in hot %}<div>- <strong style=\"color:#facc15;\">{{ item[0] }}</strong> : {{ item[1] }} attempts</div>{% else %}<div class=\"status\">No attempts recorded yet.</div>{% endfor %}
      <div class=\"row\">
        <a href=\"/download_metrics\" target=\"_blank\">Download metrics CSV</a>
        <a href=\"/download_evaluation_csv\" target=\"_blank\">Download evaluation CSV</a>
        <a href=\"/projector\" target=\"_blank\">Projector page</a>
        <a href=\"/\" target=\"_blank\">Student page</a>
      </div>
    </section>
  </div>
<script>
const SUGGEST = {
  "Q1": "Reminder: Lab 9 needs WeatherMonth and WeatherComputation to match the UML and method signatures exactly.",
  "Q2": "Reminder: readMaxTempFile should open the named file, read day-temperature pairs, and store each value at index day - 1 only when the day is in range.",
  "Q3": "Reminder: Activity 1 toString should print the month name and a Day/Max table, replacing -999 with N/A and using the required widths.",
  "Q4": "Reminder: Activity 2 methods averageTemperature, highestTemperature, lowestTemperature, and numberMissing should treat -999 as missing data.",
  "Q5": "Reminder: For Activity 2, valid temperatures count toward averages and highs/lows, while -999 values are excluded or counted as missing.",
  "Q6": "Reminder: Activity 3 adds minTemperature, its accessor/mutator, constructor initialization to -999, setDayMinTemp, and readMinTempFile.",
  "Q7": "Reminder: Activity 3 requires both displayWeatherMonth and toString to include a Min column with the correct spacing and N/A handling.",
  "Q8": "Reminder: Postlab hdd, cdd, monthHdd, and monthCdd should use the daily average temperature, return 0.0 for missing or invalid data, and sum across the month.",
  "Q9": "Reminder: Lab 9 tests are strict about UML, exact method signatures, formatting, missing-data rules, and Web-CAT correctness."
};
function setBcStatus(msg){ document.getElementById("bcStatus").textContent = msg || ""; }
function fillSuggestion(){ const qid = document.getElementById("bcQid").value; const msg = document.getElementById("bcMsg"); if (!msg.value.trim()) msg.value = SUGGEST[qid] || "Quick reminder: focus on the concept, then re-test your code."; }
async function sendBroadcast(){
  const qid = document.getElementById("bcQid").value;
  const title = document.getElementById("bcTitle").value.trim();
  const message = document.getElementById("bcMsg").value.trim();
  const code = document.getElementById("bcCode").value;
  if (!message) { setBcStatus("Please enter a message."); return; }
  setBcStatus("Broadcasting...");
  try {
    const res = await fetch("/broadcast", { method:"POST", headers:{"Content-Type":"application/json"}, body: JSON.stringify({question_id:qid, title:title, message:message, code_snippet:code}) });
    const data = await res.json();
    if (data.error) { setBcStatus("Error: " + data.error); return; }
    setBcStatus(data.queued ? "Broadcast queued." : "Broadcast sent.");
  } catch (e) { setBcStatus("Network error: " + e); }
}
async function loadAutoCfg(){ try { const res = await fetch("/auto_broadcast/config"); const data = await res.json(); if (data && typeof data.enabled !== "undefined") { document.getElementById("autoEnabled").checked = !!data.enabled; document.getElementById("autoDelay").value = String(data.delay_seconds || 0); } } catch (e) {} }
function setAutoStatus(msg){ document.getElementById("autoStatus").textContent = msg || ""; }
async function saveAutoCfg(){
  const enabled = document.getElementById("autoEnabled").checked;
  const delay = parseInt(document.getElementById("autoDelay").value || "0", 10);
  setAutoStatus("Saving...");
  try {
    const res = await fetch("/auto_broadcast/config", { method:"POST", headers:{"Content-Type":"application/json"}, body: JSON.stringify({enabled:enabled, delay_seconds:delay}) });
    const data = await res.json();
    if (data.error) { setAutoStatus("Error: " + data.error); return; }
    setAutoStatus("Saved.");
  } catch (e) { setAutoStatus("Network error: " + e); }
}
async function clearBroadcast(){
  setBcStatus("Clearing...");
  try {
    const res = await fetch("/broadcast/clear", { method:"POST" });
    const data = await res.json();
    if (data.error) { setBcStatus("Error: " + data.error); return; }
    setBcStatus("Broadcast cleared.");
  } catch (e) { setBcStatus("Network error: " + e); }
}
loadAutoCfg();
</script>
</body>
</html>
"""
