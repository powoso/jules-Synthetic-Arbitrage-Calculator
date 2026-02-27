import copy

def get_dummy_order_book(contract_name):
    """
    Returns a dummy order book for a given contract.
    The order book contains Bids and Asks for the 'No' side of the contract.
    """
    if contract_name == "Contract_A":
        return {
            "bids": [
                {"price": 0.42, "size": 150},
                {"price": 0.41, "size": 200},
                {"price": 0.40, "size": 300},
            ],
            "asks": [
                {"price": 0.45, "size": 100},
                {"price": 0.46, "size": 50},
                {"price": 0.48, "size": 200},
                {"price": 0.50, "size": 500},
            ]
        }
    elif contract_name == "Contract_B":
        return {
            "bids": [
                {"price": 0.48, "size": 100},
                {"price": 0.47, "size": 150},
                {"price": 0.45, "size": 250},
            ],
            "asks": [
                {"price": 0.50, "size": 80},
                {"price": 0.51, "size": 150},
                {"price": 0.53, "size": 100},
                {"price": 0.55, "size": 400},
            ]
        }
    return {"bids": [], "asks": []}

def build_synthetic_order_book(book_a, book_b, side="asks"):
    """
    Combines two order books to create a 'Synthetic No' order book.
    For asks, we want the cheapest cost, so we walk both ask books from lowest to highest.
    For bids, we want the highest bid, so we walk both bid books from highest to lowest.
    """
    synthetic_book = []

    # Deep copy to avoid mutating original books
    list_a = copy.deepcopy(book_a[side])
    list_b = copy.deepcopy(book_b[side])

    # Sort: asks ascending (cheapest first), bids descending (highest first)
    reverse_sort = (side == "bids")
    list_a.sort(key=lambda x: x["price"], reverse=reverse_sort)
    list_b.sort(key=lambda x: x["price"], reverse=reverse_sort)

    idx_a, idx_b = 0, 0

    while idx_a < len(list_a) and idx_b < len(list_b):
        level_a = list_a[idx_a]
        level_b = list_b[idx_b]

        combined_price = round(level_a["price"] + level_b["price"], 4)
        matched_size = min(level_a["size"], level_b["size"])

        if matched_size > 0:
            synthetic_book.append({"price": combined_price, "size": matched_size})

        # Deduct the matched size
        list_a[idx_a]["size"] -= matched_size
        list_b[idx_b]["size"] -= matched_size

        # Move to next level if size is exhausted
        if list_a[idx_a]["size"] == 0:
            idx_a += 1
        if list_b[idx_b]["size"] == 0:
            idx_b += 1

    # Combine adjacent levels with the same price
    merged_synthetic_book = []
    for level in synthetic_book:
        if merged_synthetic_book and merged_synthetic_book[-1]["price"] == level["price"]:
            merged_synthetic_book[-1]["size"] += level["size"]
        else:
            merged_synthetic_book.append(level)

    return merged_synthetic_book

def calculate_arbitrage(synthetic_asks, target_avg_cost=0.98):
    """
    Calculates the exact position size to lock in an average cost of `target_avg_cost`.
    """
    total_cost = 0.0
    total_size = 0.0

    for level in synthetic_asks:
        p = level["price"]
        s = level["size"]

        if p <= target_avg_cost:
            total_size += s
            total_cost += p * s
        else:
            # The current level is above the target average cost.
            # We can still buy a portion of this level as long as the NEW average cost <= target_avg_cost.
            # Formula: (total_cost + p * x) / (total_size + x) = target_avg_cost
            # x * (p - target_avg_cost) = target_avg_cost * total_size - total_cost
            margin = p - target_avg_cost
            buffer = target_avg_cost * total_size - total_cost

            if buffer > 0 and margin > 0:
                max_x = buffer / margin
                x = min(s, max_x)
                total_size += x
                total_cost += p * x

                if max_x <= s:
                    # We reached exactly the target average cost.
                    break
            else:
                # No buffer left to absorb higher prices
                break

    return total_size, total_cost

def main():
    print("Fetching dummy order books for Contract A and Contract B...")
    book_a = get_dummy_order_book("Contract_A")
    book_b = get_dummy_order_book("Contract_B")

    print("Building Synthetic No order book...")
    synthetic_asks = build_synthetic_order_book(book_a, book_b, side="asks")
    synthetic_bids = build_synthetic_order_book(book_a, book_b, side="bids")

    best_ask = synthetic_asks[0]["price"] if synthetic_asks else 0
    best_bid = synthetic_bids[0]["price"] if synthetic_bids else 0
    spread = best_ask - best_bid

    implied_prob = best_ask # The cost to buy the synthetic No

    target_cost = 0.98
    print(f"Scanning for arbitrage (Average Cost <= ${target_cost:.2f} for $1.00 payout)...")

    position_size, total_cost = calculate_arbitrage(synthetic_asks, target_cost)

    if position_size > 0:
        avg_cost = total_cost / position_size
        profit = position_size * 1.00 - total_cost
        profit_pct = (1.00 - avg_cost) / avg_cost * 100

        print("\nArbitrage Opportunity Found!")
        print("-" * 50)
        print(f"{'Metric':<25} | {'Value'}")
        print("-" * 50)
        print(f"{'Spread':<25} | ${spread:.4f}")
        print(f"{'Implied Probability':<25} | {implied_prob * 100:.2f}%")
        print(f"{'Exact Position Size':<25} | {position_size:.2f} shares")
        print(f"{'Total Cost':<25} | ${total_cost:.2f}")
        print(f"{'Average Cost per Share':<25} | ${avg_cost:.4f}")
        print(f"{'Guaranteed Payout':<25} | ${position_size:.2f}")
        print(f"{'Locked-in Profit':<25} | ${profit:.2f} ({profit_pct:.2f}%)")
        print("-" * 50)
    else:
        print("No arbitrage opportunity found.")

if __name__ == "__main__":
    main()
