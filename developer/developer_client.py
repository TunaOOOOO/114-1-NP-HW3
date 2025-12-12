import socket
import json
import os
import sys
import shutil

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common.protocol import send_json, receive_json

SERVER_IP = '140.113.17.11'
SERVER_PORT = 0
USER_DATA = {'username': None}
CLIENT_SOCKET = None

def connect_server():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((SERVER_IP, SERVER_PORT))
        return s
    except Exception as e:
        print(f"[Error] Connection failed: {e}")
        return None

def auth_flow():
    global CLIENT_SOCKET
    if CLIENT_SOCKET:
        try:
            CLIENT_SOCKET.close()
        except:
            pass
        CLIENT_SOCKET = None
    
    while True:
        print("\n=== Developer Portal ===")
        print("1. Login")
        print("2. Register")
        print("3. Exit")
        choice = input("Select: ")
        
        if choice == '3': 
            sys.exit()
        if choice not in ['1', '2']: 
            print("Invalid input.")
            continue

        user = input("Username: ")
        pwd = input("Password: ")
        
        sock = connect_server()
        if not sock:
            print("[Error] Cannot connect to server.")
            continue

        if choice == '1': # Login
            req = {'command': 'LOGIN', 'role': 'dev', 'username': user, 'password': pwd}
        else: # Register
            req = {'command': 'REGISTER', 'role': 'dev', 'username': user, 'password': pwd}
        
        try:
            send_json(sock, req)
            resp = receive_json(sock)
            if not resp:
                print("Server closed connection.")
                sock.close()
                continue
            if resp['status'] == 'OK':
                if choice == '1': # Login Success
                    USER_DATA['username'] = user
                    print(f"Login Success! Welcome Dev {user}")
                    CLIENT_SOCKET = sock
                    break
                else: # Register Success
                    print(f"{resp['msg']} - Please login now.")
                    sock.close()
            else:
                print(f"[Error] {resp['msg']}")
                sock.close()
        except Exception as e:
            print(f"Error during auth: {e}")
            sock.close()

def validate_game_config(game_path):
    config_path = os.path.join(game_path, 'config.json')
    if not os.path.exists(config_path):
        return None, "config.json not found in game folder."

    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
    except json.JSONDecodeError:
        return None, "config.json is not a valid JSON file."

    EXPECTED_KEYS = {
        "game_name", 
        "version", 
        "type",
        "desc", 
        "server_script", 
        "client_script", 
        "min_players", 
        "max_players"
    }
    
    actual_keys = set(config.keys())

    missing_keys = EXPECTED_KEYS - actual_keys
    if missing_keys:
        return None, f"Missing required fields: {', '.join(missing_keys)}"

    extra_keys = actual_keys - EXPECTED_KEYS
    if extra_keys:
        return None, f"Unknown fields detected: {', '.join(extra_keys)}. strictly forbidden."

    name = config['game_name'].strip()
    if not name: return None, "Field 'game_name' is empty."
    if len(name) > 15: return None, f"Field 'game_name' exceeds 15 chars."
    if not all(c.isalnum() or c in '_-' for c in name): return None, "Field 'game_name' contains invalid characters."

    version = config['version'].strip()
    parts = version.split('.')
    if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
        return None, f"Field 'version' format invalid. Use 'Major.Minor' (e.g., 1.0)."

    g_type = config['type'].strip().upper()
    if g_type not in ['CLI', 'GUI']:
        return None, "Field 'type' must be either 'CLI' or 'GUI'."

    if not config['desc'].strip(): return None, "Field 'desc' is empty."

    if not os.path.exists(os.path.join(game_path, config['server_script'])):
        return None, f"Server script '{config['server_script']}' not found."
    if not os.path.exists(os.path.join(game_path, config['client_script'])):
        return None, f"Client script '{config['client_script']}' not found."

    try:
        min_p = int(config['min_players'])
        max_p = int(config['max_players'])
        if min_p < 1: return None, "Field 'min_players' must be at least 1."
        if max_p < min_p: return None, "Field 'max_players' cannot be smaller than 'min_players'."
    except ValueError:
        return None, "Fields 'min_players' and 'max_players' must be integers."

    return config, None

