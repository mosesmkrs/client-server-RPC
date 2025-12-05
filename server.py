import socket
import threading
import struct
import json
import traceback

HOST = "127.0.0.1"
PORT = 5000

# --- Helper: length-prefixed JSON framing ---
def recv_msg(conn):
    # Read 4-byte big-endian length prefix
    raw_len = b""
    while len(raw_len) < 4:
        chunk = conn.recv(4 - len(raw_len))
        if not chunk:
            return None
        raw_len += chunk
    msg_len = struct.unpack(">I", raw_len)[0]
    data = b""
    while len(data) < msg_len:
        chunk = conn.recv(msg_len - len(data))
        if not chunk:
            return None
        data += chunk
    return data.decode("utf-8")

def send_msg(conn, msg_str):
    data = msg_str.encode("utf-8")
    prefix = struct.pack(">I", len(data))
    conn.sendall(prefix + data)

# --- Application methods ---
def add(a, b):
    return a + b

def subtract(a, b):
    return a - b

def multiply(a, b):
    return a * b

def divide(a, b):
    if b == 0:
        raise ValueError("division by zero")
    return a / b

def car_import_tax(value, rate_percent):
    """
    Example: compute car import tax: tax = value * rate_percent / 100
    """
    return value * (rate_percent / 100.0)

METHODS = {
    "add": add,
    "subtract": subtract,
    "multiply": multiply,
    "divide": divide,
    "car_import_tax": car_import_tax,
}

# --- RPC dispatcher ---
def handle_request(req_json):
    # Expecting a dict with keys: id, method, args
    if not isinstance(req_json, dict):
        return {"id": None, "result": None, "error": "invalid request format"}

    req_id = req_json.get("id")
    method = req_json.get("method")
    args = req_json.get("args", [])

    if method not in METHODS:
        return {"id": req_id, "result": None, "error": f"unknown method '{method}'"}

    func = METHODS[method]
    try:
        # Ensure args is a list or tuple
        if not isinstance(args, (list, tuple)):
            raise TypeError("args must be a list")
        result = func(*args)
        return {"id": req_id, "result": result, "error": None}
    except Exception as e:
        tb = traceback.format_exc()
        # Return the exception message (and short trace for debugging)
        return {"id": req_id, "result": None, "error": str(e) + "\n" + tb.splitlines()[-1]}

# --- Client connection handler ---
def client_thread(conn, addr):
    print(f"[+] Connected: {addr}")
    try:
        while True:
            raw = recv_msg(conn)
            if raw is None:
                print(f"[-] Connection closed by {addr}")
                break
            try:
                req = json.loads(raw)
            except json.JSONDecodeError:
                resp = {"id": None, "result": None, "error": "invalid json"}
                send_msg(conn, json.dumps(resp))
                continue

            resp = handle_request(req)
            send_msg(conn, json.dumps(resp))
    except Exception as e:
        print(f"[!] Exception handling client {addr}: {e}")
    finally:
        conn.close()
        print(f"[ ] Disconnected: {addr}")

def start_server(host=HOST, port=PORT):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((host, port))
    sock.listen(5)
    print(f"RPC server listening on {host}:{port}")
    try:
        while True:
            conn, addr = sock.accept()
            t = threading.Thread(target=client_thread, args=(conn, addr), daemon=True)
            t.start()
    except KeyboardInterrupt:
        print("\nShutting down server...")
    finally:
        sock.close()

if __name__ == "__main__":
    start_server()
