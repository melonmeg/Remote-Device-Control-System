import socket
import json
import threading
import time
import ssl
import os
import subprocess
import winsound
from tkinter import *

SERVER_IP = "10.20.204.55"
PORT = 5000

DEVICE_ID = input("Enter Device (volume / notepad / alarm): ")

DEVICE_KEYS = {
    "volume": "vol123",
    "notepad": "note123",
    "alarm": "alarm123"
}

#  SECURE SSL CONFIG
context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)

# Load trusted server certificate (or CA)
context.load_verify_locations("server.crt")   # make sure this file exists

context.verify_mode = ssl.CERT_REQUIRED
context.check_hostname = True

# Create socket
client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
secure_client = context.wrap_socket(client, server_hostname=SERVER_IP)

# Connect
secure_client.connect((SERVER_IP, PORT))

print(f"[SECURE CONNECTED] {DEVICE_ID}")


def send_data(data):
    try:
        secure_client.send(json.dumps(data).encode())
    except:
        print("[ERROR] Failed to send data")


def volume_command(cmd):
    if cmd == "INCREASE_VOLUME":
        os.system("nircmd.exe mutesysvolume 0")
        os.system("nircmd.exe changesysvolume 10000")
        return "Volume Increased"

    elif cmd == "DECREASE_VOLUME":
        os.system("nircmd.exe changesysvolume -10000")
        return "Volume Decreased"

    return "Invalid"


def notepad_command(cmd):
    if cmd == "OPEN_NOTEPAD":
        subprocess.Popen("notepad.exe")
        return "Notepad Opened"

    elif cmd == "CLOSE_NOTEPAD":
        os.system("taskkill /f /im notepad.exe")
        return "Notepad Closed"

    return "Invalid"


alarm_state = "OFF"


def start_alarm():
    global root, label
    root = Tk()
    root.title("Alarm")
    root.geometry("200x150")

    label = Label(root, text="OFF", font=("Arial", 20))
    label.pack(expand=True)

    update_alarm()
    root.mainloop()


def update_alarm():
    if alarm_state == "ON":
        root.configure(bg="red")
        label.config(text="ALARM!", bg="red")
        winsound.PlaySound("SystemExclamation", winsound.SND_ASYNC | winsound.SND_LOOP)
    else:
        root.configure(bg="white")
        label.config(text="OFF")
        winsound.PlaySound(None, winsound.SND_PURGE)


def alarm_command(cmd):
    global alarm_state

    if cmd == "ACTIVATE_ALARM":
        alarm_state = "ON"
        update_alarm()
        return "Alarm ON"

    elif cmd == "DEACTIVATE_ALARM":
        alarm_state = "OFF"
        update_alarm()
        return "Alarm OFF"

    return "Invalid"


def execute(cmd):
    if DEVICE_ID == "volume":
        return volume_command(cmd)
    elif DEVICE_ID == "notepad":
        return notepad_command(cmd)
    elif DEVICE_ID == "alarm":
        return alarm_command(cmd)


def receive():
    while True:
        try:
            data = secure_client.recv(1024)
            if not data:
                print("[DISCONNECTED]")
                break

            message = json.loads(data.decode())

            if message["type"] == "command":
                if message.get("key") != DEVICE_KEYS[DEVICE_ID]:
                    print("[SECURITY] Rejected")
                    continue

                result = execute(message["command"])

                send_data({
                    "type": "ack",
                    "device_id": DEVICE_ID,
                    "message": result
                })

        except Exception as e:
            print(f"[ERROR] {e}")
            break


def status():
    while True:
        try:
            send_data({
                "type": "status",
                "device_id": DEVICE_ID,
                "info": "active"
            })
            time.sleep(5)
        except:
            break


# Register device
send_data({
    "type": "register",
    "device_id": DEVICE_ID
})

# Start threads
receive_thread = threading.Thread(target=receive, daemon=False)
status_thread = threading.Thread(target=status, daemon=False)

receive_thread.start()
status_thread.start()

if DEVICE_ID == "light":
    start_light()
else:
    receive_thread.join()
    status_thread.join()