import socket
import threading
import datetime
import json
import os
import re
import time
from colorama import init, Fore, Style

init(autoreset=True)

# config
SERVER_IP = "62.66.162.98"
PORT = 25565
LOG_FILE = "chat_log.txt"
BRUGERE = ["molin", "bertram"]
RECONNECT_DELAY = 5
# big negus
username = ""
current_input = ""
cursor_pos = 0  # cursor position in the input string
input_lock = threading.Lock()
stop_event = threading.Event()

# logging
def load_log():
    if os.path.exists(LOG_FILE):
        with open(LOG_FILE, 'r') as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []
    return []

def save_message(entry):
    log = load_log()
    log.append(entry)
    with open(LOG_FILE, 'w') as f:
        json.dump(log, f, ensure_ascii=False, indent=4)

# UI
def clear_input_line():
    print(f"\r{' ' * 80}\r", end='', flush=True)

def redraw_input():
    with input_lock:
        # Show input with cursor position
        display_text = current_input[:cursor_pos] + "│" + current_input[cursor_pos:]
        print(f"\r{Fore.CYAN}> {display_text}{Style.RESET_ALL}", end='', flush=True)

def print_message(text, color = Fore.WHITE):
    clear_input_line()
    print(f"{color}{text}{Style.RESET_ALL}")
    redraw_input()

# vis besked
def format_timestamp():
    return datetime.datetime.now().strftime("%H:%M:%S")

def display_message(raw):
    ts = format_timestamp()
    
    #system besked til join/leave
    if "har taget sig sammen til at komme på" in raw or "skræd" in raw:
        print_message(f"[{ts}] *** {raw} ***", Fore.YELLOW)
        save_message({"type": "System", "time": ts, "text": raw})
        return
    
    # vis egen besked
    if raw.startswith(f"{username}:"):
        print_message(f"[{ts}] {raw}", Fore.GREEN)
        save_message({"type": "sent", "time": ts, "text": raw})
        return
    
    # vis besked fra andre
    print_message(f"[{ts}] {raw}", Fore.WHITE)
    save_message({"type": "received", "time": ts, "text": raw})
    

# funktion til at modtage fra server
def receive_messages(sock):
    while not stop_event.is_set():
        try:
            message = sock.recv(1024).decode()
            if message:
                display_message(message)
        except:
            if not stop_event.is_set():
                print_message("Server fik kræft.", Fore.RED)
            break
 
# funktion til at sende beskeder til server        
def send_messages(sock):
    global current_input, cursor_pos
    redraw_input()

    while not stop_event.is_set():
        try:
            char = _getch()

            if char in ("\r", "\n"):  # Enter
                with input_lock:
                    message = current_input.strip()
                    current_input = ""
                    cursor_pos = 0
                clear_input_line()

                if not message:
                    redraw_input()
                    continue

                # Commands
                if message.lower() == "/quit":
                    print_message("Fucker af...", Fore.YELLOW)
                    sock.sendall(f"{username} skræd".encode())
                    stop_event.set()
                    sock.close()
                    break

                elif message.lower() == "/history":
                    show_history()

                elif message.lower() == "/help":
                    show_help()

                else:
                    sock.sendall(f"{username}: {message}".encode())
                    print_message(f"[{format_timestamp()}] {username}: {message}", Fore.GREEN)
                    save_message({"type": "sent", "time": format_timestamp(), "text": f"{username}: {message}"})

                redraw_input()

            elif char == "\x08":  # Backspace
                with input_lock:
                    if cursor_pos > 0:
                        current_input = current_input[:cursor_pos-1] + current_input[cursor_pos:]
                        cursor_pos -= 1
                redraw_input()

            elif char == "\x00" or char == "\xe0":  # Special key (Windows)
                next_char = _getch()
                if next_char == "K":  # Left arrow
                    with input_lock:
                        if cursor_pos > 0:
                            cursor_pos -= 1
                    redraw_input()
                elif next_char == "M":  # Right arrow
                    with input_lock:
                        if cursor_pos < len(current_input):
                            cursor_pos += 1
                    redraw_input()
                elif next_char == "S":  # Delete key
                    with input_lock:
                        if cursor_pos < len(current_input):
                            current_input = current_input[:cursor_pos] + current_input[cursor_pos+1:]
                    redraw_input()
                elif next_char == "H":  # Home key
                    with input_lock:
                        cursor_pos = 0
                    redraw_input()
                elif next_char == "O":  # End key
                    with input_lock:
                        cursor_pos = len(current_input)
                    redraw_input()

            elif char == "\x03":  # Ctrl+C
                stop_event.set()
                sock.close()
                break

            else:
                with input_lock:
                    current_input = current_input[:cursor_pos] + char + current_input[cursor_pos:]
                    cursor_pos += 1
                redraw_input()

        except Exception as e:
            break

