import socket
import json
import threading
import time
import ssl
import cv2
import psutil
from tkinter import *

SERVER_IP = "10.20.204.55"
PORT = 5000

DEVICE_ID = input("Enter Device (camera / monitor / light): ").strip().lower()

DEVICE_KEYS = {
    "camera": "cam123",
    "monitor": "mon123",
    "light": "light123"
}

# ---------------- SSL SETUP ----------------
context = ssl.create_default_context()
context.load_verify_locations("server.crt")  

context.verify_mode = ssl.CERT_REQUIRED
context.check_hostname = False

client = context.wrap_socket(
    socket.socket(socket.AF_INET),
    server_hostname=SERVER_IP
)

client.connect((SERVER_IP, PORT))
print(f"[SECURE CONNECTED] {DEVICE_ID}")

# ---------------- SEND FUNCTION ----------------
def send_data(data):
    try:
        client.send(json.dumps(data).encode())
    except:
        print("[ERROR] Failed to send data")

# ---------------- CAMERA ----------------
def camera_command(cmd):
    if cmd == "CAPTURE_IMAGE":
        cap = cv2.VideoCapture(0)
        ret, frame = cap.read()
        if ret:
            cv2.imwrite("capture.jpg", frame)
            cap.release()
            return "Image captured"
        return "Camera capture failed"
    return "Invalid command"

# ---------------- MONITOR ----------------
def monitor_command(cmd):
    if cmd == "GET_STATUS":
        return f"CPU {psutil.cpu_percent()}%, RAM {psutil.virtual_memory().percent}%"
    return "Invalid command"

# ---------------- LIGHT ----------------
light_state = "OFF"

def start_light():
    global root, label
    root = Tk()
    root.title("Light")
    root.geometry("200x150")

    label = Label(root, text="OFF", font=("Arial", 20))
    label.pack(expand=True)

    update_light()
    root.mainloop()

def update_light():
    if light_state == "ON":
        root.configure(bg="yellow")
        label.config(text="ON", bg="yellow")
    else:
        root.configure(bg="black")
        label.config(text="OFF", bg="black", fg="white")

def light_command(cmd):
    global light_state
    if cmd == "TURN_ON_LIGHT":
        light_state = "ON"
        update_light()
        return "Light ON"
    elif cmd == "TURN_OFF_LIGHT":
        light_state = "OFF"
        update_light()
        return "Light OFF"
    return "Invalid command"

# ---------------- COMMAND ROUTER ----------------
def execute(cmd):
    if DEVICE_ID == "camera":
        return camera_command(cmd)
    elif DEVICE_ID == "monitor":
        return monitor_command(cmd)
    elif DEVICE_ID == "light":
        return light_command(cmd)
    return "Unknown device"

# ---------------- RECEIVE THREAD ----------------
def receive():
    while True:
        try:
            raw = client.recv(1024)
            if not raw:
                print("[DISCONNECTED]")
                break

            data = json.loads(raw.decode())

            if data["type"] == "command":
                if data.get("key") != DEVICE_KEYS.get(DEVICE_ID):
                    print("[SECURITY] Rejected command")
                    continue

                result = execute(data["command"])

                send_data({
                    "type": "ack",
                    "device_id": DEVICE_ID,
                    "message": result
                })

        except Exception as e:
            print("[ERROR RECEIVE]", e)
            break

# ---------------- STATUS THREAD ----------------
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
            print("[STATUS STOPPED]")
            break

# ---------------- START ----------------
send_data({
    "type": "register",
    "device_id": DEVICE_ID
})

receive_thread = threading.Thread(target=receive, daemon=False)
status_thread = threading.Thread(target=status, daemon=False)

receive_thread.start()
status_thread.start()

if DEVICE_ID == "light":
    start_light()
else:
    receive_thread.join()
    status_thread.join()