def upload_game():
    if not CLIENT_SOCKET:
        print("Not connected.")
        return

    script_dir = os.path.dirname(os.path.abspath(__file__))
    games_root = os.path.join(script_dir, 'games')
    print("\n=== Upload / Update Game ===")
    print(f"(Searching in: ~\developer\games)")
    
    while True:
        folder_name = input("Game Folder Name (e.g., tictactoe): ").strip()
        if not folder_name:
            print("Folder name cannot be empty.")
            continue
        
        game_path = os.path.join(games_root, folder_name)
        
        if not os.path.exists(game_path):
            print(f"[Error] Folder not found: {game_path}")
            continue
        break
    print(f"Validating config.json in '{folder_name}'...")
    config, error = validate_game_config(game_path)

    if error:
        print(f"[Validation Failed] {error}")
        print("Please edit 'config.json' to fix the issue and try again.")
        return
    game_name = config['game_name']
    version = config['version']
    desc = config['desc']
    
    print("\n[Validation Passed]")
    print(f"Game Name:   {game_name}")
    print(f"Version:     {version}")
    print(f"Description: {desc}")
    print(f"Players:     {config.get('min_players')} ~ {config.get('max_players')}")
    
    confirm = input("\nProceed to upload? (y/n): ")
    if confirm.lower() != 'y':
        print("Cancelled.")
        return
    print(f"Packing and uploading...")
    
    shutil.make_archive('temp_upload', 'zip', game_path)
    zip_file = 'temp_upload.zip'
    file_size = os.path.getsize(zip_file)
    
    req = {
        'command': 'UPLOAD_INIT',
        'game_name': game_name,
        'version': version,
        'desc': desc,
        'file_name': f"{game_name}.zip",
        'file_size': file_size,
        'username': USER_DATA['username']
    }
    
    try:
        send_json(CLIENT_SOCKET, req)
        resp = receive_json(CLIENT_SOCKET)
        
        if resp and resp['status'] == 'READY':
            with open(zip_file, 'rb') as f:
                CLIENT_SOCKET.sendall(f.read())
            
            final_resp = receive_json(CLIENT_SOCKET)
            if final_resp:
                print(f"Server: {final_resp['msg']}")
        else:
            msg = resp.get('msg') if resp else "Unknown error"
            print(f"Server Error: {msg}")
            
    except Exception as e:
        print(f"Upload failed: {e}")
        
    if os.path.exists(zip_file): os.remove(zip_file)

def list_my_games():
    if not CLIENT_SOCKET:
        print("Not connected.")
        return [], {}
    try:
        send_json(CLIENT_SOCKET, {'command': 'DEV_LIST_GAMES'})
        resp = receive_json(CLIENT_SOCKET)
        print("\n=== My Games ===")
        print(f"{'No.':<5} {'Name':<15} {'Version':<10} {'Rating':<10} {'Description'}")
        print("-" * 60)
        game_list = []
        games_data = {}
        if resp and resp['status'] == 'OK':
            games_data = resp['data']
            if not resp['data']:
                print("(No games uploaded yet)")
            else:
                for idx, (name, data) in enumerate(resp['data'].items(), 1):
                    ver = data.get('version', '1.0')
                    desc = data.get('desc', '')
                    r_sum = data.get('rating_sum', 0)
                    r_count = data.get('rating_count', 0)
                    avg = f"{round(r_sum/r_count, 1)}" if r_count > 0 else "-"
                    print(f"{idx:<5} {name:<15} {ver:<10} {avg:<10} {desc}")
                    game_list.append(name)
        else:
            print("Failed to fetch list.")
        return game_list, games_data
    except Exception as e:
        print(f"Error fetching list: {e}")
        return [], {}

