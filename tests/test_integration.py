import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest  # type: ignore
from create_db import new_user
import json
from app import app

# Fixture client Flask pour les tests avec session de test activée
@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.secret_key = 'test_secret'
    with app.test_client() as client:
        yield client


# Test d'intégration : soumission d'une demande de prêt entre deux utilisateurs
def test_submit_loan_request_integration(client):
    borrower_id = new_user("int_borrower", "pass")
    lender_id = new_user("int_lender", "pass")

    payload = {
        "borrower_id": borrower_id,
        "lender_id": lender_id,
        "amount": 100,
        "reason": "test prêt",
        "loan_end_date": "2025-12-31"
    }

    with client.session_transaction() as sess:
        sess['user_id'] = borrower_id

    response = client.post('/submit-loan-request', json=payload)

    assert response.status_code in [200, 403]  # accepté ou refusé aléatoirement
    assert response.is_json
    data = response.get_json()
    assert 'success' in data


# Test d'intégration : simulation de connexion + accès à la page dashboard
def test_login_and_access_dashboard(client, monkeypatch):
    new_user("int_user", "int_pass")
    
    def fake_login(name, password):
        return 1
    monkeypatch.setattr("create_db.login", fake_login)

    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['user_name'] = "int_user"

    response = client.post('/login', data={
        'username': 'int_user',
        'password': 'int_pass'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'votre solde actuel est de' in response.data


# Test d'intégration : ajout d’un objectif financier dans le tableau de bord
def test_add_objectif_integration(client):
    user_id = new_user("goal_user", "pass")

    with client.session_transaction() as sess:
        sess['user_id'] = user_id

    response = client.post('/add_objectif', data={
        'type_objectif': 'Économiser',
        'amount': '500',
        'name_catégorie': 'Investissement'
    }, follow_redirects=True)

    assert response.status_code == 200
    assert b'Objectifs financiers' in response.data
