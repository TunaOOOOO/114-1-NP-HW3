import socket
import sys
import threading

if len(sys.argv) < 4:
    print("Usage: client.py <SERVER_IP> <SERVER_PORT> <USERNAME>")
    sys.exit(1)

SERVER_IP = sys.argv[1]
SERVER_PORT = int(sys.argv[2])
USERNAME = sys.argv[3]

def receive_msg(sock):
    while True:
        try:
            data = sock.recv(1024)
            if not data:
                print("\nDisconnected from server.")
                break
            print(data.decode())
        except:
            break

def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.connect((SERVER_IP, SERVER_PORT))
        print(f"Connected to Game Server as {USERNAME}")
    except Exception as e:
        print(f"Connection failed: {e}")
        return

    threading.Thread(target=receive_msg, args=(s,), daemon=True).start()

    try:
        while True:
            msg = input()
            if msg.lower() == 'exit':
                break
            s.sendall(msg.encode())
    except KeyboardInterrupt:
        pass
    finally:
        s.close()

if __name__ == '__main__':
    main()