from datetime import datetime
import sqlite3
import os

DB_PATH = "user.sqlite"

#################################################################################################
##################################### Mise en place  ############################################
#################################################################################################


def get_db_connection():
    """Établit une connexion à la base de données SQLite."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Permet d'accéder aux colonnes par nom
    return conn

def init_database():
    """
    Initialise la base de données : supprime l'ancienne version,
    crée les tables et insère les catégories par défaut.
    """
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    
    create_balance_table()
    create_categories_table()
    create_transactions_table()
    reset_balance()
    print("Base de données initialisée avec succès.")


#################################################################################################
############################## Fonctions pour notre balance   ###################################
#################################################################################################

def create_balance_table():
    """Crée la table 'Balance' qui stocke le solde actuel."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE Balance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount DECIMAL(10, 2) NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def reset_balance():
    """Réinitialise le solde à la valeur par défaut de 1400€."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM Balance")
    cur.execute("INSERT INTO Balance (amount) VALUES (?)", (1400.00,))
    conn.commit()
    conn.close()

def update_balance():
    """
    Recalcule le solde en partant de 1400€ et en soustrayant 
    le total des dépenses enregistrées.
    """
    conn = get_db_connection()
    cur = conn.cursor()
    balance_initiale = 1400.00

    cur.execute("SELECT COALESCE(SUM(amount), 0) FROM Transactions WHERE type='expense'")
    total_depenses = cur.fetchone()[0]
    balance_actuelle = balance_initiale - total_depenses

    cur.execute("DELETE FROM Balance")
    cur.execute("INSERT INTO Balance (amount) VALUES (?)", (balance_actuelle,))
    conn.commit()
    conn.close()

def get_balance():
    """Récupère le montant actuel du solde depuis la base de données."""
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT amount FROM Balance LIMIT 1")
    result = cur.fetchone()
    conn.close()
    return result[0] if result else 0.0


#################################################################################################
##################### Fonctions utiles pour notre table Catégories ##############################
#################################################################################################

def create_categories_table():
    """
    Crée la table 'Categories' et y insère les catégories par défaut.
    Cette table définit si un mouvement est un revenu ('income') ou une dépense ('expense').
    """
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()
    
    # Suppression pour repartir sur une base propre si besoin
    cur.execute("DROP TABLE IF EXISTS Categories")
    
    # Création de la structure de la table
    cur.execute("""
        CREATE TABLE Categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name VARCHAR(255) NOT NULL,
            type TEXT CHECK(type IN ('income', 'expense')) NOT NULL
        )
    """)
    
    # Liste des catégories basée sur tes besoins 
    categories = [
        # Catégories de REVENUS (Income)
        ('Salaire', 'income'),          # ID 1
        ('Pension Papa', 'income'),     # ID 2
        ('Pension Maman', 'income'),    # ID 3
        ('CAF', 'income'),              # ID 4
        ('Aides', 'income'),            # ID 5
        
        # Catégories de DÉPENSES (Expense)
        ('A- Courses/ Nécessité', 'expense'), # ID 6
        ('B- Charges', 'expense'),             # ID 7
        ('C- Santé/ Divers', 'expense'),       # ID 8
        ('D- Sorties/ Loisirs', 'expense')     # ID 9
    ]
    
    # Insertion groupée des données
    cur.executemany("INSERT INTO Categories (name, type) VALUES (?, ?)", categories)
    
    conn.commit()
    conn.close()
    print("Table 'Categories' créée et initialisée.")



#################################################################################################
##################### Fonctions utiles pour notre table Transactions ############################
#################################################################################################

def create_transactions_table():
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()
    cur.execute("DROP TABLE IF EXISTS Transactions")
    cur.execute("""
        CREATE TABLE Transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount DECIMAL(10, 2) NOT NULL,
            description VARCHAR(255) NOT NULL,
            date DATETIME DEFAULT CURRENT_TIMESTAMP,
            type TEXT CHECK(type IN ('income', 'expense')) NOT NULL,
            category_id INTEGER
        )
    """)
    conn.commit()
    conn.close()

create_transactions_table()


def add_transaction_by_id(amount, description, type_, category_id=None, date_str=None):
    """
    Ajoute une transaction avec une date spécifique.
    Si date_str est None, utilise la date et l'heure actuelles.
    """
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()
    
    # Si l'utilisateur ne choisit pas de date, on prend l'instant présent
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    try:
        cur.execute("""
            INSERT INTO Transactions (amount, description, type, category_id, date)
            VALUES (?, ?, ?, ?, ?)
        """, (amount, description, type_, category_id, date_str))
        conn.commit()
        update_balance() # Met à jour le solde automatiquement
    except sqlite3.Error as e:
        print(f"Erreur lors de l'ajout : {e}")
    finally:
        conn.close()


    ## Income
# 1 salaire
# 2 pension papa
# 3 pension maman
# 4 caf
# 5 aides
    ## Expense
# 6 courses / nécessité
# 7 charges
# 8 santé/ divers
# 9 sorties / loisirs

add_transaction_by_id(550, "Pension", "income", 2, "2026-05-01")
add_transaction_by_id(199, "CAF", "income", 4, "2026-05-01")
add_transaction_by_id(462.43, "Paye Leclerc", "income", 1, "2026-05-01")
add_transaction_by_id(200, "Argent de poche maman", "income", 3, "2026-05-01")


add_transaction_by_id(7.99, "forfait tel", "expense", 7, "2026-03-05")
add_transaction_by_id(138.36, "assurance voiture", "expense", 7, "2026-03-10")
add_transaction_by_id(425, "loyer", "expense", 7, "2026-03-03")
add_transaction_by_id(12.61, "maif", "expense", 7, "2026-03-09")
# add_transaction_by_id(24.99, "basic fit", "expense", 7, "2026-05-01")
# add_transaction_by_id(36.27, "EDF", "expense", 7)

add_transaction_by_id(3.60, "boulangerie", "expense", 9, "2026-05-01")
add_transaction_by_id(44.50, "cadeau anasta", "expense", 8, "2026-05-02")
add_transaction_by_id(0.4, "café", "expense", 6, "2026-05-04")
# add_transaction_by_id(29.40, "cultura", "expense", 6, "2026-05-08")
# add_transaction_by_id(15.40, "quick", "expense", 9, "2026-05-06")

#   --> 05/05/2026 
# total restant à dépenser = 385.55
# total sur le compte 527.31 (pension maman en attente) = 727.31
# 727.31 - 385.55 = 341.76
# ikea = 79.98 
#
#
#
#



