from flask import Flask, session, request, redirect, url_for, render_template_string
import os, random
from datetime import datetime

# -------------------------------------------------
# Parametri di gioco
# -------------------------------------------------
NUM_MIN, NUM_MAX = 0, 1000
MAX_MOVES = 10

app = Flask(__name__)
# Usa una chiave da variabile d'ambiente o generane una casuale
app.secret_key = os.environ.get("FLASK_SECRET_KEY") or os.urandom(24)

# -----------------------------
# Helpers
# -----------------------------
def _clamp(n, lo, hi):
    return max(lo, min(hi, n))

def reset_game1():
    session['g1'] = {
        'target': random.randint(NUM_MIN, NUM_MAX),
        'moves_left': MAX_MOVES,
        'status': 'playing',  # playing | won | lost
        'history': []         # [{guess, hint}]
    }

def ensure_game1():
    if 'g1' not in session:
        reset_game1()

def reset_game2():
    session['g2'] = {
        'low': NUM_MIN,
        'high': NUM_MAX,
        'moves_left': MAX_MOVES,
        'status': 'playing',   # playing | won | contradicted | exhausted
        'steps': []            # [{step, low, guess, high, answer}]
    }

def ensure_game2():
    if 'g2' not in session:
        reset_game2()

def g2_current_guess():
    g2 = session['g2']
    return (g2['low'] + g2['high']) // 2

