import socket
import threading
import json
import os
import sys
import shutil
import time
import subprocess
import random

# Add parent dir to path to import common
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common.protocol import send_json, receive_json, receive_file_content, find_free_port

SERVER_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
HOST = '0.0.0.0'
MAIN_SERVER_PORT = None
DB_DIR = os.path.join(SERVER_BASE_DIR, 'db')
GAME_STORAGE = os.path.join(SERVER_BASE_DIR, 'uploaded_games')
USERS_DB = os.path.join(DB_DIR, 'users.json')
GAMES_DB = os.path.join(DB_DIR, 'games.json')
HISTORY_DB = os.path.join(DB_DIR, 'play_history.json')

# In-memory states
connected_users = {} # username -> socket
rooms = {} # room_id -> room_info
active_game_processes = {} # room_id -> subprocess

def load_json(path, default={}):
    if not os.path.exists(path):
        return default
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_json(path, data):
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4)

def ensure_dirs():
    os.makedirs(DB_DIR, exist_ok=True)
    os.makedirs(GAME_STORAGE, exist_ok=True)
    if not os.path.exists(USERS_DB): save_json(USERS_DB, {'dev': {}, 'player': {}})
    if not os.path.exists(GAMES_DB): save_json(GAMES_DB, {})
    if not os.path.exists(HISTORY_DB): save_json(HISTORY_DB, {})

def update_play_history(player_list, game_name):
    history = load_json(HISTORY_DB)
    
    for player in player_list:
        if player not in history:
            history[player] = []
        
        if game_name not in history[player]:
            history[player].append(game_name)
            
    save_json(HISTORY_DB, history)
    print(f"[System] Updated play history for {player_list} -> {game_name}")

