import socket
import threading

host = '62.66.162.98'
port = 25565

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.bind((host,port))

clients = []

server.listen(5)
def handle_Client(communication_socket, address):
    clients.append(communication_socket)
    print(f"connected to {address}")

    while True:
        message = communication_socket.recv(1024).decode()

        if not message:
            print(f"{address} disconnected")
            communication_socket.close()
            clients.remove(communication_socket)
            break

        print(f"{address}: {message}")

        for client in clients:
            if client != communication_socket:
                client.send(f"{address[0]}: {message}".encode())

while True:
    communication_socket, address = server.accept()
    thread = threading.Thread(target = handle_Client, args = (communication_socket, address))
    thread.start()