from flask import Flask, render_template, url_for, redirect, request, flash, session, jsonify # type: ignore
import os
import sqlite3
import random
from datetime import datetime



from create_db import add_transaction_by_id, update_balance, get_balance #pour pouvoir utiliser nosfonctions de create_db.py


app = Flask(__name__)
app.secret_key = os.urandom(24)

# Montants autorisés par catégorie (id: montant)
AUTORISE_PAR_CATEGORIE = {
    6: 100,  # A- Courses / Nécessité
    7: 725,  # B- Charges : Loyer = 425, basic fit = 24.99, EDF = 36.27, ass.Habi = 11.52, ass.Voit = 138.36, forfait tel = 7.99, essence = 80
    8: 80, # C- Santé / Divers
    9: 100   # D- Sorties / Loisirs 
}
#    --> total dépenses = 1005


def get_dashboard_data():
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()

    # Récupérer les catégories de type expense
    cur.execute("""
        SELECT id, name FROM Categories
        WHERE type = 'expense'
    """)
    categories = cur.fetchall()

    data = []
    total_autorise = 0
    total_depense = 0
    total_restant = 0

    for cat_id, cat_name in categories:
        autorise = AUTORISE_PAR_CATEGORIE.get(cat_id, 0)

        # Total des dépenses pour cette catégorie
        cur.execute("""
            SELECT COALESCE(SUM(amount), 0)
            FROM Transactions
            WHERE type = 'expense' AND category_id = ?
        """, (cat_id,))
        depense = cur.fetchone()[0]
        restant = autorise - depense

        # Ajouter à la liste
        data.append({
            'nom': cat_name,
            'autorise': round(autorise,2),
            'depense': round(depense,2),
            'restant': round(restant,2)
        })

        # Accumuler les totaux
        total_autorise += autorise
        total_depense += depense
        total_restant += restant

    conn.close()

    # Retourne aussi les totaux
    return {
        'categories': data,
        'total': {
            'autorise': total_autorise,
            'depense': total_depense,
            'restant': total_restant
        }
    }



#################################################################################################
################# Nos routes principales pour accéder au rubrique du site #######################
#################################################################################################


@app.get('/expenses')
def expenses():
  return render_template('expenses.html')

@app.get('/income')
def income():
  return render_template('income.html')


@app.route('/')
def dashboard():
    balance = round(get_balance(),2)
    dashboard_data = get_dashboard_data()
    return render_template(
        'dashboard.html',
        balance=balance,
        recap_data=dashboard_data['categories'],
        total_data=dashboard_data['total']
    )




#################################################################################################
######################### Routes pour traiter toute la partie expenses ##########################
#################################################################################################


@app.route('/expenses_data')
def expenses_data():
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()

    # Récupérer les montants totaux par catégorie pour les dépenses uniquement
    cur.execute("""
        SELECT COALESCE(Categories.name, 'Non catégorisé') AS category_name,
               SUM(Transactions.amount) AS total,
               COALESCE(Categories.id, 0) AS category_id  -- 👈 ici on met 0 pour les NULL
        FROM Transactions
        LEFT JOIN Categories ON Transactions.category_id = Categories.id
        WHERE Transactions.type = 'expense'
        GROUP BY category_name
    """)
    rows = cur.fetchall()
    conn.close()

    labels = [row[0] for row in rows]
    values = [row[1] for row in rows]
    category_ids = [row[2] for row in rows]

    # Couleurs par défaut (tu peux en rajouter ou les générer aléatoirement)
    colors = [
        "#FF6384", "#36A2EB", "#FFCE56", "#4BC0C0", "#9966FF",
        "#FF9F40", "#BDB76B", "#8A2BE2", "#00CED1", "#DC143C"
    ]

    return jsonify({
        "labels": labels,
        "values": values,
        "colors": colors[:len(labels)],  # Tronque à la bonne taille
        "category_ids": category_ids
    })


@app.route('/transactions_by_category/<int:category_id>')
def transactions_by_category(category_id):
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()

    if category_id == 0:  # 0 = catégorie "non catégorisée"
        cur.execute("""
            SELECT amount, description, date 
            FROM Transactions
            WHERE category_id IS NULL
        """)
    else:
        cur.execute("""
            SELECT amount, description, date 
            FROM Transactions
            WHERE category_id = ?
        """, (category_id,))
    
    rows = cur.fetchall()
    conn.close()

    transactions = [{'amount': r[0], 'description': r[1], 'date': r[2]} for r in rows]
    return jsonify(transactions)


