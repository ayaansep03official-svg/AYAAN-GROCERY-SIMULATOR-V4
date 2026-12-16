import os
import requests

API_URL = os.getenv("GROCERY_API_URL", "http://127.0.0.1:8000").rstrip("/")
TOKEN = None

def api(method, path, **kwargs):
    headers = kwargs.pop("headers", {})
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    try:
        response = requests.request(method, API_URL + path, headers=headers, timeout=15, **kwargs)
        data = response.json()
    except requests.RequestException:
        print("\nCould not connect to the game server. Check the API URL and server.\n")
        return None
    except ValueError:
        print("The server returned an unreadable response.")
        return None
    if not response.ok:
        print("Error:", data.get("detail", "Request failed."))
        return None
    return data

def show_player():
    data = api("GET", "/me")
    if not data:
        return
    print("\n--- YOUR SHOP ---")
    print("Username:", data["username"])
    print("Player ID:", data["player_id"])
    print("Money: Tk", data["money"])
    print("Total profit: Tk", data["total_profit"])
    print("Items sold:", data["items_sold"])
    for name, quantity in data["inventory"].items():
        print(f"  {name.title():12} : {quantity}")
    print("----------------\n")

def show_shop():
    data = api("GET", "/shop")
    if data:
        print("\n--- MARKET PRICE LIST ---")
        for name, price in data["items"].items():
            print(f"{name.title():12} Buy Tk {price['buy']:>3} | Sell Tk {price['sell']:>3}")
        print()

def trade(endpoint):
    item = input("Item name: ").strip().lower()
    try:
        quantity = int(input("Quantity: "))
        if quantity <= 0:
            raise ValueError
    except ValueError:
        print("Enter a positive whole number.")
        return
    result = api("POST", f"/{endpoint}", json={"item": item, "quantity": quantity})
    if result:
        print(result["message"])
        if "profit" in result:
            print("Profit: Tk", result["profit"])

def show_leaderboard():
    data = api("GET", "/leaderboard")
    if data:
        print("\n======= GLOBAL LEADERBOARD =======")
        for row in data["leaderboard"]:
            print(f"{row['rank']:>2}. {row['username']:<18} Profit Tk {row['total_profit']:<8} | Sold {row['items_sold']}")
        print("==================================\n")

def game_loop():
    while True:
        print("\n===== GROCERY SHOP SIMULATOR V4 =====")
        print("1. My shop / inventory\n2. Market price list\n3. Buy stock\n4. Sell manually\n5. Global leaderboard\n6. Customer rush (V5)\n7. Logout and exit")
        choice = input("Choose: ").strip()
        if choice == "1": show_player()
        elif choice == "2": show_shop()
        elif choice == "3": trade("buy")
        elif choice == "4": trade("sell")
        elif choice == "5": show_leaderboard()
        elif choice == "6":
            result = api("POST", "/v5/customers/visit-many?count=5")
            if result:
                for event in result["events"]:
                    if event["event"] == "sale":
                        print("Customer bought", event["quantity"], event["item"], "| Profit Tk", event["profit"])
                    else:
                        print(event["message"])
                print("Money: Tk", result["player_money"], "| Total profit: Tk", result["total_profit"])
        elif choice == "7":
            api("POST", "/logout")
            print("Logged out. See you next time!")
            break
        else: print("Choose a number from 1 to 6.")

def main():
    global TOKEN
    print("\n====================================\n     AYAAN GROCERY SIMULATOR V4\n====================================")
    print("API server:", API_URL)
    while True:
        print("\n1. Register new account\n2. Login\n3. Exit")
        choice = input("Choose: ").strip()
        if choice == "1":
            username = input("Create username (3-24 letters/numbers/_): ").strip()
            password = input("Create password (at least 8 characters): ")
            result = api("POST", "/register", json={"username": username, "password": password})
        elif choice == "2":
            username = input("Username: ").strip()
            password = input("Password: ")
            result = api("POST", "/login", json={"username": username, "password": password})
        elif choice == "3":
            print("Goodbye!")
            return
        else:
            print("Choose 1, 2 or 3.")
            continue
        if result:
            TOKEN = result["token"]
            print("\n" + result["message"])
            print("Your Player ID:", result["player"]["player_id"])
            print("Starting money: Tk", result["player"]["money"])
            game_loop()
            return

if __name__ == "__main__":
    main()
