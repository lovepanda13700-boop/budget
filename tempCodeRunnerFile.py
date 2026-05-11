def valider_emprunt(user_id, montant, description="Emprunt", type_="expense", category_id=16):
    from datetime import datetime
    conn = sqlite3.connect("user.sqlite")
    cur = conn.cursor()

    date_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cur.execute("""
        INSERT INTO Transactions (user_id, amount, description, type, category_id, date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user_id, montant, description, type_, category_id, date_now))

    conn.commit()
    conn.close()
