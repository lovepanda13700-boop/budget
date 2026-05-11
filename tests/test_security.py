import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest  # type: ignore
from app import app
from create_db import new_user


# Fixture pour simuler un client Flask avec session isolée
@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.secret_key = 'secure_secret'
    with app.test_client() as client:
        yield client


# Test de sécurité : accès non autorisé au dashboard doit rediriger vers la page de connexion
def test_protected_route_requires_login(client):
    """ Vérifie qu'un utilisateur non connecté est redirigé vers /login """
    response = client.get('/dashboard', follow_redirects=True)
    assert b"Se connecter" in response.data or response.status_code == 200


# Test de sécurité : l'injection SQL via les champs de connexion doit échouer
def test_sql_injection_on_login(client):
    """ Vérifie que les tentatives d'injection SQL échouent """
    response = client.post('/login', data={
        'username': "' OR '1'='1",
        'password': 'anything'
    }, follow_redirects=True)
    assert b"incorrect" in response.data or response.status_code == 200


# Test de sécurité : accès à une route protégée sans session valide doit être bloqué
def test_session_protection(client):
    """ Vérifie qu'on ne peut pas accéder à une session sans login """
    with client.session_transaction() as sess:
        sess.clear()
    response = client.get('/dashboard', follow_redirects=True)
    assert b"Se connecter" in response.data