def handle_client(conn, addr):
    current_user_key = None
    
    try:
        while True:
            request = receive_json(conn)
            if not request:
                break
            
            cmd = request.get('command')
            if cmd != 'CHECK_ROOM_STATUS':
                print(f"[Request] {addr} | Cmd: {cmd}")
            
            # --- Auth Handling ---
            if cmd == 'REGISTER':
                role = request['role']
                username = request['username']
                password = request['password']
                db = load_json(USERS_DB)
                role_db = db.get(role, {})
                
                if username in role_db:
                    send_json(conn, {'status': 'FAIL', 'msg': 'Account already exists'})
                else:
                    role_db[username] = password
                    db[role] = role_db
                    save_json(USERS_DB, db)
                    send_json(conn, {'status': 'OK', 'msg': 'Registration successful'})

            elif cmd == 'LOGIN':
                role = request['role']
                username = request['username']
                password = request['password']
                
                db = load_json(USERS_DB)
                role_db = db.get(role, {})
                
                if username in role_db and role_db[username] == password:
                    user_key = (role, username)
                    
                    # 拒絕重複登入
                    if user_key in connected_users:
                        print(f"[System] Rejecting duplicate login for {username}")
                        send_json(conn, {'status': 'FAIL', 'msg': 'Account already logged in on another device'})
                    else:
                        connected_users[user_key] = conn
                        current_user_key = user_key
                        send_json(conn, {'status': 'OK', 'msg': 'Login successful'})
                else:
                    send_json(conn, {'status': 'FAIL', 'msg': 'Invalid username or password'})

            # --- Developer Use Cases ---
            elif cmd == 'UPLOAD_INIT':
                game_name = request['game_name']
                current_author = current_user_key[1] if current_user_key else 'Unknown'
                games = load_json(GAMES_DB)
                if game_name in games:
                    original_author = games[game_name]['author']
                    if original_author != current_author:
                        print(f"[Security] {current_author} tried to overwrite {game_name} owned by {original_author}")
                        send_json(conn, {'status': 'FAIL', 'msg': 'Permission Denied: You are not the author of this game.'})
                        continue
                # 權限通過
                desc = request['desc']
                file_size = request['file_size']
                file_name = request['file_name']
                version = request.get('version', '1.0')
                
                send_json(conn, {'status': 'READY'})
                
                save_dir = os.path.join(GAME_STORAGE, game_name)
                if os.path.exists(save_dir): shutil.rmtree(save_dir)
                os.makedirs(save_dir, exist_ok=True)
                
                zip_path = os.path.join(save_dir, file_name)
                
                if receive_file_content(conn, file_size, zip_path):
                    shutil.unpack_archive(zip_path, save_dir)
                    game_root_dir = save_dir
                    if not os.path.exists(os.path.join(save_dir, 'config.json')):
                        try:
                            subdirs = [d for d in os.listdir(save_dir) if os.path.isdir(os.path.join(save_dir, d))]
                            if subdirs: game_root_dir = os.path.join(save_dir, subdirs[0])
                        except: pass
                    min_players = 2
                    max_players = 2 
                    game_type = "Unknown"
                    conf_path = os.path.join(game_root_dir, 'config.json')
                    if os.path.exists(conf_path):
                        try:
                            with open(conf_path, 'r', encoding='utf-8') as f:
                                c = json.load(f)
                                min_players = c.get('min_players', 2)
                                max_players = c.get('max_players', min_players)
                                game_type = c.get('type', 'Unknown')
                        except: pass
                    old_game = games.get(game_name, {})
                    games[game_name] = {
                        'author': current_author,
                        'desc': desc,
                        'version': version,
                        'filename': file_name,
                        'upload_time': time.time(),
                        'rating_sum': old_game.get('rating_sum', 0),
                        'rating_count': old_game.get('rating_count', 0),
                        'comments': old_game.get('comments', []),
                        'min_players': min_players,
                        'max_players': max_players,
                        'type': game_type
                    }
                    save_json(GAMES_DB, games)
                    send_json(conn, {'status': 'OK', 'msg': f'Game uploaded. Requires {min_players} players.'})
                else:
                    send_json(conn, {'status': 'FAIL', 'msg': 'Transfer failed'})

            elif cmd == 'DELETE_GAME':
                game_name = request['game_name']
                current_author = current_user_key[1] if current_user_key else 'Unknown'
                
                games = load_json(GAMES_DB)
                
                if game_name not in games:
                    send_json(conn, {'status': 'FAIL', 'msg': 'Game not found.'})
                else:
                    # 權限檢查
                    if games[game_name]['author'] != current_author:
                        send_json(conn, {'status': 'FAIL', 'msg': 'Permission Denied: You cannot delete games owned by others.'})
                    else:
                        active_count = 0
                        for r_info in rooms.values():
                            if r_info['game_name'] == game_name:
                                active_count += 1
                        if active_count > 0:
                                send_json(conn, {'status': 'FAIL', 'msg': f'Cannot delete: There are {active_count} active rooms playing this game.'})
                        else:
                            # 1. 刪除 DB 紀錄
                            del games[game_name]
                            save_json(GAMES_DB, games)
                            
                            # 2. 刪除實體檔案
                            game_dir = os.path.join(GAME_STORAGE, game_name)
                            if os.path.exists(game_dir):
                                try:
                                    shutil.rmtree(game_dir)
                                except: pass
                            send_json(conn, {'status': 'OK', 'msg': f'Game {game_name} deleted.'})
            
            elif cmd == 'DEV_LIST_GAMES':
                games = load_json(GAMES_DB)
                author = current_user_key[1] if current_user_key else 'Unknown'
                my_games = {k:v for k,v in games.items() if v['author'] == author}
                send_json(conn, {'status': 'OK', 'data': my_games})

            # --- Player Use Cases ---
            elif cmd == 'ADD_REVIEW':
                game_name = request['game_name']
                rating = request['rating']
                comment = request['comment']
                username = current_user_key[1] if current_user_key else 'Unknown'
                history = load_json(HISTORY_DB)
                user_history = history.get(username, [])
                if game_name not in user_history:
                    send_json(conn, {'status': 'FAIL', 'msg': 'Permission Denied: You must play this game before reviewing.'})
                    continue
                games = load_json(GAMES_DB)
                
                if game_name in games:
                    if not (0 <= rating <= 5):
                        send_json(conn, {'status': 'FAIL', 'msg': 'Rating must be 0-5'})
                        continue
                    game = games[game_name]
                    
                    if 'rating_sum' not in game: game['rating_sum'] = 0
                    if 'rating_count' not in game: game['rating_count'] = 0
                    if 'comments' not in game: game['comments'] = []
                    
                    game['rating_sum'] += rating
                    game['rating_count'] += 1
                    game['comments'].append({
                        'user': username,
                        'rating': rating,
                        'content': comment,
                        'time': time.time()
                    })
                    
                    save_json(GAMES_DB, games)
                    send_json(conn, {'status': 'OK', 'msg': 'Review submitted!'})
                else:
                    send_json(conn, {'status': 'FAIL', 'msg': 'Game not found'})

            elif cmd == 'LIST_GAMES':
                games = load_json(GAMES_DB)
                send_json(conn, {'status': 'OK', 'data': games})

            elif cmd == 'DOWNLOAD_REQ':
                game_name = request['game_name']
                games = load_json(GAMES_DB)
                if game_name in games:
                    game_data = games[game_name]
                    zip_path = os.path.join(GAME_STORAGE, game_name, game_data['filename'])
                    if os.path.exists(zip_path):
                        send_json(conn, {'status': 'OK', 'file_size': os.path.getsize(zip_path), 'file_name': game_data['filename']})
                        ready = receive_json(conn)
                        if ready['status'] == 'READY':
                            with open(zip_path, 'rb') as f:
                                conn.sendall(f.read())
                    else:
                        send_json(conn, {'status': 'FAIL', 'msg': 'File not found on server'})
                else:
                    send_json(conn, {'status': 'FAIL', 'msg': 'Game not found'})

            elif cmd == 'CREATE_ROOM':
                game_name = request['game_name']
                username = current_user_key[1] if current_user_key else 'Unknown'
                games = load_json(GAMES_DB)
                if game_name not in games:
                    send_json(conn, {'status': 'FAIL', 'msg': 'Game not found or has been deleted.'})
                    continue
                game_info = games.get(game_name, {})
                required_players = game_info.get('min_players', 2)
                while True:
                    room_id = str(random.randint(1000, 9999))
                    if room_id not in rooms:
                        rooms[room_id] = {
                            'game_name': game_name,
                            'host': username,
                            'players': [username],
                            'status': 'WAITING',
                            'game_port': None,
                            'max_players': required_players
                        }
                        send_json(conn, {'status': 'OK', 'room_id': room_id})
                        break

            elif cmd == 'LIST_ROOMS':
                send_json(conn, {'status': 'OK', 'data': rooms})

            elif cmd == 'JOIN_ROOM':
                r_id = request['room_id']
                username = current_user_key[1] if current_user_key else 'Unknown'
                if r_id in rooms and rooms[r_id]['status'] == 'WAITING':
                    if username not in rooms[r_id]['players']:
                        rooms[r_id]['players'].append(username)
                    send_json(conn, {'status': 'OK', 'msg': 'Joined'})
                    current_count = len(rooms[r_id]['players'])
                    max_count = rooms[r_id].get('max_players', 2)
                    if current_count >= max_count:
                        start_game_process(r_id)
                else:
                    send_json(conn, {'status': 'FAIL', 'msg': 'Room unavailable'})

            elif cmd == 'LEAVE_ROOM':
                r_id = request['room_id']
                username = current_user_key[1] if current_user_key else 'Unknown'
                
                if r_id in rooms:
                    if username in rooms[r_id]['players']:
                        rooms[r_id]['players'].remove(username)
                        print(f"[System] {username} left room {r_id}")
                    
                    if len(rooms[r_id]['players']) == 0:
                        del rooms[r_id]
                        print(f"[System] Room {r_id} is empty and deleted.")
                    
                    send_json(conn, {'status': 'OK', 'msg': 'Left room'})
                else:
                    send_json(conn, {'status': 'FAIL', 'msg': 'Room not found'})

            elif cmd == 'CHECK_ROOM_STATUS':
                r_id = request['room_id']
                if r_id in rooms:
                    send_json(conn, {'status': 'OK', 'room_data': rooms[r_id]})
                else:
                    send_json(conn, {'status': 'FAIL'})

    except Exception as e:
        if "forcibly closed" not in str(e):
            print(f"[Error] Client {addr}: {e}")
    finally:
        if current_user_key and connected_users.get(current_user_key) == conn:
            del connected_users[current_user_key]
        conn.close()