def view_game_details(game_name, game_data):
    g_type = game_data.get('type', 'Unknown')
    p_min = game_data.get('min_players', '?')
    p_max = game_data.get('max_players', p_min)
    r_sum = game_data.get('rating_sum', 0)
    r_count = game_data.get('rating_count', 0)
    avg_rating = round(r_sum / r_count, 1) if r_count > 0 else 0.0

    print(f"\n========================================")
    print(f" GAME: {game_name}")
    print(f"========================================")
    print(f" Version:      {game_data.get('version', '1.0')}")
    print(f" Type:         {g_type}")
    print(f" Players:      {p_min} - {p_max}")
    print(f" Rating:       {avg_rating} / 5.0  ({r_count} reviews)")
    print(f" Description:  {game_data.get('desc', '')}")
    print(f"----------------------------------------")
    
    comments = game_data.get('comments', [])
    print(f" User Reviews ({len(comments)}):")
    
    if not comments:
        print("  (No reviews yet)")
    else:
        for c in reversed(comments):
            user = c.get('user', 'Anonymous')
            rating = c.get('rating', 0)
            content = c.get('content', '')
            import datetime
            ts = c.get('time', 0)
            date_str = datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M') if ts else ""
            
            print(f"  [{rating}★] {user} ({date_str}): {content}")
    print(f"========================================\n")
    input("Press Enter to return to list...")

def browse_my_games_flow():
    while True:
        game_list, games_data = list_my_games()
        if not game_list:
            input("Press Enter to back...")
            break
            
        print("\nOptions:")
        print("Enter Game Number to view details/reviews (or Enter to back)")
        choice = input("Select: ")
        
        if not choice:
            break
            
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(game_list):
                selected_name = game_list[idx]
                selected_data = games_data[selected_name]
                view_game_details(selected_name, selected_data)
            else:
                print("Invalid number.")
        else:
            print("Invalid input.")

def delete_game():
    if not CLIENT_SOCKET: return
    
    my_games, _ = list_my_games()
    if not my_games:
        return
    
    print("\n=== Delete Game ===")
    sel = input(f"Select Game Number to delete (1-{len(my_games)}): ")
    if not sel.isdigit():
        print("Invalid input.")
        return
    
    idx = int(sel) - 1
    if 0 <= idx < len(my_games):
        game_name = my_games[idx]
    
    confirm = input(f"Are you sure you want to delete '{game_name}'? (y/n): ")
    if confirm.lower() != 'y':
        print("Cancelled.")
        return
    req = {
        'command': 'DELETE_GAME',
        'game_name': game_name
    }
    
    try:
        send_json(CLIENT_SOCKET, req)
        resp = receive_json(CLIENT_SOCKET)
        
        if resp:
            print(f"Server: {resp['msg']}")
        else:
            print("Server no response.")
    except Exception as e:
        print(f"Error: {e}")

def main_menu():
    auth_flow()
    while True:
        print("\n=== Developer Menu ===")
        print("1. List My Games")
        print("2. Upload/Update Game")
        print("3. Delete Game")
        print("4. Exit")
        choice = input("Select (1-4): ")
        
        try:
            if choice == '1':
                browse_my_games_flow()
            elif choice == '2':
                upload_game()
            elif choice == '3':
                delete_game()
            elif choice == '4':
                if CLIENT_SOCKET: CLIENT_SOCKET.close()
                sys.exit()
            else:
                print("Invalid input")
        except (BrokenPipeError, ConnectionResetError):
            print("[Error] Connection lost. Please login again.")
            auth_flow()
        except Exception as e:
            print(f"[Error] Unexpected: {e}")

if __name__ == '__main__':
    print("Please enter the Lobby Server Port displayed on the server terminal.")
    user_input = input(f"Port [Default {SERVER_PORT}]: ")
    if user_input.strip():
        SERVER_PORT = int(user_input)
    main_menu()