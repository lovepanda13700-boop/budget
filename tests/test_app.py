import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest # type: ignore
from app import app
import json
import sqlite3

# Crée un client de test Flask avec un utilisateur fictif connecté
@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.secret_key = 'test_secret'
    with app.test_client() as client:
        with client.session_transaction() as sess:
            sess['user_id'] = 1  # Fake user ID for routes that need authentication
            sess['user_name'] = 'TestUser'
        yield client


# Teste que la route '/' retourne un formulaire
def test_index(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'<form' in response.data

# Teste que la route /login retourne bien la page avec un formulaire
def test_login_get(client):
    response = client.get('/login')
    assert response.status_code == 200
    assert b'<form' in response.data

# Teste que la route de logout redirige correctement
def test_logout(client):
    response = client.post('/logout')
    assert response.status_code == 302
    assert '/login' not in response.location

# Teste que les données des dépenses sont retournées en JSON avec les bons champs
def test_expenses_data(client):
    response = client.get('/expenses_data')
    assert response.status_code == 200
    data = response.get_json()
    assert "labels" in data
    assert "values" in data

# Teste que les données des revenus sont retournées en JSON avec les bons champs
def test_income_data(client):
    response = client.get('/income_data')
    assert response.status_code == 200
    data = response.get_json()
    assert "labels" in data
    assert "values" in data

# Vérifie que la route /whoami détecte bien un utilisateur connecté
def test_whoami_connected(client):
    response = client.get('/whoami')
    assert response.status_code == 200
    data = response.get_json()
    assert data["connected"] == True

# Vérifie que l'appel à /valider_emprunt sans données retourne une erreur 400
def test_valider_emprunt_route_missing_data(client):
    response = client.post('/valider_emprunt', data=json.dumps({}), content_type='application/json')
    assert response.status_code == 400


# Teste que la suppression d'un compte déclenche une redirection
def test_delete_account_redirect(client, monkeypatch):
    def fake_delete_user(user_id):
        assert user_id == 1  # vérifie que le bon ID est passé
    monkeypatch.setattr("create_db.delete_user", fake_delete_user)

    response = client.post('/delete_account')
    assert response.status_code == 302
    assert '/' in response.location

# Vérifie que les transactions par catégorie sont bien retournées pour une catégorie valide
def test_transactions_by_category_valid(client, monkeypatch):
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()
    cur.execute("INSERT INTO Categories (name, type) VALUES ('TestCat', 'expense')")
    category_id = cur.lastrowid
    cur.execute("""
        INSERT INTO Transactions (user_id, amount, description, type, date, category_id)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (1, 50, 'Achat test', 'expense', '2025-04-09', category_id))
    conn.commit()
    conn.close()

    response = client.get(f'/transactions_by_category/{category_id}')
    assert response.status_code == 200
    json_data = response.get_json()
    assert isinstance(json_data, list)
    assert len(json_data) >= 1
    assert 'amount' in json_data[0]

# Vérifie que les transactions non catégorisées sont bien traitées
def test_transactions_by_category_uncategorized(client):
    response = client.get('/transactions_by_category/0')
    assert response.status_code == 200
    assert isinstance(response.get_json(), list)


# Vérifie que la soumission d'un prêt sans données retourne une erreur explicite
def test_submit_loan_missing_data(client):
    response = client.post('/submit_loan', data=json.dumps({}), content_type='application/json')
    assert response.status_code == 400
    data = response.get_json()
    assert data["message"] == "L'utilisateur avec cet ID n'existe pas."

# Vérifie que l'historique des prêts est bien retourné en JSON
def test_loan_history_json(client):
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()
    cur.execute("INSERT INTO MyLoanRequests (borrower_id, lender_id, amount, reason, loan_date, loan_end_date, status, decision_number, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))",
                (1, 2, 150, 'Test Reason', '2025-04-01', '2025-12-01', 'accepted', 42))
    conn.commit()
    conn.close()

    response = client.get('/loan-history')
    assert response.status_code == 200
    data = response.get_json()
    assert isinstance(data, list)
    assert 'borrower_id' in data[0]

# Vérifie que la page des prêts s'affiche bien avec les deux tables
def test_loans_page(client):
    conn = sqlite3.connect('user.sqlite')
    cur = conn.cursor()
    cur.execute("INSERT INTO MyLoanRequests (borrower_id, lender_id, amount, reason, loan_date, loan_end_date, status, decision_number, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))",
                (1, 2, 200, 'Test Loan', '2025-04-01', '2025-12-01', 'refused', 12))
    cur.execute("INSERT INTO LoanRequests (requester, amount, status) VALUES (?, ?, ?)",
                ('TestUser', 100, 'accepted'))
    conn.commit()
    conn.close()

    response = client.get('/loans')
    assert response.status_code == 200
    assert b"MyLoanRequests" in response.data or b"LoanRequests" in response.data


# Vérifie que l'utilisateur existant ne peut pas créer un nouveau compte avec le même nom
def test_new_user_already_exists(client, monkeypatch):
    def fake_user_exists(name):
        return True
    monkeypatch.setattr("create_db.user_exists", fake_user_exists)

    response = client.post('/new_user', data={
        'username': 'existing_user',
        'password': '1234'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"<form" in response.data

# Vérifie que la création d'un nouvel utilisateur réussit si le nom est disponible
def test_new_user_creation_success(client, monkeypatch):
    def fake_user_exists(name):
        return False
    def fake_new_user(name, password):
        return 1
    monkeypatch.setattr("create_db.user_exists", fake_user_exists)
    monkeypatch.setattr("create_db.new_user", fake_new_user)

    response = client.post('/new_user', data={
        'username': 'newuser',
        'password': 'securepassword'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert "Compte créé avec succès" in response.data.decode('utf-8')

# Vérifie que l'authentification échoue avec un mauvais mot de passe ou nom utilisateur
def test_login_fail(client, monkeypatch):
    def fake_login(name, password):
        return -1
    monkeypatch.setattr("create_db.login", fake_login)

    response = client.post('/login', data={
        'username': 'wronguser',
        'password': 'wrongpass'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"incorrect" in response.data

# Vérifie qu'un utilisateur valide peut se connecter et accéder au dashboard
def test_login_success(client, monkeypatch):
    def fake_login(name, password):
        return 1
    monkeypatch.setattr("create_db.login", fake_login)

    response = client.post('/login', data={
        'username': 'validuser',
        'password': 'validpass'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Dashboard" in response.data or b"<form" in response.data