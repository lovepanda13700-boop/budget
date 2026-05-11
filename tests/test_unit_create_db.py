import sys
import os

# Permet d'ajouter le dossier parent au path système pour importer correctement les modules du projet
# Utile car ce fichier est dans un sous-dossier `tests/` donc on doit "remonter" d’un niveau
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import pytest  # type: ignore

# Importation des fonctions à tester depuis le module create_db
from create_db import login, new_user, user_exists, user_exists_by_id, update_balance, delete_user


# Teste que la fonction login retourne bien l'ID d'un utilisateur existant
def test_login_returns_user_id():
    username = "test_user_abc123"
    password = "super_secret"

    user_id = new_user(username, password)
    assert user_id != -1  # Vérifie que la création a réussi

    result = login(username, password)
    assert result == user_id


# Vérifie que la fonction user_exists renvoie True si l'utilisateur a été créé
def test_user_exists_returns_true():
    name = "user_test_exists"
    new_user(name, "pwd")
    assert user_exists(name) is True


# Vérifie que la vérification par ID d'utilisateur fonctionne
def test_user_exists_by_id_returns_true():
    name = "id_test_user"
    user_id = new_user(name, "abc123")
    assert user_exists_by_id(user_id) is True


# Teste la suppression d’un utilisateur et vérifie qu’il est bien retiré de la base
def test_delete_user_removes_account():
    name = "to_be_deleted"
    user_id = new_user(name, "pass")
    delete_user(user_id)
    assert user_exists_by_id(user_id) is False


# Vérifie que le solde de l’utilisateur est mis à jour correctement après des transactions
def test_update_balance_returns_correct_result():
    name = "balancetest"
    user_id = new_user(name, "1234")
    from create_db import add_transaction_by_id

    # Ajoute une transaction de revenu de 1000€ et une dépense de 250€
    add_transaction_by_id(user_id, 1000, "Salaire", "income", 1)
    add_transaction_by_id(user_id, 250, "Achat", "expense", 7)

    # Solde attendu = 1000 - 250 = 750
    balance = update_balance(user_id)
    assert balance == 750
