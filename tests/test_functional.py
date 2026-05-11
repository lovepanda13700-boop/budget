import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest  # type: ignore
from app import app
from create_db import delete_user, new_user

# Fixture pour configurer le client Flask en mode test
@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


# Test fonctionnel : vérifie qu’un utilisateur peut s’inscrire puis se connecter
def test_user_registration_and_login(client):
    username = "test_fonctionnel"
    password = "password123"

    # ⚠️ Nettoyage avant test : suppression d'un éventuel ancien utilisateur
    delete_user(3)

    response_signup = client.post('/new_user', data={
        'username': username,
        'password': password
    }, follow_redirects=True)

    assert response_signup.status_code == 200
    assert b"Compte cr" in response_signup.data or b"connecter" in response_signup.data

    # Connexion avec l’utilisateur créé
    response_login = client.post('/login', data={
        'username': username,
        'password': password
    }, follow_redirects=True)

    assert response_login.status_code == 200
    assert b"votre solde actuel est de" in response_login.data


# Test fonctionnel : simulation d'une connexion réussie et accès au dashboard
def test_user_can_login_and_see_dashboard(client, monkeypatch):
    new_user("validuser", "validpass")

    def fake_login(name, password):
        return 1
    monkeypatch.setattr("create_db.login", fake_login)

    response = client.post('/login', data={
        'username': 'validuser',
        'password': 'validpass'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"votre solde actuel est de" in response.data


# Test fonctionnel : ajout d'une transaction par un utilisateur connecté
def test_user_adds_transaction(client, monkeypatch):
    user_id = new_user("transaction_user", "pass")

    with client.session_transaction() as sess:
        sess['user_id'] = user_id
        sess['user_name'] = "transaction_user"

    response = client.post('/dashboard', data={
        'amount': '50',
        'description': 'Courses',
        'type': 'expense',
        'category_id': '7'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Courses" in response.data
    assert b"50" in response.data


# Test fonctionnel : ajout d’un objectif financier
def test_user_adds_goal(client):
    user_id = new_user("goal_user2", "securepass")

    with client.session_transaction() as sess:
        sess['user_id'] = user_id

    response = client.post('/add_objectif', data={
        'type_objectif': 'Économiser',
        'amount': '500',
        'name_catégorie': 'Investissement'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b"Objectifs financiers" in response.data
    assert b"Investissement" in response.data


# Test fonctionnel : soumission d'une demande de prêt entre deux utilisateurs
def test_user_submits_loan_request(client):
    borrower_id = new_user("borrower1", "1234")
    lender_id = new_user("lender1", "5678")

    with client.session_transaction() as sess:
        sess['user_id'] = borrower_id

    payload = {
        "borrower_id": borrower_id,
        "lender_id": lender_id,
        "amount": 100,
        "reason": "Achat de livres",
        "loan_end_date": "2025-12-31"
    }

    response = client.post('/submit-loan-request',
                           json=payload,
                           follow_redirects=True)

    assert response.status_code == 200
    assert b"success" in response.data
