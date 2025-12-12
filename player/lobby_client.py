import socket
import json
import os
import sys
import shutil
import time
import subprocess
import threading
import msvcrt

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common.protocol import send_json, receive_json, receive_file_content

PLAYER_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVER_IP = '140.113.17.11'
SERVER_PORT = 0
DOWNLOAD_DIR = os.path.join(PLAYER_BASE_DIR, 'downloads')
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
        print("\n=== Welcome to Game Lobby ===")
        print("1. Login")
        print("2. Register")
        print("3. Exit")
        choice = input("Select: ")

        if choice == '3':
            sys.exit()
        
        if choice not in ['1', '2']:
            print("Invalid input.")
            continue

        username = input("Username: ")
        password = input("Password: ")
        
        sock = connect_server()
        if not sock:
            print("[Error] Cannot connect to server.")
            continue

        if choice == '1': # Login
            req = {'command': 'LOGIN', 'role': 'player', 'username': username, 'password': password}
        else: # Register
            req = {'command': 'REGISTER', 'role': 'player', 'username': username, 'password': password}
        
        try:
            send_json(sock, req)
            resp = receive_json(sock)
            if not resp:
                print("Server closed connection.")
                sock.close()
                continue
            if resp['status'] == 'OK':
                if choice == '1': # Login Success
                    USER_DATA['username'] = username
                    os.makedirs(os.path.join(DOWNLOAD_DIR, username), exist_ok=True)
                    print(f"Login Success! Welcome {username}")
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

def list_store():
    if not CLIENT_SOCKET:
        print("Not connected.")
        return [], {}

    send_json(CLIENT_SOCKET, {'command': 'LIST_GAMES'})
    resp = receive_json(CLIENT_SOCKET)
    
    print("\n=== Game Store ===")
    if resp and resp['status'] == 'OK':
        games = resp.get('data', {})
        if not games:
            print("No games available currently.")
            print("-" * 40)
            return [], {}
        print(f"{'No.':<5} {'Name':<15} {'Rating':<10} {'Description'}")
        print("-" * 60)
        game_list = list(games.keys())
        for idx, name in enumerate(game_list):
            info = games[name]
            r_sum = info.get('rating_sum', 0)
            r_count = info.get('rating_count', 0)
            avg = round(r_sum / r_count, 1) if r_count > 0 else 0.0
            rating_str = f"{avg} ({r_count})"
            print(f"{idx+1:<5} {name:<15} {rating_str:<10} {info['desc']}")
        return game_list, games
    else:
        print("Failed to fetch game list.")
        return [], {}

def write_review(game_name):
    if not CLIENT_SOCKET: return
    print(f"\n--- Reviewing {game_name} ---")
    while True:
        r_str = input("Rating (0-5): ")
        if r_str.isdigit() and 0 <= int(r_str) <= 5:
            rating = int(r_str)
            break
        print("Invalid rating. Please enter 0-5.")
    
    comment = input("Comment: ")
    
    req = {
        'command': 'ADD_REVIEW',
        'game_name': game_name,
        'rating': rating,
        'comment': comment
    }
    
    try:
        send_json(CLIENT_SOCKET, req)
        resp = receive_json(CLIENT_SOCKET)
        if resp:
            print(f"Server: {resp['msg']}")
    except Exception as e:
        print(f"Error: {e}")

def view_game_details(game_name, game_data):
    g_type = game_data.get('type', 'N/A')
    p_min = game_data.get('min_players', '?')
    p_max = game_data.get('max_players', p_min)

    print(f"\n=== {game_name} Details ===")
    print(f"Author: {game_data.get('author', 'Unknown')}")
    print(f"Version: {game_data.get('version', '1.0')}")
    print(f"Type: {g_type}")
    print(f"Players: {p_min} - {p_max}")
    print(f"Description: {game_data.get('desc', '')}")
    
    comments = game_data.get('comments', [])
    print(f"\n--- Reviews ({len(comments)}) ---")
    if not comments:
        print("(No reviews yet)")
    else:
        for c in comments:
            user = c.get('user', 'Anonymous')
            rating = c.get('rating', 0)
            content = c.get('content', '')
            print(f"[{user}] gave {rating} stars: {content}")
    print("-" * 30)

