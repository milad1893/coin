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
        reminder REAL NOT NULL DEFAULT 0,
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
        volume Text,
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
    # cursor.execute('INSERT OR IGNORE INTO Currencies (currency, buy_price, sell_price) VALUES ("Euro", 64500, 68000)')
    # cursor.execute('INSERT OR IGNORE INTO Currencies (currency, buy_price, sell_price) VALUES ("Pounds", 73500, 77000)')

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
    # currencies = ["Dollar", "Euro", "Pounds"]  # List of possible currencies
    currencies = ["Dollar"]  # List of possible currencies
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





def find_combinations(requests, target_amount, request_id, max_comb_length=4, tolerance=600000, iteration_limit=10000, time_limit=2):
    """
    Finds combinations of requests whose amounts sum up to the target amount within a specified tolerance.
    
    Parameters:
        requests (list): List of request tuples where the amount is at index 5.
        target_amount (float): The target sum we are trying to match.
        request_id (int): Identifier for the current request.
        max_comb_length (int): Maximum length of combinations to consider.
        tolerance (float): Acceptable range within which the sum is considered a match.
        iteration_limit (int): Maximum number of combinations to check.
        time_limit (float): Maximum allowed time (in seconds) for the function to run.
        
    Returns:
        tuple: (matching_combination, remainder) if a match is found, otherwise (None, None).
    """
    start_time = time.time()  
    iteration_count = 0
    
    def log_status(message):
        """Logs the status with the request ID."""
        print(f"Request ID {request_id}: {message}")
    
    for comb_length in range(1, min(len(requests), max_comb_length) + 1):
        for combination in itertools.combinations(requests, comb_length):
            iteration_count += 1
            
            # Check if iteration or time limit is reached
            if iteration_count > iteration_limit:
                log_status("Iteration limit reached. No match found.")
                return None, None
            
            if time.time() - start_time > time_limit:
                log_status("Time limit exceeded. No match found.")
                return None, None

            total_amount = sum(request[6] if request[6] != 0 else request[5] for request in combination)
            if abs(target_amount) >= abs(total_amount):
                remainder = (total_amount + target_amount)
            else:
                return None, None
            
            if abs(remainder) <= tolerance:
                log_status("Match found.")
                log_status(f"Combination: {combination}, \nTotal Amount: {total_amount},  target Amount: {target_amount}, Remainder: {remainder}")
                return combination, remainder

    log_status("No match found.")
    return None, None

def get_user_amount(request_id):
    conn, cursor = create_connection()
    cursor.execute(f"Select * from Request where id = {request_id}")
    rows = cursor.fetchall()
    return rows[0][5],rows[0][6]

def create_connection():
    """Creates a connection to the database."""
    conn = sqlite3.connect('database.db')
    return conn, conn.cursor()

def get_unmatched_requests(cursor, status):
    """Fetches all unmatched requests with a given status (buy/sell)."""
    cursor.execute(f"SELECT * FROM Request WHERE status = ? AND aaa='' ORDER BY id", (status,))
    return cursor.fetchall()

def record_transaction(cursor, seller_id, buyer_id, seller_name, buyer_name):
    """Inserts a matched transaction into the In_progress table."""
    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    temp = []
    seller_base,seller_reminder = get_user_amount(seller_id)
    buyer_base,buyer_reminder = get_user_amount(buyer_id)
    if seller_reminder != 0:
        temp.append(abs(seller_reminder))
    if buyer_reminder != 0:
        temp.append(buyer_reminder)
    temp.append(abs(seller_base))
    temp.append(buyer_base)
    total_price = min(temp)

    cursor.execute('''
        INSERT INTO In_progress (sell_req_id, buy_req_id, seller_name, buyer_name,volume, telephone, create_time, update_time)
        VALUES (?, ?, ?, ?, ?, ?, ?,?)
    ''', (seller_id, buyer_id, seller_name, buyer_name,total_price, '############', now, now))