@app.route('/add_transaction', methods=['POST'])
def add_transaction():
    """
    Route pour enregistrer une transaction depuis un formulaire web.
    """
    # Récupération des données du formulaire
    amount = request.form.get('amount')
    description = request.form.get('description')
    category_id = request.form.get('category_id')
    t_type = request.form.get('type') # 'income' ou 'expense'
    date_val = request.form.get('date') # Format 'YYYY-MM-DD' depuis l'input HTML

    if amount and description and category_id:
        # On appelle notre fonction de create_db
        add_transaction_by_id(
            float(amount), 
            description, 
            t_type, 
            int(category_id), 
            date_val
        )
        return redirect(url_for('dashboard')) # Retour à l'accueil
    
    return "Erreur : Champs manquants", 400


@app.route('/daily_expenses_data')
def daily_expenses_data():
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()
    
    # On récupère les dépenses groupées par jour (format YYYY-MM-DD)
    cur.execute("""
        SELECT strftime('%d', date) as day, SUM(amount) 
        FROM Transactions 
        WHERE type = 'expense'
        GROUP BY day
    """)
    rows = dict(cur.fetchall()) # Convertit en dictionnaire { '02': 827.60, ... }
    conn.close()

    # On prépare les 31 jours du mois
    labels = [f"{i:02d}" for i in range(1, 32)] # ['01', '02', ..., '31']
    values = [rows.get(day, 0) for day in labels] # Récupère le montant ou 0 si pas de dépense

    return jsonify({
        "labels": labels,
        "values": values
    })


@app.route('/transactions_by_date/<date_day>')
def transactions_by_date(date_day):
    # On complète le jour (ex: "02") pour correspondre au mois/année en cours
    # Ici on suppose Janvier 2026 selon vos données
    full_date = f"2026-01-{date_day}" 
    
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()
    cur.execute("""
        SELECT amount, description, date 
        FROM Transactions 
        WHERE type = 'expense' AND DATE(date) = ?
    """, (full_date,))
    
    rows = cur.fetchall()
    conn.close()
    
    return jsonify([{'amount': r[0], 'description': r[1], 'date': r[2]} for r in rows])


#################################################################################################
######################### Routes pour traiter toute la partie incomes ###########################
#################################################################################################


@app.route('/income_data')
def income_data():
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()

    # Récupérer les montants totaux par catégorie pour les revenus uniquement
    cur.execute("""
        SELECT COALESCE(Categories.name, 'Non catégorisé') AS category_name,
               SUM(Transactions.amount) AS total,
               COALESCE(Categories.id, 0) AS category_id
        FROM Transactions
        LEFT JOIN Categories ON Transactions.category_id = Categories.id
        WHERE Transactions.type = 'income'
        GROUP BY category_name
    """)
    rows = cur.fetchall()
    conn.close()

    labels = [row[0] for row in rows]
    values = [row[1] for row in rows]
    category_ids = [row[2] for row in rows]

    
    colors = [
        "#FFB6B9", "#FFE66D", "#A8DADC", "#CDB4DB", "#A8DADC",
        "#FDCB9E"
    ]

    return jsonify({
        "labels": labels,
        "values": values,
        "colors": colors[:len(labels)],
        "category_ids": category_ids
    })

@app.route('/incomes_by_category/<int:category_id>')
def incomes_by_category(category_id):
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()

    cur.execute("""
        SELECT date, description, amount
        FROM Transactions
        WHERE category_id = ?
        AND type = 'income'
        ORDER BY date DESC
    """, (category_id,))
    
    rows = cur.fetchall()
    conn.close()

    result = [
        {
            "date": row[0],
            "description": row[1],
            "amount": row[2]
        }
        for row in rows
    ]

    return jsonify(result)


#################################################################################################
################################## Routes pour notre dasbord ####################################
#################################################################################################

@app.route('/add_new_transaction', methods=['POST'])
def add_new_transaction():
    """Récupère les données du Dashboard et ajoute la transaction."""
    t_type = request.form.get('type') # 'income' ou 'expense'
    category_id = request.form.get('category_id')
    amount = request.form.get('amount')
    date = request.form.get('date')
    description = request.form.get('description')

    if all([t_type, category_id, amount, date, description]):
        from create_db import add_transaction_by_id
        # Appel de ta fonction existante
        add_transaction_by_id(
            amount=float(amount),
            description=description,
            type_=t_type,
            category_id=int(category_id),
            date_str=date
        )
        return redirect(url_for('dashboard'))
    
    return "Erreur : Formulaire incomplet", 400


# Sans ces deux lignes le serveur ne peut être lancé
if __name__ == '__main__': 
    app.run(port=5010,debug=True)