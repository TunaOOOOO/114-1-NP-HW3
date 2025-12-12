import socket
import sys
import threading
import json
import random
import time

if len(sys.argv) < 2:
    print("Usage: server.py <PORT>")
    sys.exit(1)

HOST = '0.0.0.0'
PORT = int(sys.argv[1])

REQUIRED_PLAYERS = 3
clients = []
player_names = {}
game_started = False
turn_idx = 0
target_number = 0
lower_bound = 1
upper_bound = 100

def broadcast(msg_dict):
    """ 廣播 JSON 訊息給所有玩家 """
    msg = json.dumps(msg_dict).encode()
    for c in clients:
        try: c.sendall(msg)
        except: pass

def start_game():
    global game_started, target_number, lower_bound, upper_bound, turn_idx
    
    game_started = True
    target_number = random.randint(1, 100)
    lower_bound = 1
    upper_bound = 100
    turn_idx = 0
    
    print(f"Game Started! Target: {target_number}")
    
    broadcast({
        'type': 'START',
        'msg': f"Game Started! Range: {lower_bound} ~ {upper_bound}",
        'lower': lower_bound,
        'upper': upper_bound,
        'turn_player': player_names[clients[turn_idx]]
    })

def handle_client(conn, addr):
    global lower_bound, upper_bound, turn_idx, game_started
    
    p_name = f"Player {len(clients)}"
    player_names[conn] = p_name
    print(f"{p_name} connected from {addr}")
    
    try:
        conn.sendall(json.dumps({
            'type': 'INFO',
            'msg': f"Welcome {p_name}! Waiting for {REQUIRED_PLAYERS - len(clients)} more players...",
            'my_name': p_name
        }).encode())

        if len(clients) == REQUIRED_PLAYERS and not game_started:
            start_game()

        while True:
            data = conn.recv(1024)
            if not data: break
            
            if not game_started: continue

            msgs = data.decode().replace('}{', '}|{').split('|')
            for m in msgs:
                try:
                    req = json.loads(m)
                    
                    if req['type'] == 'GUESS':
                        if clients[turn_idx] != conn:
                            continue
                        guess = int(req['number'])
                        if not (lower_bound < guess < upper_bound):
                            continue
                        if guess == target_number:
                            broadcast({
                                'type': 'GAME_OVER',
                                'loser': p_name,
                                'msg': f"BOOM! {p_name} guessed {guess} and exploded!",
                                'target': target_number
                            })
                            game_started = False
                            return
                            
                        else:
                            msg_text = f"{p_name} guessed {guess}."
                            if guess > target_number:
                                upper_bound = guess
                            else:
                                lower_bound = guess
                            turn_idx = (turn_idx + 1) % REQUIRED_PLAYERS
                            
                            broadcast({
                                'type': 'UPDATE',
                                'msg': msg_text,
                                'lower': lower_bound,
                                'upper': upper_bound,
                                'turn_player': player_names[clients[turn_idx]],
                                'last_guess': guess
                            })
                except ValueError:
                    pass
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if conn in clients: clients.remove(conn)
        if conn in player_names: del player_names[conn]
        conn.close()
        if game_started and len(clients) < REQUIRED_PLAYERS:
            print("Player disconnected, game aborted.")
            game_started = False

def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((HOST, PORT))
    s.listen(5)
    print(f"Ultimate Password Server listening on {PORT} (Need {REQUIRED_PLAYERS} Players)...")

    try:
        while True:
            conn, addr = s.accept()
            if not game_started and len(clients) < REQUIRED_PLAYERS:
                clients.append(conn)
                threading.Thread(target=handle_client, args=(conn, addr)).start()
            else:
                conn.sendall(json.dumps({'type': 'INFO', 'msg': 'Room is full or game started.'}).encode())
                conn.close()
    finally:
        s.close()

if __name__ == '__main__':
    main()