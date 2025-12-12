import socket
import struct
import json
import os
import random

def send_json(sock, data):
    json_data = json.dumps(data).encode('utf-8')
    header = struct.pack('!I', len(json_data))
    try:
        sock.sendall(header + json_data)
    except Exception as e:
        print(f"[Protocol] Send error: {e}")
        raise e

def receive_json(sock):
    try:
        header = recvall(sock, 4)
        if not header:
            return None
        length = struct.unpack('!I', header)[0]
        
        body = recvall(sock, length)
        if not body:
            return None
        return json.loads(body.decode('utf-8'))
    except Exception as e:
        print(f"[Protocol] Receive error: {e}")
        return None

def recvall(sock, n):
    data = bytearray()
    while len(data) < n:
        packet = sock.recv(n - len(data))
        if not packet:
            return None
        data.extend(packet)
    return data

def send_file(sock, file_path):
    file_size = os.path.getsize(file_path)
    file_name = os.path.basename(file_path)
    
    meta = {'type': 'FILE_META', 'filename': file_name, 'size': file_size}
    send_json(sock, meta)
    
    resp = receive_json(sock)
    if not resp or resp.get('status') != 'READY':
        print("Peer not ready for file.")
        return False

    with open(file_path, 'rb') as f:
        while True:
            bytes_read = f.read(4096)
            if not bytes_read:
                break
            sock.sendall(bytes_read)
    return True

def receive_file_content(sock, size, save_path):
    received = 0
    with open(save_path, 'wb') as f:
        while received < size:
            chunk_size = min(4096, size - received)
            data = sock.recv(chunk_size)
            if not data:
                break
            f.write(data)
            received += len(data)
    return received == size

def find_free_port(start: int = 20000, end: int = 25000, exclude_ports = None) -> int:
    # 尋找一個未被佔用的port
    if exclude_ports is None:
        exclude_ports = []
    while True:
        port = random.randint(start, end)
        if port in exclude_ports:
            continue
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue