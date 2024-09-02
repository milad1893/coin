import sqlite3
from datetime import datetime
import time
import itertools
import random

# Create or connect to a SQLite database
conn = sqlite3.connect('transactions.db')
cursor = conn.cursor()

# Create Request table if it does not exist
cursor.execute('''
CREATE TABLE IF NOT EXISTS Request (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_name TEXT NOT NULL,
    status TEXT NOT NULL,
    amount INTEGER NOT NULL,
    date TEXT NOT NULL
)
''')

# Create Request_copy table if it does not exist
cursor.execute('''
CREATE TABLE IF NOT EXISTS Request_copy (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_name TEXT NOT NULL,
    status TEXT NOT NULL,
    amount INTEGER NOT NULL,
    date TEXT NOT NULL
)
''')

# Create In_progress table if it does not exist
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


def find_combinations(requests, target_amount):
    """Finds all combinations of requests that sum up to the target amount."""
    for i in range(1, len(requests) + 1):
        for combination in itertools.combinations(requests, i):
            total_amount = sum(request[3] for request in combination)  # Summing the amounts
            if total_amount == target_amount:
                return combination
    return None

def match_and_record_transactions():
    while True:
        cursor.execute("SELECT * FROM Request WHERE status = 'buy' ORDER BY id")
        buyers = cursor.fetchall()

        cursor.execute("SELECT * FROM Request WHERE status = 'sell' ORDER BY id")
        sellers = cursor.fetchall()

        if not buyers or not sellers:
            break

        # Track matched requests
        matched_buyers = set()
        matched_sellers = set()

        # Process sellers to find combinations of buyers that match their amount
        for seller in sellers:
            seller_id, seller_name, seller_status, seller_amount, seller_date = seller

            if seller_id in matched_sellers:
                continue

            matching_buyers = find_combinations(buyers, seller_amount)

            if matching_buyers:
                now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                for buyer in matching_buyers:
                    cursor.execute('''
                        INSERT INTO In_progress (sell_req_id, buy_req_id, create_time, update_time)
                        VALUES (?, ?, ?, ?)
                    ''', (seller_id, buyer[0], now, now))

                    matched_buyers.add(buyer[0])
                matched_sellers.add(seller_id)

        # Process buyers to find combinations of sellers that match their amount
        for buyer in buyers:
            buyer_id, buyer_name, buyer_status, buyer_amount, buyer_date = buyer

            if buyer_id in matched_buyers:
                continue

            matching_sellers = find_combinations(sellers, buyer_amount)

            if matching_sellers:
                now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                for seller in matching_sellers:
                    cursor.execute('''
                        INSERT INTO In_progress (sell_req_id, buy_req_id, create_time, update_time)
                        VALUES (?, ?, ?, ?)
                    ''', (seller[0], buyer_id, now, now))

                    matched_sellers.add(seller[0])
                matched_buyers.add(buyer_id)

        # Remove matched requests from Request table
        for buyer_id in matched_buyers:
            cursor.execute('DELETE FROM Request WHERE id = ?', (buyer_id,))
        for seller_id in matched_sellers:
            cursor.execute('DELETE FROM Request WHERE id = ?', (seller_id,))

        conn.commit()

        if not matched_buyers and not matched_sellers:
            break  # Stop if no matches are made

def create_random_requests(num_requests=300):
    """Creates random requests (either buy or sell) with random amounts between 5 and 100."""
    for _ in range(num_requests):
        user_name = f"user_{random.randint(1, 1000)}"
        status = random.choice(["buy", "sell"])
        amount = random.randint(1, 20) * 500000  # Amount between 500,000 and 10,000,000
        date = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

        cursor.execute('''
            INSERT INTO Request (user_name, status, amount, date)
            VALUES (?, ?, ?, ?)
        ''', (user_name, status, amount, date))

    conn.commit()
    print(f"{num_requests} random requests created.\n")


try:
    create_random_requests()  # Create initial random requests before starting the main loop

    while True:
        match_and_record_transactions()
        time.sleep(10)  # Wait for 10 seconds before adding new requests
        create_random_requests(num_requests=10)  # Add 10 new random requests every 10 seconds

except KeyboardInterrupt:
    print("\nExiting...")
finally:
    conn.close()
