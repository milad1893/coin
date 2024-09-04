import sqlite3
from datetime import datetime
import time
import itertools
import random

def create_connection():
    """Create a new SQLite connection."""
    conn = sqlite3.connect('transactions.db')
    return conn, conn.cursor()

def setup_database():
    """Create tables if they do not exist and modify the In_progress table."""
    conn, cursor = create_connection()

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Request (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT NOT NULL,
        status TEXT NOT NULL,
        amount INTEGER NOT NULL,
        aaa TEXT NOT NULL,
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
        seller_name TEXT NOT NULL,
        buyer_name TEXT NOT NULL,
        sell_req_id INTEGER NOT NULL,
        buy_req_id INTEGER NOT NULL,
        telephone TEXT NOT NULL DEFAULT '############',
        status TEXT DEFAULT 'hold',
        create_time TEXT NOT NULL,
        update_time TEXT NOT NULL,
        FOREIGN KEY (sell_req_id) REFERENCES Request(id),
        FOREIGN KEY (buy_req_id) REFERENCES Request(id)
    )
    ''')

    conn.commit()
    conn.close()

def create_user_requests(user_names, num_requests_per_user=3):
    """Creates requests for each user in user_names list."""
    conn, cursor = create_connection()
    for user_name in user_names:
        for _ in range(num_requests_per_user):
            status = random.choice(["buy", "sell"])
            amount = random.randint(1, 20) * 5  # Amount between 500,000 and 10,000,000
            if status == "sell":
                amount = -1 * amount
            date = datetime.now()

            cursor.execute('''
                INSERT INTO Request (user_name, status, amount,aaa, date)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_name, status, amount,"", date))

            # Also insert into Request_copy
            cursor.execute('''
                INSERT INTO Request_copy (user_name, status, amount, date)
                VALUES (?, ?, ?, ?)
            ''', (user_name, status, amount, date))

    conn.commit()
    conn.close()
    print(f"Requests created for users: {', '.join(user_names)}.\n")

def insert_request(conn, cursor, user_name, status, amount):
    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    cursor.execute('INSERT INTO Request (user_name, status, amount, date) VALUES (?, ?, ?, ?)', 
                   (user_name, status, amount, now))
    cursor.execute('INSERT INTO Request_copy (user_name, status, amount, date) VALUES (?, ?, ?, ?)', 
                   (user_name, status, amount, now))
    conn.commit()

def find_combinations(requests, target_amount, id):
    # print(id)
    # print(requests)
    """Finds all combinations of requests that sum up to the target amount."""
    for i in range(1, len(requests) + 1):
        for combination in itertools.combinations(requests, i):
            total_amount = sum(request[3] for request in combination)  # Summing the amounts
            if (total_amount + target_amount) == 0:
                print(id)
                print(combination)
                print(f"total_amount:{total_amount} and target_amount:{target_amount}")
                print("*****************************************************************")
                return combination           
    return None

def match_and_record_transactions():
    while True:
        conn, cursor = create_connection()
        cursor.execute("SELECT * FROM Request WHERE status = 'buy' AND aaa='' ORDER BY id")
        buyers = cursor.fetchall()
        
        # print("****buyer*****")
        # print(buyers);

        cursor.execute("SELECT * FROM Request WHERE status = 'sell' AND aaa='' ORDER BY id")
        sellers = cursor.fetchall()
        # print("****seller*****")
        # print(sellers);

        if not buyers or not sellers:
            conn.close()
            break

        # Track matched requests
        matched_buyers = set()
        matched_sellers = set()

        # Process sellers to find combinations of buyers that match their amount
        for seller in sellers:
            seller_id, seller_name, seller_status, seller_amount,aaa, seller_date = seller

            matching_buyers = False

            if seller_id in matched_sellers:
                continue

            matching_buyers = find_combinations(
                [buyer for buyer in buyers if buyer[0] not in matched_buyers], 
                seller_amount,
                seller_id
            )

            if matching_buyers:
                now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                for buyer in matching_buyers:
                    buyer_id, buyer_name, buyer_status, buyer_amount, aaa, buyer_date = buyer
                    cursor.execute('''
                        INSERT INTO In_progress (sell_req_id, buy_req_id, seller_name, buyer_name, telephone, create_time, update_time)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (seller_id, buyer_id, seller_name, buyer_name, '############', now, now))

                    matched_buyers.add(buyer_id)
                matched_sellers.add(seller_id)

        # Process buyers to find combinations of sellers that match their amount
        for buyer in buyers:
            buyer_id, buyer_name, buyer_status, buyer_amount, buyer_date = 0,0,0,0,0
            buyer_id, buyer_name, buyer_status, buyer_amount, aaa, buyer_date = buyer

            matching_sellers = False

            if buyer_id in matched_buyers:
                continue

            matching_sellers = find_combinations(
                [seller for seller in sellers if seller[0] not in matched_sellers], 
                buyer_amount,
                buyer_id
            )

            if matching_sellers:
                now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                for seller in matching_sellers:
                    seller_id, seller_name, seller_status, seller_amount,aaa, seller_date = seller
                    cursor.execute('''
                        INSERT INTO In_progress (sell_req_id, buy_req_id, seller_name, buyer_name, telephone, create_time, update_time)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (seller_id, buyer_id, seller_name, buyer_name, '############', now, now))

                    matched_sellers.add(seller_id)
                matched_buyers.add(buyer_id)

        # Remove matched requests from Request table and also record them in Request_copy
        for buyer_id in matched_buyers:
            cursor.execute('SELECT * FROM Request WHERE id = ?', (buyer_id,))
            request = cursor.fetchone()
            if request:
                cursor.execute('INSERT INTO Request_copy (user_name, status, amount, date) VALUES (?, ?, ?, ?)', 
                               (request[1], request[2], request[3], request[5]))
            # cursor.execute('DELETE FROM Request WHERE id = ?', (buyer_id,))
            cursor.execute('UPDATE Request SET aaa="removed" WHERE id = ?', (buyer_id,))
        
        for seller_id in matched_sellers:
            cursor.execute('SELECT * FROM Request WHERE id = ?', (seller_id,))
            request = cursor.fetchone()
            if request:
                cursor.execute('INSERT INTO Request_copy (user_name, status, amount, date) VALUES (?, ?, ?, ?)', 
                               (request[1], request[2], request[3], request[5]))
            cursor.execute('UPDATE Request SET aaa="removed" WHERE id = ?', (seller_id,))

        conn.commit()
        conn.close()

        if not matched_buyers and not matched_sellers:
            break  # Stop if no matches are made

# Set up the database
setup_database()

# Example user names in order
user_names = [f"user_{i}" for i in range(1, 6)]

# Create requests for each user
create_user_requests(user_names)

# Process transactions
while True:
    create_user_requests(user_names)  # Adjust as needed
    match_and_record_transactions()
    time.sleep(5)  # Sleep for 5 seconds before processing transactions again
    