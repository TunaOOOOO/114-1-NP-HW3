import socket
import sys
import threading
import json
import tkinter as tk
from tkinter import messagebox

if len(sys.argv) < 4:
    print("Usage: client.py <IP> <PORT> <USER>")
    sys.exit(1)

SERVER_IP = sys.argv[1]
SERVER_PORT = int(sys.argv[2])
USERNAME = sys.argv[3]

class GomokuClient:
    def __init__(self, master):
        self.master = master
        self.master.title(f"Gomoku - {USERNAME}")
        self.sock = None
        self.my_symbol = None
        self.current_turn = None
        
        self.board_size = 15
        self.cell_size = 30
        self.padding = 20
        
        self.canvas = tk.Canvas(master, width=500, height=550, bg='#DEB887')
        self.canvas.pack()
        
        self.info_label = tk.Label(master, text="Connecting...", font=("Arial", 12))
        self.info_label.pack(pady=5)
        
        self.draw_board()
        self.canvas.bind("<Button-1>", self.on_click)
        
        self.connect_server()

    def draw_board(self):
        for i in range(self.board_size):
            start_x = self.padding
            end_x = self.padding + (self.board_size - 1) * self.cell_size
            y = self.padding + i * self.cell_size
            self.canvas.create_line(start_x, y, end_x, y)
            
            start_y = self.padding
            end_y = self.padding + (self.board_size - 1) * self.cell_size
            x = self.padding + i * self.cell_size
            self.canvas.create_line(x, start_y, x, end_y)

    def draw_piece(self, x, y, symbol):
        cx = self.padding + x * self.cell_size
        cy = self.padding + y * self.cell_size
        r = 12
        color = 'black' if symbol == 'Black' else 'white'
        self.canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill=color, outline='black')

    def on_click(self, event):
        if not self.my_symbol: return
        if self.current_turn != self.my_symbol: return
        
        x = round((event.x - self.padding) / self.cell_size)
        y = round((event.y - self.padding) / self.cell_size)
        
        if 0 <= x < self.board_size and 0 <= y < self.board_size:
            req = {'type': 'MOVE', 'x': x, 'y': y}
            try:
                self.sock.sendall(json.dumps(req).encode())
            except:
                messagebox.showerror("Error", "Disconnected from server")

    def connect_server(self):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((SERVER_IP, SERVER_PORT))
            threading.Thread(target=self.listen_server, daemon=True).start()
        except Exception as e:
            self.info_label.config(text=f"Connection Failed: {e}")

    def listen_server(self):
        while True:
            try:
                data = self.sock.recv(1024)
                if not data: break
                
                msgs = data.decode().replace('}{', '}|{').split('|')
                for m in msgs:
                    msg = json.loads(m)
                    self.master.after(0, self.handle_msg, msg)
            except:
                break

    def handle_msg(self, msg):
        if msg['type'] == 'INIT':
            self.my_symbol = msg['symbol']
            self.current_turn = msg['turn']
            self.update_status()
            
        elif msg['type'] == 'UPDATE':
            self.draw_piece(msg['x'], msg['y'], msg['symbol'])
            self.current_turn = msg['turn']
            
            if msg['winner']:
                if msg['winner'] == self.my_symbol:
                    txt = "You Win!"
                else:
                    txt = "You Lose!"
                self.info_label.config(text=f"Game Over. {txt}")
                messagebox.showinfo("Game Over", txt)
            else:
                self.update_status()

    def update_status(self):
        txt = f"You are: {self.my_symbol}. "
        if self.current_turn == self.my_symbol:
            txt += "Your Turn!"
            self.info_label.config(text=txt, fg="red")
        else:
            txt += "Opponent's Turn..."
            self.info_label.config(text=txt, fg="black")

def main():
    root = tk.Tk()
    app = GomokuClient(root)
    root.mainloop()

if __name__ == '__main__':
    main()