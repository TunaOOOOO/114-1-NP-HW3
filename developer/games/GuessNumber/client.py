import socket
import sys
import json

if len(sys.argv) < 4:
    print("Usage: client.py <IP> <PORT> <USER>")
    sys.exit(1)

SERVER_IP = sys.argv[1]
SERVER_PORT = int(sys.argv[2])
USERNAME = sys.argv[3]

def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.connect((SERVER_IP, SERVER_PORT))
    except Exception as e:
        print(f"Connection failed: {e}")
        return

    my_role_name = "Unknown"
    
    try:
        while True:
            data = s.recv(1024)
            if not data: break
            
            msgs = data.decode().replace('}{', '}|{').split('|')
            
            for m in msgs:
                if not m: continue
                resp = json.loads(m)
                
                type = resp.get('type')
                
                if type == 'INFO':
                    print(f"[System] {resp['msg']}")
                    if 'my_name' in resp:
                        my_role_name = resp['my_name']
                        print(f"You are: {my_role_name}")

                elif type == 'START':
                    print("\n" + "="*30)
                    print(f"{resp['msg']}")
                    print("="*30)
                    if resp['turn_player'] == my_role_name:
                        make_guess(s, resp['lower'], resp['upper'], my_role_name)
                    else:
                        print(f"Waiting for {resp['turn_player']}...")

                elif type == 'UPDATE':
                    print(f"\n-> {resp['msg']}")
                    print(f"Current Range: {resp['lower']} ~ {resp['upper']}")
                    
                    if resp['turn_player'] == my_role_name:
                        make_guess(s, resp['lower'], resp['upper'], my_role_name)
                    else:
                        print(f"Waiting for {resp['turn_player']}...")
                
                elif type == 'GAME_OVER':
                    print("\n" + "!"*30)
                    print(f"{resp['msg']}")
                    print(f"The number was: {resp['target']}")
                    print("!"*30)
                    return

    except Exception as e:
        print(f"Error: {e}")
    finally:
        s.close()

def make_guess(sock, lower, upper, my_role_name):
    """ 處理玩家輸入 """
    while True:
        try:
            print(f"\n>>> YOUR TURN! ({my_role_name})")
            val = input(f"Enter a number between {lower} and {upper}: ")
            
            if not val.isdigit():
                print("Please enter a valid number.")
                continue
                
            guess = int(val)
            if guess <= lower or guess >= upper:
                print(f"Number must be > {lower} and < {upper}!")
                continue
                
            req = {'type': 'GUESS', 'number': guess}
            sock.sendall(json.dumps(req).encode())
            break
            
        except ValueError:
            print("Invalid input.")
        except EOFError:
            sys.exit()

if __name__ == '__main__':
    main()