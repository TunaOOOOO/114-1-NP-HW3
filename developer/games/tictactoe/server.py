import sys
import socket
import threading
import json

HOST = '0.0.0.0'
PORT = int(sys.argv[1])

clients = []
board = [" "] * 9
turn = 0

def check_win():
    wins = [(0,1,2), (3,4,5), (6,7,8), (0,3,6), (1,4,7), (2,5,8), (0,4,8), (2,4,6)]
    for a,b,c in wins:
        if board[a] == board[b] == board[c] and board[a] != " ":
            return board[a]
    if " " not in board: return "DRAW"
    return None

def broadcast(data):
    msg = json.dumps(data).encode()
    for c in clients:
        try: c.sendall(msg)
        except: pass

def handle(conn, player_idx):
    global turn
    symbol = "X" if player_idx == 0 else "O"
    try:
        conn.sendall(json.dumps({'type': 'INIT', 'symbol': symbol, 'board': board, 'turn': turn}).encode())
        while True:
            data = conn.recv(1024)
            if not data: break
            move = int(data.decode())
            
            if turn == player_idx and board[move] == " ":
                board[move] = symbol
                winner = check_win()
                turn = 1 - turn
                broadcast({'type': 'UPDATE', 'board': board, 'turn': turn, 'winner': winner})
                if winner: break
    except:
        pass
    finally:
        conn.close()

def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((HOST, PORT))
    s.listen(2)
    print(f"Game Server running on {PORT}")
    
    while len(clients) < 2:
        conn, addr = s.accept()
        clients.append(conn)
        threading.Thread(target=handle, args=(conn, len(clients)-1)).start()
    
    for t in threading.enumerate():
        if t is not threading.current_thread(): t.join()

if __name__ == '__main__':
    main()