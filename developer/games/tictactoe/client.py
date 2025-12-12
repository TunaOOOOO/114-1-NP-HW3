import sys
import socket
import json

SERVER_IP = sys.argv[1]
PORT = int(sys.argv[2])
USERNAME = sys.argv[3]

def print_board(board):
    print(f"\n {board[0]} | {board[1]} | {board[2]} ")
    print("---+---+---")
    print(f" {board[3]} | {board[4]} | {board[5]} ")
    print("---+---+---")
    print(f" {board[6]} | {board[7]} | {board[8]} \n")

def make_move(sock, board):
    while True:
        try:
            move = input("Your move (0-8): ")
            if move.isdigit() and 0 <= int(move) <= 8 and board[int(move)] == " ":
                sock.sendall(move.encode())
                break
            else:
                print("Invalid move. Try again.")
        except EOFError:
            break

def main():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.connect((SERVER_IP, PORT))
    except:
        print("Could not connect to game server.")
        return

    my_symbol = None
    
    while True:
        try:
            data = s.recv(4096)
            if not data: break
            
            msgs = data.decode('utf-8').replace('}{', '}|{').split('|')
            
            for m in msgs:
                if not m: continue
                state = json.loads(m)
                
                is_my_turn = False
                if my_symbol:
                    if (my_symbol == 'X' and state['turn'] == 0) or (my_symbol == 'O' and state['turn'] == 1):
                        is_my_turn = True
                if state['type'] == 'INIT':
                    my_symbol = state['symbol']
                    print(f"Game Started! You are {my_symbol}")
                    print_board(state['board'])
                    
                    if (my_symbol == 'X' and state['turn'] == 0) or (my_symbol == 'O' and state['turn'] == 1):
                        print("Your turn! Enter 0-8:")
                        make_move(s, state['board'])
                    else:
                        print("Waiting for opponent...")
                        
                elif state['type'] == 'UPDATE':
                    print_board(state['board'])
                    if state['winner']:
                        if state['winner'] == 'DRAW':
                            print("Game Over! It's a Draw!")
                        else:
                            print(f"Game Over! Winner: {state['winner']}")
                        return
                    
                    if is_my_turn:
                        make_move(s, state['board'])
                    else:
                        print("Waiting for opponent...")
                        
        except Exception as e:
            print(f"Error: {e}")
            break
    s.close()

if __name__ == '__main__':
    main()