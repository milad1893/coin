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

def greedy_algorithm(requests, target_amount, tolerance):
    """
    A greedy algorithm to match requests by sequentially picking the closest requests to the target amount.
    
    Args:
        requests (list): List of requests to check.
        target_amount (float): The target amount to match.
        tolerance (float): The allowed tolerance for matching amounts.
    
    Returns:
        List of matched requests or None if no combination found.
    """
    # Sort the requests by the absolute difference to the target amount
    requests_sorted = sorted(requests, key=lambda req: abs(req[5]))
    total_amount = 0
    selected_requests = []

    # Greedily add requests to the selection until target is matched
    for request in requests_sorted:
        selected_requests.append(request)
        total_amount += request[5]

        if abs(total_amount + target_amount) <= tolerance:
            return selected_requests

    return None  # Return None if greedy approach can't find a match


def find_combinations(requests, target_amount, id, max_comb_length=4, tolerance=100):
    """
    Finds combinations of requests that sum up to the target amount within a tolerance.
    Falls back to a greedy algorithm if the number of combinations is too large or the process takes too long.
    
    Args:
        requests (list): List of requests to check.
        target_amount (float): The target amount to match.
        id (int): The ID of the current request (for logging/debugging).
        max_comb_length (int): Maximum number of requests to consider in a combination.
        tolerance (float): The allowed tolerance for matching amounts.
    
    Returns:
        List of matched requests or None if no combination found.
    """
    start_time = time.time()  # Track the start time
    iteration_limit = 2000000000000000000000000000000  # Set a limit for iterations
    iteration_count = 0      # Counter for iterations
    
    for i in range(1, min(len(requests), max_comb_length) + 1):
        for combination in itertools.combinations(requests, i):
            iteration_count += 1

            # Break if too many iterations have occurred
            if iteration_count > iteration_limit:
                print(f"Iteration limit reached for request ID {id}. Switching to greedy algorithm.")
                return greedy_algorithm(requests, target_amount, tolerance)

            # Break if it takes too long (e.g., 2 seconds)
            if time.time() - start_time > 15:
                print(f"Time limit exceeded for request ID {id}. Switching to greedy algorithm.")
                return greedy_algorithm(requests, target_amount, tolerance)

            total_amount = sum(request[5] for request in combination)  # Summing the amounts
            if  (total_amount + target_amount) == 0:
                print(f"Match found for request ID {id}:")
                print(f"Combination: {combination}")
                print(f"Total Amount: {total_amount}, Target Amount: {target_amount}")
                print("*****************************************************************")
                return combination

    # If no valid combination found, fall back to greedy approach
    print(f"No exact match found for request ID {id}. Switching to greedy algorithm.")
    return greedy_algorithm(requests, target_amount, tolerance)


def match_and_record_transactions():
    while True:
        conn, cursor = create_connection()
        cursor.execute("SELECT * FROM Request WHERE status = 'buy' AND aaa='' ORDER BY id")
        buyers = cursor.fetchall()

        cursor.execute("SELECT * FROM Request WHERE status = 'sell' AND aaa='' ORDER BY id")
        sellers = cursor.fetchall()

        if not buyers or not sellers:
            #conn.close()
            break

        matched_buyers = set()
        matched_sellers = set()

        # Process sellers to find combinations of buyers that match their amount
        for seller in sellers:
            seller_id, seller_name, seller_status, seller_currency, seller_amount, seller_base_amount, aaa, seller_date = seller

            matching_buyers = find_combinations(
                [buyer for buyer in buyers if buyer[0] not in matched_buyers],
                seller_base_amount,
                seller_id
            )

            if matching_buyers:
                now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                for buyer in matching_buyers:
                    buyer_id, buyer_name, buyer_status, buyer_currency, buyer_amount, buyer_base_amount, aaa, buyer_date = buyer
                    cursor.execute('''
                        INSERT INTO In_progress (sell_req_id, buy_req_id, seller_name, buyer_name, telephone, create_time, update_time)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (seller_id, buyer_id, seller_name, buyer_name, '############', now, now))

                    matched_buyers.add(buyer_id)
                matched_sellers.add(seller_id)

        # Process buyers to find combinations of sellers that match their amount
        for buyer in buyers:
            buyer_id, buyer_name, buyer_status, buyer_currency, buyer_amount, buyer_base_amount, aaa, buyer_date = buyer

            matching_sellers = find_combinations(
                [seller for seller in sellers if seller[0] not in matched_sellers],
                buyer_base_amount,
                buyer_id
            )

            if matching_sellers:
                now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
                for seller in matching_sellers:
                    seller_id, seller_name, seller_status, seller_currency, seller_amount, seller_base_amount, aaa, seller_date = seller
                    cursor.execute('''
                        INSERT INTO In_progress (sell_req_id, buy_req_id, seller_name, buyer_name, telephone, create_time, update_time)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (seller_id, buyer_id, seller_name, buyer_name, '############', now, now))

                    matched_sellers.add(seller_id)
                matched_buyers.add(buyer_id)

        # Mark matched requests as 'removed'
        for buyer_id in matched_buyers:
            cursor.execute('UPDATE Request SET aaa="removed" WHERE id = ?', (buyer_id,))
        
        for seller_id in matched_sellers:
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
    time.sleep(60)  # Sleep for 5 seconds before processing transactions again