def download_game(game_name):
    if not CLIENT_SOCKET: 
        print("Not connected.")
        return []
    print(f"Requesting download for {game_name}...")
    send_json(CLIENT_SOCKET, {'command': 'DOWNLOAD_REQ', 'game_name': game_name})
    
    resp = receive_json(CLIENT_SOCKET)
    if resp and resp['status'] == 'OK':
        file_size = resp['file_size']
        file_name = resp['file_name']
        
        send_json(CLIENT_SOCKET, {'status': 'READY'})
        
        user_dir = os.path.join(DOWNLOAD_DIR, USER_DATA['username'])
        zip_path = os.path.join(user_dir, file_name)
        
        if receive_file_content(CLIENT_SOCKET, file_size, zip_path):
            print("Download complete. Installing...")
            install_path = os.path.join(user_dir, game_name)
            if os.path.exists(install_path): shutil.rmtree(install_path)
            shutil.unpack_archive(zip_path, install_path)
            print("Installed successfully.")
        else:
            print("Download failed.")
    else:
        print(f"Error: {resp['msg']}")

def list_available_rooms(game_name):
    if not CLIENT_SOCKET: 
        print("Not connected.")
        return []
    
    send_json(CLIENT_SOCKET, {'command': 'LIST_ROOMS'})
    resp = receive_json(CLIENT_SOCKET)
    
    if not resp or resp['status'] != 'OK':
        print("[Error] Failed to fetch room list.")
        return []
        
    all_rooms = resp['data']
    valid_rooms_ids = []
    
    print(f"\n=== Available Rooms for {game_name} ===")
    print(f"{'No.':<5} {'Host':<15} {'Status':<10}")
    print("-" * 35)
    
    counter = 1
    for r_id, info in all_rooms.items():
        if info['game_name'] == game_name and info['status'] == 'WAITING':
            max_p = info.get('max_players', 2)
            player_count = f"{len(info['players'])}/{max_p}"
            print(f"{counter:<5} {info['host']:<15} {player_count:<10}")
            
            valid_rooms_ids.append(r_id)
            counter += 1
            
    if not valid_rooms_ids:
        print("(No rooms available. You can create one!)")
        
    return valid_rooms_ids

def store_menu_flow():
    while True:
        game_list, games_data = list_store()
        if not game_list:
            break
            
        print("\nOptions:")
        print("Enter Game Number to select a game (or Enter to back)")
        choice = input("Select: ")
        
        if not choice: return
            
        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(game_list):
                selected_game = game_list[idx]
                game_info = games_data[selected_game]

                while True:
                    view_game_details(selected_game, game_info)
                    print(f"\nAction for {selected_game}:")
                    print("1. Download Game")
                    print("2. Write Review")
                    print("3. Back to Store")
                    action = input("Select: ")
                    
                    if action == '1':
                        download_game(selected_game)
                    elif action == '2':
                        write_review(selected_game)
                        break 
                    elif action == '3':
                        break
                    else:
                        print("Invalid input.")
            else:
                print("Invalid number.")

def get_local_version(game_name):
    user_dir = os.path.join(DOWNLOAD_DIR, USER_DATA['username'])
    config_path = os.path.join(user_dir, game_name, 'config.json')
    
    if not os.path.exists(config_path):
        return None
        
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return data.get('version', '0.0')
    except:
        return None

