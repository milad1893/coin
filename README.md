# Currency Exchange Matching System

A Python-based currency exchange system designed to collect exchange rates, identify trading opportunities, and match buy and sell requests using automated matching techniques.

## Features

- Collecting exchange rates from multiple platforms.
- Identifying potential trading opportunities.
- Automated buyer-seller request matching.
- Greedy and combinatorial search techniques.
- Matching multiple requests based on transaction amounts.
- Tolerance-based matching and partial balance management.
- SQL database integration for request and transaction management.
- Admin notification system for transaction approval and completion.

## Algorithms and Techniques

- **Greedy Algorithm:** Selects requests incrementally based on their proximity to a target amount.
- **Combinatorial Search:** Evaluates combinations of buy and sell requests to find suitable matches.
- **Amount-Based Matching:** Matches requests based on transaction values and acceptable tolerances.

## Technologies Used

- Python
- SQLite
- SQL
- itertools

## How It Works

1. Exchange rates are collected from multiple platforms.
2. Buy and sell requests are registered in the system.
3. The matching algorithm searches for suitable buyer-seller combinations.
4. Matched transactions are stored in the database.
5. Remaining amounts are managed for subsequent matching operations.
6. Administrators are notified to review and approve transactions.

## Main File

The main implementation is available in `main.py`.
