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

    # Create the Request table with currency and base_amount columns
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Request (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT NOT NULL,
        status TEXT NOT NULL,
        currency TEXT NOT NULL,
        amount INTEGER NOT NULL,
        base_amount REAL NOT NULL,
        aaa TEXT NOT NULL,
        date TEXT NOT NULL
    )
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Request_copy (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_name TEXT NOT NULL,
        status TEXT NOT NULL,
        currency TEXT NOT NULL,
        amount INTEGER NOT NULL,
        base_amount REAL NOT NULL,
        date TEXT NOT NULL
    )
    ''')

    # Create a Currencies table to store buy and sell prices for different currencies
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS Currencies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        currency TEXT NOT NULL,
        buy_price REAL NOT NULL,
        sell_price REAL NOT NULL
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
        admin_money REAL DEFAULT 0, -- Add this column to track admin contributions
        FOREIGN KEY (sell_req_id) REFERENCES Request(id),
        FOREIGN KEY (buy_req_id) REFERENCES Request(id)
    )
    ''')

    # Insert initial currency values (you can update these as needed)
    cursor.execute('INSERT OR IGNORE INTO Currencies (currency, buy_price, sell_price) VALUES ("Dollar", 59900, 63000)')
    cursor.execute('INSERT OR IGNORE INTO Currencies (currency, buy_price, sell_price) VALUES ("Euro", 64500, 68000)')
    cursor.execute('INSERT OR IGNORE INTO Currencies (currency, buy_price, sell_price) VALUES ("Pounds", 73500, 77000)')

    conn.commit()
    conn.close()

def get_currency_price(currency, status):
    """Fetch the correct price (buy or sell) from the Currencies table based on status."""
    conn, cursor = create_connection()
    if status == "buy":
        cursor.execute('SELECT buy_price FROM Currencies WHERE currency = ?', (currency,))
    else:
        cursor.execute('SELECT sell_price FROM Currencies WHERE currency = ?', (currency,))
    price = cursor.fetchone()[0]  # Get the first result (price)
    conn.close()
    return price

def create_user_requests(user_names, num_requests_per_user=3):
    """Creates requests for each user in user_names list."""
    currencies = ["Dollar", "Euro", "Pounds"]  # List of possible currencies
    conn, cursor = create_connection()
    for user_name in user_names:
        for _ in range(num_requests_per_user):
            status = random.choice(["buy", "sell"])
            amount = random.randint(1, 20) * 5  # Amount between 5 and 100
            if status == "sell":
                amount = -1 * amount  # Make negative for selling

            currency = random.choice(currencies)  # Randomly choose currency
            price = get_currency_price(currency, status)  # Get the currency price
            base_amount = amount * price  # Calculate base amount

            date = datetime.now()

            cursor.execute('''
                INSERT INTO Request (user_name, status, currency, amount, base_amount, aaa, date)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_name, status, currency, amount, base_amount, "", date))

            # Also insert into Request_copy
            cursor.execute('''
                INSERT INTO Request_copy (user_name, status, currency, amount, base_amount, date)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user_name, status, currency, amount, base_amount, date))

    conn.commit()
    conn.close()
    print(f"Requests created for users: {', '.join(user_names)}.\n")

def greedy_algorithm(requests, target_amount, tolerance, admin_limit):
    """
    A greedy algorithm to match requests by sequentially picking the closest requests to the target amount.
    
    Args:
        requests (list): List of requests to check.
        target_amount (float): The target amount to match.
        tolerance (float): The allowed tolerance for matching amounts.
        admin_limit (float): The maximum amount of admin money available for covering deficits.
    
    Returns:
        Tuple: (List of matched requests, admin money used) or None if no combination found.
    """
    # Sort the requests by absolute difference, currency, and amount
    requests_sorted = sorted(requests, key=lambda req: (abs(req[5]), req[3], req[4]))
    total_amount = 0
    selected_requests = []
    admin_money_used = 0

    # Greedily add requests to the selection until target is matched
    for request in requests_sorted:
        selected_requests.append(request)
        total_amount += request[5]

        # Check if the total amount matches the target within the tolerance
        if abs(total_amount + target_amount) <= tolerance:
            return selected_requests, admin_money_used

        # If the total is less than the target, check if admin money can cover the deficit
        if total_amount < target_amount:
            deficit = target_amount - total_amount
            if deficit <= admin_limit:
                admin_money_used = deficit
                return selected_requests, admin_money_used

    return None, 0  # Return None if greedy approach can't find a match


