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
game_state = {}

def broadcast(msg):
    for c in clients:
        try:
            c.sendall(msg.encode())
        except:
            pass

def handle_client(conn, addr):
    print(f"Player connected from {addr}")
    try:
        conn.sendall("Welcome to the game!\n".encode())
        while True:
            data = conn.recv(1024)
            if not data:
                break
            msg = data.decode().strip()
            print(f"Received: {msg}")
            broadcast(f"Echo: {msg}")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        if conn in clients: clients.remove(conn)
        conn.close()

def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind((HOST, PORT))
    s.listen(5)
    print(f"Game Server listening on port {PORT}...")

    try:
        while True:
            conn, addr = s.accept()
            clients.append(conn)
            threading.Thread(target=handle_client, args=(conn, addr)).start()
    except KeyboardInterrupt:
        print("Server stopping...")
    finally:
        s.close()

if __name__ == '__main__':
    main()