def start_game_process(room_id):
    room = rooms[room_id]
    game_name = room['game_name']

    base_dir = os.path.join(GAME_STORAGE, game_name)
    game_root_dir = base_dir
    
    if not os.path.exists(os.path.join(base_dir, 'config.json')):
        inner_dir = os.path.join(base_dir, game_name)
        if os.path.exists(os.path.join(inner_dir, 'config.json')):
            game_root_dir = inner_dir
        else:
            try:
                subdirs = [d for d in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, d))]
                if subdirs: game_root_dir = os.path.join(base_dir, subdirs[0])
            except: pass
            
    config_path = os.path.join(game_root_dir, 'config.json')
    if not os.path.exists(config_path):
        print(f"Error: Config not found for {game_name}")
        return

    with open(config_path, 'r') as f:
        config = json.load(f)

    server_script = config.get('server_script', 'server.py')
    script_path = os.path.join(game_root_dir, server_script)
    
    # 尋找 Port 時排除 Main Server Port
    port = find_free_port(exclude_ports=[MAIN_SERVER_PORT])
    
    cmd = [sys.executable, script_path, str(port)]
    print(f"[System] Spawning game server for room {room_id} on port {port}")
    
    proc = subprocess.Popen(cmd, cwd=game_root_dir)
    active_game_processes[room_id] = proc
    
    room['game_port'] = port
    room['status'] = 'PLAYING'

    update_play_history(room['players'], game_name)

def main():
    global MAIN_SERVER_PORT
    ensure_dirs()
    
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    MAIN_SERVER_PORT = find_free_port()
    
    try:
        server.bind((HOST, MAIN_SERVER_PORT))
    except OSError:
        print(f"Error binding to port {MAIN_SERVER_PORT}")
        return

    server.listen(5)
    server.settimeout(1.0)
    
    print(f"[*] Main Server listening on {HOST}:{MAIN_SERVER_PORT}")
    
    try:
        while True:
            try:
                client, addr = server.accept()
                t = threading.Thread(target=handle_client, args=(client, addr))
                t.daemon = True
                t.start()
            except socket.timeout:
                continue
            except OSError:
                break
    except KeyboardInterrupt:
        print("\n[System] Server stopping...")
    finally:
        server.close()
        print("[System] Cleaning up game processes...")
        for pid, proc in active_game_processes.items():
            try:
                proc.terminate()
            except:
                pass

if __name__ == '__main__':
    main()