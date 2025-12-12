import socket
import sys
import threading
import json

if len(sys.argv) < 2:
    print("Usage: server.py <PORT>")
    sys.exit(1)

HOST = '0.0.0.0'
PORT = int(sys.argv[1])

clients = []
player_map = {}
board = {}
turn = 'Black'
game_over = False

def check_win(x, y, symbol):
    directions = [(1,0), (0,1), (1,1), (1,-1)]
    for dx, dy in directions:
        count = 1
        for i in range(1, 5):
            if board.get((x + i*dx, y + i*dy)) == symbol: count += 1
            else: break
        for i in range(1, 5):
            if board.get((x - i*dx, y - i*dy)) == symbol: count += 1
            else: break
        if count >= 5: return True
    return False

def broadcast(msg_dict):
    msg = json.dumps(msg_dict).encode()
    for c in clients:
        try: c.sendall(msg)
        except: pass

def handle_client(conn, addr):
    global turn, game_over
    
    symbol = 'Black' if len(clients) == 1 else 'White'
    player_map[conn] = symbol
    
    print(f"Player {addr} joined as {symbol}")
    
    conn.sendall(json.dumps({
        'type': 'INIT',
        'symbol': symbol,
        'turn': turn
    }).encode())

    try:
        while True:
            data = conn.recv(1024)
            if not data: break
            
            msgs = data.decode().replace('}{', '}|{').split('|')
            for m in msgs:
                req = json.loads(m)
                
                if req['type'] == 'MOVE' and not game_over:
                    if turn != symbol: continue
                    
                    x, y = req['x'], req['y']
                    if (x, y) not in board:
                        board[(x, y)] = symbol
                        
                        if check_win(x, y, symbol):
                            game_over = True
                            winner = symbol
                        else:
                            winner = None
                            turn = 'White' if turn == 'Black' else 'Black'
                        
                        broadcast({
                            'type': 'UPDATE',
                            'x': x, 'y': y,
                            'symbol': symbol,
                            'turn': turn,
                            'winner': winner
                        })
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if conn in clients: clients.remove(conn)
        conn.close()

def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((HOST, PORT))
    s.listen(5)
    print(f"Gomoku Server listening on {PORT}...")

    try:
        while True:
            conn, addr = s.accept()
            clients.append(conn)
            if len(clients) <= 2:
                threading.Thread(target=handle_client, args=(conn, addr)).start()
            else:
                conn.close()
    finally:
        s.close()

if __name__ == '__main__':
    main()