# -----------------------------
# UI Template (identico allo stile originale)
# -----------------------------
BASE_TMPL = r"""
<!doctype html>
<html lang="it">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>DICOTO-GAME!</title>
  <style>
    :root {
      --bg: #0f1220;
      --card: #171a2c;
      --muted: #aab1d6;
      --text: #f3f5ff;
      --accent: #7c5cff;
      --accent-2: #2ee6a6;
      --danger: #ff6b6b;
      --ok: #27c93f;
      --shadow: rgba(0,0,0,.35);
      --radius: 16px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; padding: 24px; background: radial-gradient(1200px 800px at 80% -10%, #1b1f3a, var(--bg));
      color: var(--text); font-family: system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, Cantarell, Noto Sans, "Helvetica Neue", Arial, "Apple Color Emoji", "Segoe UI Emoji";
    }
    .wrap { max-width: 1100px; margin: 0 auto; }

    .title {
      font-size: clamp(28px, 6vw, 68px);
      font-weight: 900; letter-spacing: 4px; text-transform: uppercase;
      display: flex; align-items: center; gap: 12px; margin-bottom: 8px;
      text-shadow: 0 0 0 #000, 3px 3px 0 #000, -3px 3px 0 #000, 3px -3px 0 #000, -3px -3px 0 #000;
    }
    .title .pixel { font-family: "Courier New", Courier, monospace; filter: contrast(1.2) saturate(1.2); }
    .badge { padding: 6px 10px; border-radius: 999px; background: linear-gradient(135deg, var(--accent), #4ec3ff); font-size: 12px; font-weight: 700; }

    .toolbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
    .hint { color: var(--muted); font-size: 14px; }

    .grid { display: grid; grid-template-columns: repeat(12, 1fr); gap: 18px; }
    .card { grid-column: span 12; background: linear-gradient(180deg, rgba(255,255,255,.02), rgba(0,0,0,.02)), var(--card); border-radius: var(--radius);
            box-shadow: 0 10px 30px var(--shadow); padding: 18px; }
    @media (min-width: 900px) { .card { grid-column: span 6; } }

    .card h2 { margin: 6px 0 8px; font-size: 22px; }
    .card p { color: var(--muted); margin-top: 0; }

    form.inline { display: flex; gap: 10px; align-items: stretch; margin: 12px 0; }
    input[type=number], input[type=text] { background: #0e1020; border: 1px solid #2a2e52; color: var(--text);
        border-radius: 12px; padding: 12px 14px; outline: none; font-size: 16px; width: 100%; }
    input[type=number]::-webkit-outer-spin-button, input[type=number]::-webkit-inner-spin-button { -webkit-appearance: none; margin: 0; }

    .btn { border: 0; border-radius: 12px; padding: 12px 16px; font-weight: 700; cursor: pointer; transition: transform .05s ease, box-shadow .2s ease; }
    .btn:active { transform: translateY(1px); }
    .btn-primary { background: linear-gradient(180deg, var(--accent), #623dff); color: white; }
    .btn-ghost { background: transparent; border: 1px solid #353a66; color: var(--text); }
    .btn-danger { background: linear-gradient(180deg, #ff7b7b, #ff4c4c); color: white; }
    .btn-ok { background: linear-gradient(180deg, #39e08d, #0fbd64); color: #052b1a; }
    .pill { display: inline-block; padding: 6px 10px; border-radius: 999px; font-size: 12px; font-weight: 700; }
    .pill-info { background: #23274a; color: var(--muted); border: 1px solid #323767; }

    .history { border: 1px solid #2a2e52; border-radius: 12px; overflow: hidden; }
    .history table { width: 100%; border-collapse: collapse; font-size: 14px; }
    .history th, .history td { padding: 10px 12px; border-bottom: 1px solid #23264a; }
    .history th { text-align: left; color: #c6ccff; background: #151833; }
    .history tr:last-child td { border-bottom: 0; }

    .flex { display: flex; gap: 10px; flex-wrap: wrap; align-items: center; }
    .status { font-weight: 800; display: block; margin: 0 0 12px; } }
    .ok { color: var(--accent-2); }
    .bad { color: var(--danger); }

    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.55); display: none; align-items: center; justify-content: center; padding: 20px; }
    .modal { background: var(--card); border-radius: var(--radius); width: min(760px, 100%); box-shadow: 0 20px 60px var(--shadow); padding: 18px; }
    .modal h3 { margin-top: 0; }
    .modal .close { float: right; }
    .qmark { width: 40px; height: 40px; display: grid; place-items: center; border-radius: 50%; border: 1px solid #353a66; cursor: pointer; }

    footer { margin-top: 26px; color: var(--muted); font-size: 12px; text-align: center; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="toolbar">
      <div class="title"><span class="badge">NEW</span> <span class="pixel">DICOTO-GAME!</span></div>
      <button class="qmark btn btn-ghost" onclick="openHelp()">?</button>
    </div>

    <p class="hint">Due mini-giochi sulla <strong>ricerca dicotomica</strong>: prova tu a indovinare, oppure lascia che sia il programma a farlo in massimo 10 mosse.</p>

    <div class="grid">
      <!-- Game 1: You guess -->
      <section class="card">
        <h2>Gioco 1 · Indovina tu</h2>
        <p>Ho pensato a un numero tra <strong>0</strong> e <strong>1000</strong>. Hai <strong>{{g1.moves_left}}</strong> mosse. Prova a indovinare!</p>
        <div class="flex">
          {% if g1.status == 'playing' %}
          <form class="inline" method="post" action="{{ url_for('game1_guess') }}">
            <input name="guess" inputmode="numeric" pattern="[0-9]*" type="number" min="0" max="1000" placeholder="La tua ipotesi…" required />
            <button class="btn btn-primary" type="submit">Prova</button>
            <a class="btn btn-ghost" href="{{ url_for('game1_new') }}">Nuova partita</a>
          </form>
          {% else %}
            {% if g1.status == 'won' %}
              <span class="status ok">🎉 Hai vinto! Il numero era {{ g1.target }}.</span>
            {% elif g1.status == 'lost' %}
              <span class="status bad">😵 Hai finito le mosse. Il numero era {{ g1.target }}.</span>
            {% endif %}
            <a class="btn btn-ok" href="{{ url_for('game1_new') }}">Gioca di nuovo</a>
          {% endif %}
        </div>

        {% if g1.history %}
        <div class="history" style="margin-top:12px;">
          <table>
            <thead><tr><th>#</th><th>Tuo tentativo</th><th>Risposta</th></tr></thead>
            <tbody>
            {% for row in g1.history %}
              <tr>
                <td>{{ loop.index }}</td>
                <td>{{ row.guess }}</td>
                <td>{{ row.hint }}</td>
              </tr>
            {% endfor %}
            </tbody>
          </table>
        </div>
        {% endif %}
      </section>

      <!-- Game 2: Program guesses -->
      <section class="card">
        <h2>Gioco 2 · Indovina il programma</h2>
        <p>Pensa a un numero tra <strong>0</strong> e <strong>1000</strong> (non dirlo!). Io farò domande mirate. Mosse rimaste: <strong>{{ g2.moves_left }}</strong>.</p>

        {% set guess = (g2.low + g2.high) // 2 %}

        {% if g2.status == 'playing' %}
          <div class="pill pill-info">Intervallo: [{{ g2.low }}, {{ g2.high }}] · Provo con <strong>{{ guess }}</strong>?</div>
          <form class="inline" method="post" action="{{ url_for('game2_answer') }}">
            <input type="hidden" name="guess" value="{{ guess }}">
            <button class="btn btn-ok" name="answer" value="equal" type="submit">Esatto</button>
            <button class="btn btn-primary" name="answer" value="higher" type="submit">Il mio numero è più alto</button>
            <button class="btn btn-danger" name="answer" value="lower" type="submit">Il mio numero è più basso</button>
            <a class="btn btn-ghost" href="{{ url_for('game2_new') }}">Nuova partita</a>
          </form>
        {% else %}
          {% if g2.status == 'won' %}
            <div class="status ok">🤖 Il numero è <strong>{{ (g2.low + g2.high) // 2 }}</strong>. Indovinato!</div>
          {% elif g2.status == 'contradicted' %}
            <div class="status bad">⚠️ Risposte in contraddizione (intervallo vuoto). Ricominciamo?</div>
          {% elif g2.status == 'exhausted' %}
            <div class="status bad">😬 Mosse esaurite prima della certezza. Vuoi riprovare?</div>
          {% endif %}
          <a class="btn btn-ok" href="{{ url_for('game2_new') }}">Gioca di nuovo</a>
        {% endif %}

        {% if g2.steps %}
        <div class="history" style="margin-top:12px;">
          <table>
            <thead><tr><th>#</th><th>Intervallo</th><th>Ipotesi</th><th>Risposta</th></tr></thead>
            <tbody>
              {% for s in g2.steps %}
                <tr>
                  <td>{{ s.step }}</td>
                  <td>[{{ s.low }}, {{ s.high }}]</td>
                  <td>{{ s.guess }}</td>
                  <td>{{ s.answer }}</td>
                </tr>
              {% endfor %}
            </tbody>
          </table>
        </div>
        {% endif %}
      </section>
    </div>

    <footer>
      <div>Made with Flask · {{ now }}</div>
    </footer>
  </div>

  <!-- Help modal -->
  <div class="modal-backdrop" id="helpModal" aria-hidden="true">
    <div class="modal" role="dialog" aria-modal="true" aria-labelledby="helpTitle">
      <button class="btn btn-ghost close" onclick="closeHelp()">Chiudi</button>
      <h3 id="helpTitle">Come si gioca</h3>
      <p><strong>Gioco 1</strong>: il programma sceglie segretamente un numero da 0 a 1000. Hai 10 mosse. Dopo ogni tentativo ti dico se il numero è più alto o più basso. La strategia ottimale è la <em>ricerca dicotomica</em>: dimezza sempre l'intervallo.</p>
      <p><strong>Gioco 2</strong>: tu pensi un numero, e io lo indovino in massimo 10 mosse. Premi uno dei tre pulsanti per dirmi se la mia ipotesi è corretta, troppo bassa o troppo alta. I miei passaggi e l'intervallo attuale sono visibili nella tabella.</p>
      <p>Nota: se le risposte sono incoerenti (per esempio dici prima "più alto" e poi "più basso" in modo da escludere tutti i numeri), apparirà un avviso di <em>contraddizione</em>.</p>
    </div>
  </div>

  <script>
    function openHelp(){ document.getElementById('helpModal').style.display='flex'; }
    function closeHelp(){ document.getElementById('helpModal').style.display='none'; }
  </script>
</body>
</html>
"""