def play_flow():
    if not CLIENT_SOCKET: 
        print("Not connected.")
        return []

    store_data = list_store()
    if not store_data: 
        return

    game_list, games_data = store_data
    if not game_list: 
        print("No games available.")
        return
    
    choice = input("Select game number to play/create room (or Enter to back): ")
    if not choice: return
    try:
        idx = int(choice) - 1
        if idx < 0 or idx >= len(game_list): raise ValueError
        game_name = game_list[idx]
    except:
        print("Invalid selection.")
        return
    
    server_game_info = games_data[game_name]
    server_version = server_game_info.get('version', '1.0')
    local_version = get_local_version(game_name)
    local_path = os.path.join(DOWNLOAD_DIR, USER_DATA['username'], game_name)

    need_download = False
    if local_version is None:
        print(f"\n[System] Game '{game_name}' not found locally.")
        need_download = True
    elif local_version != server_version:
        print(f"\n[System] New version detected! (Local: {local_version} -> Server: {server_version})")
        need_download = True
    if need_download:
        print("Auto-downloading latest version...")
        download_game(game_name)
        if get_local_version(game_name) != server_version:
            print("[Error] Update failed. Cannot play.")
            return
    
    print(f"\n=== {game_name} (v{server_version}) ===")
    print("\n1. Create Room")
    print("2. Join Room")
    sub_c = input("Choice: ")
    
    room_id = None
    
    if sub_c == '1':
        send_json(CLIENT_SOCKET, {'command': 'CREATE_ROOM', 'game_name': game_name, 'username': USER_DATA['username']})
        resp = receive_json(CLIENT_SOCKET)
        if resp['status'] == 'OK':
            room_id = resp['room_id']
            print(f"Room Created! ID: {room_id}. Waiting for player...")
    elif sub_c == '2':
        valid_room_ids = list_available_rooms(game_name)
        if not valid_room_ids:
            return
        sel = input(f"Select Room Number (1-{len(valid_room_ids)}): ")
        if not sel.isdigit():
            print("Invalid input.")
            return
        idx = int(sel) - 1
        if 0 <= idx < len(valid_room_ids):
            target_room_id = valid_room_ids[idx]
            send_json(CLIENT_SOCKET, {'command': 'JOIN_ROOM', 'room_id': target_room_id})
            resp = receive_json(CLIENT_SOCKET)
            if resp and resp['status'] == 'OK':
                room_id = target_room_id
                print(f"Joined Room {room_id}. Waiting for host...")
            else:
                msg = resp['msg'] if resp else "Error"
                print(f"Join failed: {msg}")
                return
        else:
            print("Invalid selection.")
            return
    
    if room_id:
        wait_for_game_start(room_id, local_path)

def wait_for_game_start(room_id, game_path):
    print(f"Waiting for game server to start... (Press 'q' to leave room)")
    game_port = None
    try:
        while True:
            if msvcrt.kbhit():
                key = msvcrt.getch()
                try:
                    char = key.decode('utf-8').lower()
                    if char == 'q':
                        print("\nLeaving room...")
                        send_json(CLIENT_SOCKET, {'command': 'LEAVE_ROOM', 'room_id': room_id})
                        receive_json(CLIENT_SOCKET)
                        return
                except:
                    pass
            try:
                send_json(CLIENT_SOCKET, {'command': 'CHECK_ROOM_STATUS', 'room_id': room_id})
                resp = receive_json(CLIENT_SOCKET)
                
                if resp and resp['status'] == 'OK':
                    room_data = resp['room_data']
                    if room_data['status'] == 'PLAYING' and room_data['game_port']:
                        game_port = room_data['game_port']
                        break
                elif resp and resp['status'] == 'FAIL':
                    print("\n Room closed by host")
                    break
                time.sleep(1)
            except Exception as e:
                print(f"Polling error: {e}")
                break
        if game_port:
            print(f"Game Starting on port {game_port}!")
            launch_game_client(game_path, game_port)
        else:
            print("Room closed or error.")
    except KeyboardInterrupt:
        print("\n(Ctrl+C detected) Leaving room...")
        try:
            send_json(CLIENT_SOCKET, {'command': 'LEAVE_ROOM', 'room_id': room_id})
            receive_json(CLIENT_SOCKET)
        except: pass

def launch_game_client(game_path, port):
    config_path = os.path.join(game_path, 'config.json')
    if not os.path.exists(config_path):
        print("Game config missing!")
        return
        
    with open(config_path, 'r') as f:
        config = json.load(f)
        
    client_script = config.get('client_script', 'client.py')
    script_path = os.path.join(game_path, client_script)
    
    cmd = [sys.executable, script_path, SERVER_IP, str(port), USER_DATA['username']]
    subprocess.run(cmd)
    print("Game session ended.")

def main_menu():
    auth_flow()
    while True:
        print("\n=== Lobby Menu ===")
        print("1. Store (Browse / Rate / Download)")
        print("2. Play Game (Create/Join)")
        print("3. Exit")
        choice = input("Select: ")
        
        try:
            if choice == '1':
                store_menu_flow()
            elif choice == '2':
                play_flow()
            elif choice == '3':
                if CLIENT_SOCKET:
                    CLIENT_SOCKET.close()
                sys.exit()
        except (BrokenPipeError, ConnectionResetError):
            print("[Error] Connection lost to server. Please login again.")
            auth_flow() 
        except Exception as e:
            print(f"[Error] Unexpected error: {e}")

if __name__ == '__main__':
    print("Please enter the Lobby Server Port displayed on the server terminal.")
    user_input = input(f"Port [Default {SERVER_PORT}]: ")
    if user_input.strip():
        SERVER_PORT = int(user_input)
    main_menu()