def find_combinations(requests, target_amount, id, max_comb_length=4, tolerance=100, admin_limit=100000.0):
    start_time = time.time()
    iteration_limit = 1000000000000000000
    iteration_count = 0

    for i in range(1, min(len(requests), max_comb_length) + 1):
        for combination in itertools.combinations(requests, i):
            iteration_count += 1
            if iteration_count > iteration_limit or time.time() - start_time > 5:
                return greedy_algorithm(requests, target_amount, tolerance, admin_limit)

            total_amount = sum(request[5] for request in combination)
            # If the combination is close enough to the target, consider using admin money
            if abs(total_amount + target_amount) <= tolerance:
                return combination, 0  # No admin money needed

            # If the total amount is less than target, check if admin can cover the difference
            if total_amount < target_amount and (target_amount - total_amount) <= admin_limit:
                admin_money_needed = target_amount - total_amount
                return combination, admin_money_needed

    # Fall back to greedy algorithm
    return greedy_algorithm(requests, target_amount, tolerance, admin_limit)


def match_and_record_transactions():
    while True:
        conn, cursor = create_connection()
        
        # Fetch unmatched buyers and sellers
        cursor.execute("SELECT * FROM Request WHERE status = 'buy' AND aaa='' ORDER BY id")
        buyers = cursor.fetchall()

        cursor.execute("SELECT * FROM Request WHERE status = 'sell' AND aaa='' ORDER BY id")
        sellers = cursor.fetchall()

        if not buyers or not sellers:
            break

        matched_buyers = set()
        matched_sellers = set()

        # Process sellers to find combinations of buyers that match their amount
        for seller in sellers:
            seller_id, seller_name, seller_status, seller_currency, seller_amount, seller_base_amount, aaa, seller_date = seller

            matching_buyers, admin_money_needed = find_combinations(
                [buyer for buyer in buyers if buyer[0] not in matched_buyers],
                seller_base_amount,
                seller_id
            )

            if matching_buyers:
                now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                for buyer in matching_buyers:
                    buyer_id, buyer_name, buyer_status, buyer_currency, buyer_amount, buyer_base_amount, aaa, buyer_date = buyer

                    # If admin money is needed, set buyer_id to 0
                    if admin_money_needed > 0:
                        buyer_id = 0  # Admin is the buyer

                    cursor.execute('''
                        INSERT INTO In_progress (sell_req_id, buy_req_id, seller_name, buyer_name, telephone, create_time, update_time, admin_money)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (seller_id, buyer_id, seller_name, buyer_name, '############', now, now, admin_money_needed))

                    matched_buyers.add(buyer_id)

                matched_sellers.add(seller_id)

        # Process buyers to find combinations of sellers that match their amount
        for buyer in buyers:
            buyer_id, buyer_name, buyer_status, buyer_currency, buyer_amount, buyer_base_amount, aaa, buyer_date = buyer

            matching_sellers, admin_money_needed = find_combinations(
                [seller for seller in sellers if seller[0] not in matched_sellers],
                buyer_base_amount,
                buyer_id
            )

            if matching_sellers:
                now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                for seller in matching_sellers:
                    seller_id, seller_name, seller_status, seller_currency, seller_amount, seller_base_amount, aaa, seller_date = seller

                    # If admin money is needed, set seller_id to 0
                    if admin_money_needed > 0:
                        seller_id = 0  # Admin is the seller

                    cursor.execute('''
                        INSERT INTO In_progress (sell_req_id, buy_req_id, seller_name, buyer_name, telephone, create_time, update_time, admin_money)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (seller_id, buyer_id, seller_name, buyer_name, '############', now, now, admin_money_needed))

                    matched_sellers.add(seller_id)

                matched_buyers.add(buyer_id)

        # Mark matched requests as 'removed'
        for buyer_id in matched_buyers:
            if buyer_id != 0:  # Avoid marking admin's entry as removed
                cursor.execute('UPDATE Request SET aaa="removed" WHERE id = ?', (buyer_id,))
        
        for seller_id in matched_sellers:
            if seller_id != 0:  # Avoid marking admin's entry as removed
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
#create_user_requests(user_names)

# Process transactions
while True:
    create_user_requests(user_names)  # Adjust as needed
    match_and_record_transactions()
    time.sleep(30)  # Sleep for 5 seconds before processing transactions again
