#!/usr/bin/env python3
"""
Improved RPC client with:
- Help menu
- List of available methods
- Usage examples
- Interactive prompt

Commands inside interactive mode:
    help      -> show methods and usage
    exit      -> quit
    quit      -> quit
"""

import socket
import struct
import json
import argparse

HOST = "127.0.0.1"
PORT = 5000

AVAILABLE_METHODS = {
    "add": "add <a> <b>                     → adds two numbers",
    "subtract": "subtract <a> <b>            → subtracts b from a",
    "multiply": "multiply <a> <b>            → multiplies two numbers",
    "divide": "divide <a> <b>                → divides a by b",
    "car_import_tax": "car_import_tax <value> <rate_percent> → computes import tax"
}

def print_help():
    print("\n=== Available RPC Methods ===")
    for m, desc in AVAILABLE_METHODS.items():
        print("  ", desc)
    print("\nExamples:")
    print("   add 5 7")
    print("   subtract 10 4")
    print("   multiply 3 12")
    print("   divide 12 3")
    print("   car_import_tax 20000 25")
    print("\nCommands:")
    print("   help     → show this help menu")
    print("   exit     → quit the client")
    print("   quit     → quit the client\n")

# ---------------------------------------------------------------------

def recv_msg(conn):
    raw_len = conn.recv(4)
    if not raw_len:
        return None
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

def call_rpc(method, args, req_id=1, host=HOST, port=PORT):
    req = {"id": req_id, "method": method, "args": args}
    with socket.create_connection((host, port), timeout=5) as sock:
        send_msg(sock, json.dumps(req))
        raw = recv_msg(sock)
        if raw is None:
            raise RuntimeError("no response from server")
        resp = json.loads(raw)
        return resp

# ---------------------------------------------------------------------

def interactive():
    print("\n===============================")
    print("  Simple RPC Client Interface")
    print("===============================")
    print_help()

    req_id = 1
    while True:
        try:
            line = input("rpc> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nBye")
            break

        if line in ("exit", "quit"):
            print("Goodbye.")
            break

        if line == "" or line.isspace():
            continue

        if line == "help":
            print_help()
            continue

        parts = line.split()
        method = parts[0]
        args = []

        # Convert tokens to numbers where possible
        for token in parts[1:]:
            try:
                if "." in token:
                    args.append(float(token))
                else:
                    args.append(int(token))
            except ValueError:
                args.append(token)

        try:
            resp = call_rpc(method, args, req_id=req_id)
            req_id += 1

            if resp.get("error"):
                print("ERROR:", resp["error"])
            else:
                print("RESULT:", resp["result"])
        except Exception as e:
            print("Call failed:", e)

# ---------------------------------------------------------------------

def parse_cli_and_call():
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", type=str, help="RPC method to call")
    parser.add_argument("--args", nargs="*", help="Arguments for the method", default=[])
    parser.add_argument("--host", type=str, default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()

    if args.method:
        # Convert arguments
        parsed_args = []
        for t in args.args:
            try:
                if "." in t:
                    parsed_args.append(float(t))
                else:
                    parsed_args.append(int(t))
            except ValueError:
                parsed_args.append(t)

        resp = call_rpc(args.method, parsed_args, req_id=1, host=args.host, port=args.port)

        if resp.get("error"):
            print("ERROR:", resp["error"])
        else:
            print("RESULT:", resp["result"])
    else:
        interactive()

if __name__ == "__main__":
    parse_cli_and_call()
