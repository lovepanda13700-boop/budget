import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest  # type: ignore
import time
from create_db import new_user
from app import app


# Fixture de test Flask avec client simulé
@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


# Test de performance : vérifie que l'affichage du dashboard est rapide (< 1s)
def test_dashboard_performance(client):
    user_id = new_user("speed_user", "fastpass")

    with client.session_transaction() as sess:
        sess['user_id'] = user_id
        sess['user_name'] = "speed_user"

    start = time.time()
    response = client.get('/dashboard')
    end = time.time()

    duration = end - start
    assert response.status_code == 200
    assert duration < 1.0  # Le temps de réponse doit être inférieur à 1 seconde


# Test de performance : envoie 20 requêtes successives au dashboard pour tester la charge
def test_multiple_dashboard_requests(client):
    user_id = new_user("load_user", "heavyload")

    with client.session_transaction() as sess:
        sess['user_id'] = user_id
        sess['user_name'] = "load_user"

    for _ in range(20):  # 20 requêtes successives
        response = client.get('/dashboard')
        assert response.status_code == 200


# Test de performance : le temps de réponse de la route /expenses_data doit être rapide (< 1s)
def test_expenses_data_performance(client):
    start = time.time()
    response = client.get('/expenses_data')
    end = time.time()

    duration = end - start
    assert response.status_code == 200
    assert duration < 1.0
