import serial
import time

PORT = "COM21"        # your board's port
BAUD = 115200
FILE = r"D:\Users\Rishab\Downloads\try.gcode"

ser = serial.Serial(PORT, BAUD, timeout=1)
time.sleep(2)  # wait for board reset

def wait_for_ok():
    """Read lines until we get 'OK' from the firmware."""
    while True:
        resp = ser.readline().decode(errors="ignore").strip()
        if resp:
            print("Board:", resp)
        if resp.upper().startswith("OK"):
            break

with open(FILE) as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        ser.write((line + "\n").encode())
        print("Sent:", line)
        wait_for_ok()   # <-- don’t send next line until firmware confirms

ser.close()