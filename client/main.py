import os
import shutil
import requests

API_URL = os.getenv("GROCERY_API_URL", "http://127.0.0.1:8000").rstrip("/")
TOKEN = None

# ANSI colors work in modern Windows Terminal and VS Code terminals.
RESET = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
PURPLE = "\033[95m"
DIM = "\033[2m"


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def line(char="=", width=58):
    print(char * width)


def title():
    clear_screen()
    print(CYAN + BOLD)
    line("=", 58)
    print("              AYAAN GROCERY SIMULATOR")
    print("                     ONLINE EDITION")
    line("=", 58)
    print(RESET + DIM + f" API: {API_URL}" + RESET)


def panel_heading(text):
    print()
    print(PURPLE + BOLD + f"  {text}" + RESET)
    line("-", 58)


def pause():
    input(DIM + "\nPress Enter to continue..." + RESET)


def api(method, path, **kwargs):
    headers = kwargs.pop("headers", {})
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    try:
        response = requests.request(
            method, API_URL + path, headers=headers, timeout=15, **kwargs
        )
        data = response.json()
    except requests.RequestException:
        print(RED + "\n[CONNECTION ERROR] Could not connect to the game server." + RESET)
        print("Make sure the server is running in the first terminal.")
        return None
    except ValueError:
        print(RED + "The server returned an unreadable response." + RESET)
        return None
    if not response.ok:
        detail = data.get("detail", "Request failed.") if isinstance(data, dict) else "Request failed."
        print(RED + "[ERROR] " + str(detail) + RESET)
        return None
    return data


def show_player():
    data = api("GET", "/me")
    if not data:
        pause()
        return
    panel_heading("MY GROCERY SHOP")
    print(f"  Owner       : {BOLD}{data['username']}{RESET}")
    print(f"  Player ID   : {CYAN}{data['player_id']}{RESET}")
    print(f"  Cash        : {GREEN}Tk {data['money']}{RESET}")
    print(f"  Total profit: {GREEN}Tk {data['total_profit']}{RESET}")
    print(f"  Items sold  : {data['items_sold']}")
    print()
    print(BOLD + "  INVENTORY" + RESET)
    line("-", 34)
    for name, quantity in data["inventory"].items():
        print(f"  {name.title():14} {quantity:>6} pcs")
    pause()


def show_shop():
    data = api("GET", "/shop")
    if data:
        panel_heading("MARKET PRICE LIST")
        print(f"  {'PRODUCT':<16}{'BUY PRICE':>14}{'SELL PRICE':>14}")
        line("-", 48)
        for name, price in data["items"].items():
            print(f"  {name.title():<16}{'Tk ' + str(price['buy']):>14}{'Tk ' + str(price['sell']):>14}")
    pause()


def trade(endpoint):
    action = "BUY STOCK" if endpoint == "buy" else "SELL ITEMS"
    panel_heading(action)
    item = input("  Product name: ").strip().lower()
    try:
        quantity = int(input("  Quantity: "))
        if quantity <= 0:
            raise ValueError
    except ValueError:
        print(RED + "  Enter a positive whole number." + RESET)
        pause()
        return
    result = api("POST", f"/{endpoint}", json={"item": item, "quantity": quantity})
    if result:
        print(GREEN + "\n  " + result["message"] + RESET)
        if "profit" in result:
            print(f"  Profit: {GREEN}Tk {result['profit']}{RESET}")
    pause()


def show_leaderboard():
    data = api("GET", "/leaderboard")
    if data:
        panel_heading("GLOBAL LEADERBOARD")
        print(f"  {'RANK':<7}{'PLAYER':<20}{'PROFIT':>14}{'SOLD':>9}")
        line("-", 52)
        for row in data["leaderboard"]:
            print(
                f"  #{row['rank']:<6}{row['username']:<20}"
                f"{'Tk ' + str(row['total_profit']):>14}{row['items_sold']:>9}"
            )
        if not data["leaderboard"]:
            print("  No players yet. Be the first!")
    pause()


def customer_rush():
    panel_heading("CUSTOMER RUSH - V5")
    print("  Five customers are visiting your shop...")
    result = api("POST", "/v5/customers/visit-many?count=5")
    if result:
        for index, event in enumerate(result["events"], start=1):
            if event["event"] == "sale":
                print(
                    GREEN + f"  Customer {index}: Bought {event['quantity']} "
                    f"{event['item']} | Profit Tk {event['profit']}" + RESET
                )
            else:
                print(YELLOW + f"  Customer {index}: {event['message']}" + RESET)
        print()
        print(f"  Cash: {GREEN}Tk {result['player_money']}{RESET}")
        print(f"  Total profit: {GREEN}Tk {result['total_profit']}{RESET}")
    pause()


def game_loop():
    while True:
        clear_screen()
        print(CYAN + BOLD)
        line("=", 58)
        print("                  YOUR GROCERY SHOP")
        line("=", 58)
        print(RESET)
        print("  [1] My shop & inventory")
        print("  [2] Market price list")
        print("  [3] Buy stock")
        print("  [4] Sell items manually")
        print("  [5] Global leaderboard")
        print("  [6] Customer rush (V5)")
        print("  [7] Logout and exit")
        line("-", 58)
        choice = input(YELLOW + "  Select an option > " + RESET).strip()

        if choice == "1":
            show_player()
        elif choice == "2":
            show_shop()
        elif choice == "3":
            trade("buy")
        elif choice == "4":
            trade("sell")
        elif choice == "5":
            show_leaderboard()
        elif choice == "6":
            customer_rush()
        elif choice == "7":
            api("POST", "/logout")
            print(GREEN + "\n  Logged out. Thanks for playing!" + RESET)
            break
        else:
            print(RED + "  Invalid option. Choose 1 to 7." + RESET)
            pause()


def main():
    global TOKEN
    title()
    print()
    print("  Welcome! Manage your shop, serve customers and grow")
    print("  your business. Your progress is saved by the server.")
    while True:
        panel_heading("ACCOUNT MENU")
        print("  [1] Create a new account")
        print("  [2] Login")
        print("  [3] Exit")
        choice = input(YELLOW + "\n  Select an option > " + RESET).strip()

        if choice == "1":
            username = input("  Username (3-24 letters/numbers/_): ").strip()
            password = input("  Password (at least 8 characters): ")
            result = api("POST", "/register", json={"username": username, "password": password})
        elif choice == "2":
            username = input("  Username: ").strip()
            password = input("  Password: ")
            result = api("POST", "/login", json={"username": username, "password": password})
        elif choice == "3":
            print(GREEN + "\n  Goodbye!" + RESET)
            return
        else:
            print(RED + "  Choose 1, 2 or 3." + RESET)
            continue

        if result:
            TOKEN = result["token"]
            print(GREEN + "\n  " + result["message"] + RESET)
            print(f"  Player ID: {CYAN}{result['player']['player_id']}{RESET}")
            print(f"  Starting cash: {GREEN}Tk {result['player']['money']}{RESET}")
            pause()
            game_loop()
            return


if __name__ == "__main__":
    main()
