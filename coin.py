import sqlite3
from datetime import datetime
import time

# Create or connect to a SQLite database
conn = sqlite3.connect('transactions.db')
cursor = conn.cursor()

# Create tables if they don't already exist
cursor.execute('''
CREATE TABLE IF NOT EXISTS Request (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_name TEXT NOT NULL,
    status TEXT NOT NULL,
    amount INTEGER NOT NULL,
    date TEXT NOT NULL
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS Request_copy (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_name TEXT NOT NULL,
    status TEXT NOT NULL,
    amount INTEGER NOT NULL,
    date TEXT NOT NULL
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS In_progress (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sell_req_id INTEGER NOT NULL,
    buy_req_id INTEGER NOT NULL,
    status TEXT DEFAULT 'hold',
    create_time TEXT NOT NULL,
    update_time TEXT NOT NULL,
    FOREIGN KEY (sell_req_id) REFERENCES Request(id),
    FOREIGN KEY (buy_req_id) REFERENCES Request(id)
)
''')

conn.commit()

def insert_request(user_name, status, amount):
    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    cursor.execute('INSERT INTO Request (user_name, status, amount, date) VALUES (?, ?, ?, ?)', 
                   (user_name, status, amount, now))
    cursor.execute('INSERT INTO Request_copy (user_name, status, amount, date) VALUES (?, ?, ?, ?)', 
                   (user_name, status, amount, now))
    conn.commit()

def match_and_record_transactions():
    while True:
        # Fetch all buyers and sellers from the Request table
        cursor.execute("SELECT * FROM Request WHERE status = 'buy' ORDER BY id")
        buyers = cursor.fetchall()

        cursor.execute("SELECT * FROM Request WHERE status = 'sell' ORDER BY id")
        sellers = cursor.fetchall()

        if not buyers or not sellers:
            break

        # Track matched requests to prevent re-matching
        matched_buyers = set()
        matched_sellers = set()

        # Process each buyer
        for buyer in buyers:
            buyer_id, buyer_name, buyer_status, buyer_amount, buyer_date = buyer

            if buyer_id in matched_buyers:
                continue

            current_combination = []
            total_sell_amount = 0

            # Try to find sellers that together match the buyer's request
            for seller in sellers:
                seller_id, seller_name, seller_status, seller_amount, seller_date = seller

                if seller_id in matched_sellers or total_sell_amount >= buyer_amount:
                    continue

                total_sell_amount += seller_amount
                current_combination.append(seller_id)

                if total_sell_amount == buyer_amount:
                    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                    for sid in current_combination:
                        cursor.execute('''
                            INSERT INTO In_progress (sell_req_id, buy_req_id, create_time, update_time)
                            VALUES (?, ?, ?, ?)
                        ''', (sid, buyer_id, now, now))

                    matched_buyers.add(buyer_id)
                    matched_sellers.update(current_combination)
                    break

        # Process each seller
        for seller in sellers:
            seller_id, seller_name, seller_status, seller_amount, seller_date = seller

            if seller_id in matched_sellers:
                continue

            current_combination = []
            total_buy_amount = 0

            # Try to find buyers that together match the seller's request
            for buyer in buyers:
                buyer_id, buyer_name, buyer_status, buyer_amount, buyer_date = buyer

                if buyer_id in matched_buyers or total_buy_amount >= seller_amount:
                    continue

                total_buy_amount += buyer_amount
                current_combination.append(buyer_id)

                if total_buy_amount == seller_amount:
                    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                    for bid in current_combination:
                        cursor.execute('''
                            INSERT INTO In_progress (sell_req_id, buy_req_id, create_time, update_time)
                            VALUES (?, ?, ?, ?)
                        ''', (seller_id, bid, now, now))

                    matched_sellers.add(seller_id)
                    matched_buyers.update(current_combination)
                    break

        # Remove matched requests from Request table
        for buyer_id in matched_buyers:
            cursor.execute('DELETE FROM Request WHERE id = ?', (buyer_id,))
        for seller_id in matched_sellers:
            cursor.execute('DELETE FROM Request WHERE id = ?', (seller_id,))

        conn.commit()

        if not matched_buyers and not matched_sellers:
            break  # Stop if no matches are made

# Main loop to input new buyers or sellers every 20 seconds
try:
    while True:
        user_name = input("Enter user name: ")
        status = input("Enter status (buy/sell): ").lower()

        # Check if the status is valid
        if status not in ["buy", "sell"]:
            print("Invalid status. The program will now stop.")
            break

        amount = int(input("Enter amount: "))
        
        insert_request(user_name, status, amount)
        
        match_and_record_transactions()

        print("\nCurrent Requests:")
        cursor.execute('SELECT * FROM Request')
        requests_remaining = cursor.fetchall()
        for request in requests_remaining:
            print(request)

        print("\nIn Progress Transactions:")
        cursor.execute('SELECT * FROM In_progress')
        transactions_in_progress = cursor.fetchall()
        for transaction in transactions_in_progress:
            print(transaction)

        time.sleep(2)

except KeyboardInterrupt:
    print("\nExiting...")
finally:
    conn.close()
