import socket
import threading
import json
import time
import ssl

HOST = "0.0.0.0"
PORT = 5000

devices = {}
latency = {}
input_mode = False

DEVICE_KEYS = {
    "camera": "cam123",
    "monitor": "mon123",
    "light": "light123",
    "volume": "vol123",
    "notepad": "note123",
    "alarm": "alarm123"
}


def register_device(device_id, conn):
    devices[device_id] = conn
    print(f"[INFO] Device registered: {device_id}")


def remove_device(device_id):
    if device_id in devices:
        del devices[device_id]
        print(f"[INFO] Device removed: {device_id}")


def handle_client(conn, addr):
    print(f"[CONNECTED] {addr}")

    # SSL info (no client cert required)
    
    cert = conn.getpeercert()
    if cert:
        print("[SSL] Client certificate received")
    else:
        print("[SSL] No client certificate (normal)")

    device_id = None

    while True:
        try:
            data = conn.recv(1024).decode()
            if not data:
                break

            message = json.loads(data)

            if message["type"] == "register":
                device_id = message["device_id"]
                register_device(device_id, conn)

            elif message["type"] == "status":
                if not input_mode:
                    print(f"[STATUS] {message['device_id']} | {message['info']}")

            elif message["type"] == "ack":
                device_id = message["device_id"]
                print(f"\n[ACK] {device_id}: {message['message']}")

                if device_id in latency:
                    delay = time.time() - latency[device_id]
                    print(f"[LATENCY] {device_id}: {delay:.3f} sec")
                    del latency[device_id]

        except Exception as e:
            print(f"[ERROR] {e}")
            break

    if device_id:
        remove_device(device_id)

    conn.close()
    print(f"[DISCONNECTED] {addr}")


def start_server():
    # BASIC SSL (server only)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)

    # Load server certificate + key
    context.load_cert_chain(certfile="server.crt", keyfile="server.key")

    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind((HOST, PORT))
    server.listen()

    print(f"[SERVER STARTED - SSL ENABLED] {HOST}:{PORT}")

    while True:
        client_socket, addr = server.accept()

        try:
            conn = context.wrap_socket(client_socket, server_side=True)
            threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
        except ssl.SSLError as e:
            print(f"[SSL ERROR] {e}")


def send_command(device_id, command):
    if device_id not in devices:
        print("[ERROR] Device not found")
        return

    message = {
        "type": "command",
        "command": command,
        "key": DEVICE_KEYS.get(device_id)
    }

    try:
        latency[device_id] = time.time()
        devices[device_id].send(json.dumps(message).encode())
        print(f"[SENT] {command} -> {device_id}")
    except:
        print("[ERROR] Failed to send command")


def menu():
    global input_mode

    while True:
        print("\n--- MENU ---")
        print("1. List Devices")
        print("2. Send Command")
        print("3. Exit")

        choice = input("Choice: ")

        if choice == "1":
            print("Devices:", list(devices.keys()))

        elif choice == "2":
            input_mode = True
            device_id = input("Device ID: ")
            command = input("Command: ")
            input_mode = False
            send_command(device_id, command)

        elif choice == "3":
            break


if __name__ == "__main__":
    threading.Thread(target=start_server, daemon=True).start()
    menu()