# -----------------------------
# Routes
# -----------------------------
@app.route("/")
def index():
    ensure_game1()
    ensure_game2()
    return render_template_string(
        BASE_TMPL,
        g1=session['g1'],
        g2=session['g2'],
        now=datetime.now().strftime("%d/%m/%Y %H:%M")
    )

# --- Game 1 (user guesses) ---
@app.route("/game1/new")
def game1_new():
    reset_game1()
    return redirect(url_for('index'))

@app.route("/game1/guess", methods=["POST"])
def game1_guess():
    ensure_game1()
    g1 = session['g1']
    if g1['status'] != 'playing':
        return redirect(url_for('index'))

    try:
        guess = int((request.form.get('guess') or '').strip())
    except ValueError:
        return redirect(url_for('index'))

    guess = _clamp(guess, NUM_MIN, NUM_MAX)

    if g1['moves_left'] <= 0:
        g1['status'] = 'lost'
    else:
        g1['moves_left'] -= 1
        if guess == g1['target']:
            g1['status'] = 'won'
            hint = '🎯 Esatto!'
        elif guess < g1['target']:
            hint = '🔼 Più alto'
        else:
            hint = '🔽 Più basso'
        g1['history'].append({'guess': guess, 'hint': hint})
        if g1['moves_left'] == 0 and g1['status'] == 'playing':
            g1['status'] = 'lost'

    session['g1'] = g1
    return redirect(url_for('index'))

# --- Game 2 (program guesses) ---
@app.route("/game2/new")
def game2_new():
    reset_game2()
    return redirect(url_for('index'))

@app.route("/game2/answer", methods=["POST"])
def game2_answer():
    ensure_game2()
    g2 = session['g2']
    if g2['status'] != 'playing':
        return redirect(url_for('index'))

    answer = request.form.get('answer')  # 'higher' | 'lower' | 'equal'
    guess = g2_current_guess()

    # Log passo corrente
    step_num = len(g2['steps']) + 1
    g2['steps'].append({
        'step': step_num,
        'low': g2['low'],
        'high': g2['high'],
        'guess': guess,
        'answer': {
            'higher': 'Più alto',
            'lower': 'Più basso',
            'equal': 'Esatto'
        }.get(answer, '?')
    })

    if g2['moves_left'] <= 0:
        g2['status'] = 'exhausted'
    else:
        g2['moves_left'] -= 1
        if answer == 'equal':
            g2['status'] = 'won'
        elif answer == 'higher':
            g2['low'] = guess + 1
        elif answer == 'lower':
            g2['high'] = guess - 1

        if g2['low'] > g2['high'] and g2['status'] == 'playing':
            g2['status'] = 'contradicted'

        if g2['moves_left'] == 0 and g2['status'] == 'playing':
            g2['status'] = 'exhausted'

    session['g2'] = g2
    return redirect(url_for('index'))

if __name__ == "__main__":
    # Avvio “sobrio”: niente debug in chiaro
    app.run(debug=False, host=os.environ.get("HOST", "0.0.0.0"), port=int(os.environ.get("PORT", 5000)))