#helpers
def show_help():
    print_message("─" * 40, Fore.CYAN)
    print_message(" /quit              - Fuck af", Fore.CYAN)
    print_message(" /history           - vis chat log", Fore.CYAN)
    print_message(" /help              - tf tror du selv", Fore.CYAN)
    print_message("─ Keyboard Controls ─────────────", Fore.CYAN)
    print_message(" ← → (arrows)       - move cursor", Fore.CYAN)
    print_message(" Delete             - delete char", Fore.CYAN)
    print_message(" Backspace          - delete left", Fore.CYAN)
    print_message(" Home/End           - move to line edges", Fore.CYAN)
    print_message("─" * 40, Fore.CYAN)

def show_history():
    log = load_log()
    if not log:
        print_message("intet historik bror, sig noget", Fore.YELLOW)
        return
    print_message("─── Chat History (de sidste 20) ───", Fore.CYAN)
    for entry in log[-20:]:
        color = {
            "sent": Fore.GREEN,
            "received": Fore.WHITE,
            "system": Fore.YELLOW,
        }.get(entry.get("type"), Fore.WHITE)
        print_message(f"[{entry.get('time', '?')}] {entry.get('text', '')}", color)
    print_message("─────────────────────────────", Fore.CYAN)

 # cross-platform getch implementation   
try:
    import msvcrt
    def _getch():
        ch = msvcrt.getwch()
        return ch
except ImportError:
    import sys, tty, termios
    def _getch():
        fd = sys.stdin.fileno()
        old = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            return sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)

def connect():
    while not stop_event.is_set():
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.connect((SERVER_IP, PORT))
            print_message(f"yooo '{username}' er her, velkommen til dit fede svin/dumme borderhopper. Skriv /help for commands.", Fore.GREEN)
            sock.sendall(f"{username} har taget sig sammen til at komme på".encode())
            return sock
        except Exception:
            print_message(f"Jaer nej, den prøver vi sku lige igen om {RECONNECT_DELAY}s...", Fore.RED)
            time.sleep(RECONNECT_DELAY)
    return None

def main():
    global username

    os.system("cls" if os.name == "nt" else "clear")
    print(Fore.CYAN + r"""
  ____  _____ _____ _   _  ____ 
 |  _ \| ____|  ___| \ | ||  _ \
 | | | |  _| | |_  |  \| || | | |
 | |_| | |___|  _| | |\  || |_| |
 |____/|_____|_|   |_| \_||____/
""" + Style.RESET_ALL)

    # Username picker
    print(Fore.CYAN + "Hvem fuck er du?" + Style.RESET_ALL)
    for i, name in enumerate(BRUGERE, 1):
        print(Fore.CYAN + f"  {i}. {name}" + Style.RESET_ALL)

    while True:
        choice = input(Fore.CYAN + "skriv 1 eller 2: " + Style.RESET_ALL).strip()
        if choice in ("1", "2"):
            username = BRUGERE[int(choice) - 1]
            break
        print(Fore.RED + "bror er du retarded? jeg sagde et eller to" + Style.RESET_ALL)

    sock = connect()
    if not sock:
        return

    receiver = threading.Thread(target=receive_messages, args=(sock,), daemon=True)
    receiver.start()

    # Auto-reconnect loop
    while not stop_event.is_set():
        send_messages(sock)
        if not stop_event.is_set():
            print_message(f"reconnecter om {RECONNECT_DELAY}s hold nu kæft", Fore.YELLOW)
            time.sleep(RECONNECT_DELAY)
            sock = connect()
            if sock:
                receiver = threading.Thread(target=receive_messages, args=(sock,), daemon=True)
                receiver.start()

    print(Fore.YELLOW + "ses niggaaa!" + Style.RESET_ALL)

if __name__ == "__main__":
    main()
22