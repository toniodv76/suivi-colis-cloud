import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, jsonify, session, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'change-moi-en-production')

raw_db_url = os.environ.get('DATABASE_URL')
if raw_db_url:
    raw_db_url = raw_db_url.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = raw_db_url
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///colis.db'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

ADMIN_PIN = os.environ.get('ADMIN_PIN', '1234')

class Colis(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    client = db.Column(db.String(200), nullable=False)
    adresse = db.Column(db.Text, nullable=False)
    contenu = db.Column(db.Text, nullable=False)
    statut = db.Column(db.String(20), nullable=False, default='A FAIRE')
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

def is_logged():
    return session.get('ok') is True

@app.before_request
def create_tables():
    db.create_all()

@app.route('/login', methods=['GET', 'POST'])
def login():
    erreur = None
    if request.method == 'POST':
        if request.form.get('pin') == ADMIN_PIN:
            session['ok'] = True
            return redirect(url_for('admin'))
        erreur = 'Code incorrect'
    return render_template('login.html', erreur=erreur)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
def admin():
    if not is_logged():
        return redirect(url_for('login'))
    colis = Colis.query.order_by(db.case((Colis.statut == 'A FAIRE', 0), else_=1), Colis.id.desc()).all()
    return render_template('admin.html', colis=colis)

@app.route('/ecran')
def ecran():
    return render_template('ecran.html')

@app.route('/api/colis')
def api_colis():
    rows = Colis.query.order_by(db.case((Colis.statut == 'A FAIRE', 0), else_=1), Colis.id.desc()).all()
    return jsonify([{
        'id': c.id,
        'client': c.client,
        'adresse': c.adresse,
        'contenu': c.contenu,
        'statut': c.statut,
    } for c in rows])

@app.route('/ajouter', methods=['POST'])
def ajouter():
    if not is_logged():
        return redirect(url_for('login'))
    client = request.form.get('client', '').strip()
    adresse = request.form.get('adresse', '').strip()
    contenu = request.form.get('contenu', '').strip()
    if client and adresse and contenu:
        db.session.add(Colis(client=client, adresse=adresse, contenu=contenu, statut='A FAIRE'))
        db.session.commit()
    return redirect(url_for('admin'))

@app.route('/statut/<int:colis_id>/<statut>', methods=['POST'])
def statut(colis_id, statut):
    if not is_logged():
        return redirect(url_for('login'))
    statut = statut.upper().replace('_', ' ')
    if statut in ['A FAIRE', 'FAIT']:
        c = Colis.query.get_or_404(colis_id)
        c.statut = statut
        c.updated_at = datetime.utcnow()
        db.session.commit()
    return redirect(url_for('admin'))

@app.route('/supprimer/<int:colis_id>', methods=['POST'])
def supprimer(colis_id):
    if not is_logged():
        return redirect(url_for('login'))
    c = Colis.query.get_or_404(colis_id)
    db.session.delete(c)
    db.session.commit()
    return redirect(url_for('admin'))

@app.route('/health')
def health():
    return 'ok'

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
