=====================================
        DICOTO-GAME!
=====================================

Mini-app Flask con due giochi sulla ricerca dicotomica:
 - Gioco 1: indovina tu il numero.
 - Gioco 2: lascia che il programma lo indovini.

-------------------------------------
INSTALLAZIONE LOCALE
-------------------------------------

1. Crea un ambiente virtuale (opzionale ma consigliato)
   python -m venv venv
   source venv/bin/activate        (Linux/Mac)
   venv\Scripts\activate           (Windows)

2. Installa le dipendenze:
   pip install -r requirements.txt

3. Avvia il server:
   python dicoto.py

4. Apri il browser e vai su:
   http://127.0.0.1:5000

-------------------------------------
DEPLOY (Heroku / Render / Railway)
-------------------------------------

- Assicurati di avere i file:
    - dicoto.py
    - requirements.txt
    - Procfile

- Imposta una chiave segreta in variabile d’ambiente:
    FLASK_SECRET_KEY=<qualcosa_di_random>

- Esegui:
    gunicorn dicoto:app

-------------------------------------
NOTE TECNICHE
-------------------------------------
- Framework: Flask
- Nessun database necessario
- Sessioni Flask in cookie firmati
- Tutta la logica è in memoria (stateless tra avvii)
- Porta configurabile tramite variabile d’ambiente PORT
