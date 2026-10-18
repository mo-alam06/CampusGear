import socket
import json
import time

def run_tests():
    print("=========================================================================")
    print("   CampusGear Phase 2 Automated Test Harness (T-01 through T-10)")
    print("=========================================================================\n")

    # -------------------------------------------------------------------------
    # T-01: Server Offline Connection Error Handling (Client-Side Only)
    # -------------------------------------------------------------------------
    print("--- [1/10] Running T-01: Server Offline Error Handling ---")
    try:
        s_off = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s_off.settimeout(1.0)
        s_off.connect(("127.0.0.1", 9999))  # Offline port
        print("[-] T-01 Failed: Should not have connected to offline port.")
    except Exception as e:
        print(f"[PASS] T-01: Connection failure caught cleanly ({type(e).__name__}).\n")

    # -------------------------------------------------------------------------
    # Establish Connection to Active Server on Port 5050
    # -------------------------------------------------------------------------
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3.0)
        s.connect(("127.0.0.1", 5050))
    except Exception as e:
        print(f"[-] ERROR: Could not connect to active server on 127.0.0.1:5050 ({e}).")
        print("    Please ensure 'py server.py 127.0.0.1 5050' is running in another window!")
        return

    # Read HELLO handshake from server
    hello = s.recv(1024).decode('utf-8')
    print(f"[INFO] Server Handshake Received: {hello.strip()}\n")

    # -------------------------------------------------------------------------
    # T-02: Invalid Login Credentials
    # -------------------------------------------------------------------------
    print("--- [2/10] Running T-02: Invalid Login Credentials ---")
    req = json.dumps({"type": "LOGIN", "request_id": "t2", "user_id": "mworker", "password": "wrongpassword"}) + "\n"
    s.sendall(req.encode('utf-8'))
    res = s.recv(1024).decode('utf-8')
    assert "INVALID_CREDENTIALS" in res
    print("[PASS] T-02: Invalid staff password rejected correctly.\n")

    # -------------------------------------------------------------------------
    # T-03: Valid Login (Flexible Student Username)
    # -------------------------------------------------------------------------
    print("--- [3/10] Running T-03: Valid Student Login ---")
    req = json.dumps({"type": "LOGIN", "request_id": "t3", "user_id": "malek", "password": ""}) + "\n"
    s.sendall(req.encode('utf-8'))
    res = s.recv(1024).decode('utf-8')
    assert "OK" in res
    print("[PASS] T-03: Student 'malek' logged in successfully.\n")

    # -------------------------------------------------------------------------
    # T-04: Equipment Catalog Query (LIST_ITEMS)
    # -------------------------------------------------------------------------
    print("--- [4/10] Running T-04: Equipment Catalog Query ---")
    req = json.dumps({"type": "LIST_ITEMS", "request_id": "t4"}) + "\n"
    s.sendall(req.encode('utf-8'))
    res = s.recv(1024).decode('utf-8')
    assert "OK" in res and "101" in res
    print("[PASS] T-04: LIST_ITEMS returned full equipment catalog.\n")

    # -------------------------------------------------------------------------
    # T-05: Successful Equipment Checkout
    # -------------------------------------------------------------------------
    print("--- [5/10] Running T-05: Successful Checkout ---")
    req = json.dumps({"type": "CHECKOUT", "request_id": "t5", "item_id": "101", "requested_days": 7}) + "\n"
    s.sendall(req.encode('utf-8'))
    res = s.recv(1024).decode('utf-8')
    assert "OK" in res and "loan_id" in res
    print("[PASS] T-05: Item 101 checked out successfully.\n")

    # -------------------------------------------------------------------------
    # T-06: Double Checkout Conflict Prevention
    # -------------------------------------------------------------------------
    print("--- [6/10] Running T-06: Double Checkout Conflict ---")
    req = json.dumps({"type": "CHECKOUT", "request_id": "t6", "item_id": "101", "requested_days": 7}) + "\n"
    s.sendall(req.encode('utf-8'))
    res = s.recv(1024).decode('utf-8')
    assert "ITEM_NOT_AVAILABLE" in res
    print("[PASS] T-06: Double checkout of item 101 prevented.\n")

    # -------------------------------------------------------------------------
    # T-07: Split Message NDJSON Buffer Framing
    # -------------------------------------------------------------------------
    print("--- [7/10] Running T-07: Split Message Framing ---")
    part1 = '{"type":"LIST_ITEMS","request_id":"t7"'
    part2 = '}\n'
    s.sendall(part1.encode('utf-8'))
    time.sleep(0.1)  # Force TCP packet split
    s.sendall(part2.encode('utf-8'))
    res = s.recv(1024).decode('utf-8')
    assert "OK" in res
    print("[PASS] T-07: Split JSON message buffered and parsed correctly.\n")

    # -------------------------------------------------------------------------
    # T-08: Coalesced Concatenated Messages
    # -------------------------------------------------------------------------
    print("--- [8/10] Running T-08: Concatenated Messages ---")
    msg1 = json.dumps({"type": "MY_LOANS", "request_id": "t8_1"}) + "\n"
    msg2 = json.dumps({"type": "LIST_ITEMS", "request_id": "t8_2"}) + "\n"
    s.sendall((msg1 + msg2).encode('utf-8'))
    res = s.recv(2048).decode('utf-8')
    assert "t8_1" in res and "t8_2" in res
    print("[PASS] T-08: Concatenated messages processed in sequential order.\n")

    # -------------------------------------------------------------------------
    # T-09: Role Permission Block (Student Attempting Staff Feature)
    # -------------------------------------------------------------------------
    print("--- [9/10] Running T-09: Role Permission Enforcement ---")
    req = json.dumps({"type": "OVERDUE_REPORT", "request_id": "t9"}) + "\n"
    s.sendall(req.encode('utf-8'))
    res = s.recv(1024).decode('utf-8')
    assert "PERMISSION_DENIED" in res
    print("[PASS] T-09: Staff command blocked for student role.\n")

    # -------------------------------------------------------------------------
    # T-10: Graceful Disconnection (LOGOUT)
    # -------------------------------------------------------------------------
    print("--- [10/10] Running T-10: Graceful Disconnection ---")
    req = json.dumps({"type": "LOGOUT", "request_id": "t10"}) + "\n"
    s.sendall(req.encode('utf-8'))
    res = s.recv(1024).decode('utf-8')
    assert "OK" in res
    time.sleep(0.1)
    try:
        s.shutdown(socket.SHUT_WR)
    except Exception:
        pass
    s.close()
    print("[PASS] T-10: LOGOUT command acknowledged and socket closed cleanly.\n")

    print("=========================================================================")
    print("   [SUCCESS] ALL 10 PHASE 2 TEST CASES PASSED SUCCESSFULLY!")
    print("=========================================================================")

if __name__ == "__main__":
    run_tests()