def update_reminder(cursor, request_id, remainder):
    """Updates the reminder of a request in the database."""
    cursor.execute('UPDATE Request SET reminder = ? WHERE id = ?', (remainder, request_id))

def mark_as_removed(cursor, request_id):
    """Marks a request as 'removed' if the remainder is zero."""
    cursor.execute('SELECT reminder FROM Request WHERE id = ?', (request_id,))
    
    reminder = cursor.fetchone()[0]
    # if reminder == 0:
    #     cursor.execute('UPDATE Request SET aaa="removed" WHERE id = ?', (request_id,))
    cursor.execute('UPDATE Request SET aaa="removed" WHERE id = ?', (request_id,))
    cursor.execute('UPDATE Request SET reminder=0 WHERE id = ?', (request_id,))
    print(f"id: {request_id} is removed")
    
def match_requests(buyers, sellers, cursor):
    """Processes the matching logic for buyers and sellers."""
    matched_buyers = set()
    matched_sellers = set()

    # Match sellers with combinations of buyers
    for seller in sellers:
        seller_id, seller_name, _, _, _, seller_base_amount, seller_reminder, _, _ = seller
        target_amount = seller_reminder if seller_reminder != 0 else seller_base_amount

        while target_amount < 0:
            matching_buyers, remainder = find_combinations(
                [buyer for buyer in buyers if buyer[0] not in matched_buyers],
                target_amount,
                seller_id
            )
            print(f"matching_buyers:{matching_buyers}")
            
            if matching_buyers:
                for buyer in matching_buyers:
                    buyer_id, buyer_name, _, _, _, buyer_base_amount, buyer_reminder, _, _ = buyer
                    total_amount = buyer_reminder if buyer_reminder != -1 else buyer_base_amount
                    record_transaction(cursor, seller_id, buyer_id, seller_name, buyer_name)                   
                    matched_buyers.add(buyer_id)   
                                     
                if remainder is not None and remainder < 0:
                    update_reminder(cursor, seller_id, remainder)
                    target_amount = remainder
                else:
                    matched_sellers.add(seller_id)
                    break
            else:
                break

    # Match buyers with combinations of sellers
    for buyer in buyers:
        buyer_id, buyer_name, _, _, _, buyer_base_amount, buyer_reminder, _, _ = buyer
        target_amount = buyer_reminder if buyer_reminder != 0 else buyer_base_amount

        while target_amount > 0:
            matching_sellers, remainder = find_combinations(
                [seller for seller in sellers if seller[0] not in matched_sellers],
                target_amount,
                buyer_id
            )
            print(f"matching_sellers:{matching_sellers}")
            if matching_sellers:
                for seller in matching_sellers:
                    seller_id, seller_name, _, _, _, seller_base_amount, seller_reminder, _, _ = seller
                    target_seller_amount = seller_reminder if seller_reminder != 0 else seller_base_amount
                    record_transaction(cursor, seller_id, buyer_id, seller_name, buyer_name)
                    print(seller_id)                  
                    matched_sellers.add(seller_id)

                if remainder is not None and remainder > 0:
                    update_reminder(cursor, buyer_id, remainder)
                    target_amount = remainder
                else:
                    matched_buyers.add(buyer_id)
                    break
            else:
                break

    # Mark matched requests as 'removed' if remainder is zero
    for buyer_id in matched_buyers:
        mark_as_removed(cursor, buyer_id)
    for seller_id in matched_sellers:
        mark_as_removed(cursor, seller_id)

    return matched_buyers, matched_sellers

def match_and_record_transactions():
    """Main function to match and record transactions between buyers and sellers."""
    while True:
        conn, cursor = create_connection()

        buyers = get_unmatched_requests(cursor, 'buy')
        sellers = get_unmatched_requests(cursor, 'sell')

        if not buyers or not sellers:
            break  # No buyers or sellers to match

        matched_buyers, matched_sellers = match_requests(buyers, sellers, cursor)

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
