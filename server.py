import socket
import sys
import os
import re
import logging
from typing import Dict, Any, Tuple

from protocol import NDJSONFramer, serialize_message, build_ok_response, build_error_response, ProtocolError

# Pre-seeded staff credentials
STAFF_ACCOUNTS = {
    "mworker": "staffpassword"
}

# Pre-seeded inventory with numerical IDs (101, 102, 103, 104, 105)
INVENTORY_DB = {
    "101": {"name": "Dell Laptop", "category": "Laptop", "status": "AVAILABLE", "holder": None},
    "102": {"name": "Raspberry Pi Kit", "category": "Electronics", "status": "AVAILABLE", "holder": None},
    "103": {"name": "Arduino Uno", "category": "Electronics", "status": "AVAILABLE", "holder": None},
    "104": {"name": "USB Microphone", "category": "Audio", "status": "AVAILABLE", "holder": None},
    "105": {"name": "DSLR Camera", "category": "Camera", "status": "AVAILABLE", "holder": None}
}

LOANS_DB = {}
LOAN_COUNTER = 1000

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s  %(message)s',
        handlers=[
            logging.FileHandler("server.log", mode='a'),
            logging.StreamHandler(sys.stdout)
        ]
    )

def is_valid_username(username: str) -> bool:
    """Validates username criteria (3-20 chars: letters, numbers, underscores, hyphens)."""
    if not username or len(username) < 3 or len(username) > 20:
        return False
    return bool(re.match(r'^[a-zA-Z0-9_-]+$', username))

class CampusGearServer:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.server_sock = None

    def start(self):
        setup_logging()
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind((self.host, self.port))
        self.server_sock.listen(1)
        logging.info(f"Server listening on {self.host}:{self.port}")

        try:
            while True:
                client_sock, addr = self.server_sock.accept()
                logging.info(f"Client connected from {addr[0]}:{addr[1]}")
                self.handle_client(client_sock, addr)
        except KeyboardInterrupt:
            logging.info("Server shutdown requested by user.")
        finally:
            if self.server_sock:
                self.server_sock.close()
            logging.info("Server shutdown complete.")

    def handle_client(self, client_sock: socket.socket, addr: Tuple[str, int]):
        framer = NDJSONFramer()
        session_state = {
            "session_id": "s-8841",
            "authenticated": False,
            "user_id": None,
            "role": None
        }

        # Step 1: Send HELLO Handshake immediately
        hello_msg = {
            "type": "HELLO",
            "session_id": session_state["session_id"],
            "protocol_version": "1.0"
        }
        client_sock.sendall(serialize_message(hello_msg))

        while True:
            try:
                data = client_sock.recv(4096)
                if not data:
                    logging.info(f"Client {addr[0]}:{addr[1]} disconnected cleanly.")
                    break

                framer.append_bytes(data)
                messages = framer.extract_messages()

                for msg in messages:
                    response_bytes = self.process_request(msg, session_state, addr)
                    if response_bytes:
                        client_sock.sendall(response_bytes)

            except ProtocolError as pe:
                logging.warning(f"Protocol error from {addr[0]}:{addr[1]}: {pe.code} - {pe.message}")
                err_res = build_error_response(None, None, pe.code, pe.message)
                client_sock.sendall(serialize_message(err_res))
            except ConnectionResetError:
                logging.warning(f"Client {addr[0]}:{addr[1]} disconnected abruptly.")
                break
            except Exception as e:
                logging.error(f"Unexpected error handling client: {e}")
                err_res = build_error_response(None, None, "BAD_REQUEST", f"Internal error: {str(e)}")
                client_sock.sendall(serialize_message(err_res))
                break

        client_sock.close()

    def process_request(self, msg: Dict[str, Any], session: Dict[str, Any], addr: Tuple[str, int]) -> bytes:
        global LOAN_COUNTER
        cmd_type = msg.get("type")
        req_id = msg.get("request_id")

        if not cmd_type:
            return serialize_message(build_error_response(req_id, None, "MISSING_FIELD", "Missing required 'type' field."))

        if cmd_type != "HELLO" and not req_id and cmd_type != "LOGOUT":
            return serialize_message(build_error_response(None, cmd_type, "MISSING_FIELD", "Missing required 'request_id' field."))

        if not session["authenticated"] and cmd_type not in ["LOGIN", "LOGOUT"]:
            return serialize_message(build_error_response(req_id, cmd_type, "NOT_LOGGED_IN", "Please log in first."))

        if cmd_type == "LOGIN":
            user_id = msg.get("user_id", "").strip()
            password = msg.get("password", "").strip()

            if not is_valid_username(user_id):
                return serialize_message(build_error_response(req_id, "LOGIN", "INVALID_FIELD", "Username must be 3-20 alphanumeric characters."))

            # Staff validation check
            if user_id in STAFF_ACCOUNTS:
                if password != STAFF_ACCOUNTS[user_id]:
                    return serialize_message(build_error_response(req_id, "LOGIN", "INVALID_CREDENTIALS", "Incorrect staff password."))
                session["role"] = "STAFF"
            else:
                session["role"] = "STUDENT"

            session["authenticated"] = True
            session["user_id"] = user_id

            logging.info(f"User '{user_id}' logged in successfully as {session['role']}.")
            return serialize_message(build_ok_response(req_id, "LOGIN", {"role": session["role"], "user_id": user_id}))

        elif cmd_type == "LIST_ITEMS":
            # Returns all items with their current status
            all_items = [
                {"item_id": item_id, **info}
                for item_id, info in INVENTORY_DB.items()
            ]
            logging.info(f"{session['user_id']} viewed equipment catalog (Count: {len(all_items)}).")
            return serialize_message(build_ok_response(req_id, "LIST_ITEMS", {"items": all_items}))

        elif cmd_type == "CHECKOUT":
            item_id = str(msg.get("item_id", "")).strip()
            req_days = msg.get("requested_days", 7)

            if not item_id:
                return serialize_message(build_error_response(req_id, "CHECKOUT", "MISSING_FIELD", "CHECKOUT requires an item_id."))

            if item_id not in INVENTORY_DB:
                return serialize_message(build_error_response(req_id, "CHECKOUT", "ITEM_NOT_FOUND", f"Item ID {item_id} does not exist."))

            item = INVENTORY_DB[item_id]
            if item["status"] != "AVAILABLE":
                return serialize_message(build_error_response(req_id, "CHECKOUT", "ITEM_NOT_AVAILABLE", f"Item {item_id} is currently {item['status']}."))

            LOAN_COUNTER += 1
            loan_id = f"L-{LOAN_COUNTER}"
            due_date = "2026-10-24"
            
            item["status"] = "CHECKED_OUT"
            item["holder"] = session["user_id"]
            
            LOANS_DB[loan_id] = {
                "loan_id": loan_id,
                "item_id": item_id,
                "user_id": session["user_id"],
                "due_date": due_date,
                "returned_at": None
            }

            logging.info(f"{session['user_id']} checked out item {item_id} (Loan: {loan_id}).")
            return serialize_message(build_ok_response(req_id, "CHECKOUT", {"loan_id": loan_id, "item_id": item_id, "due_date": due_date}))

        elif cmd_type == "CHECKIN":
            item_id = str(msg.get("item_id", "")).strip()
            if not item_id:
                return serialize_message(build_error_response(req_id, "CHECKIN", "MISSING_FIELD", "CHECKIN requires an item_id."))

            if item_id not in INVENTORY_DB:
                return serialize_message(build_error_response(req_id, "CHECKIN", "ITEM_NOT_FOUND", f"Item ID {item_id} does not exist."))

            item = INVENTORY_DB[item_id]
            if item["holder"] != session["user_id"]:
                return serialize_message(build_error_response(req_id, "CHECKIN", "NOT_HOLDER", f"You do not currently hold item {item_id}."))

            item["status"] = "AVAILABLE"
            item["holder"] = None
            
            for loan in LOANS_DB.values():
                if loan["item_id"] == item_id and loan["returned_at"] is None:
                    loan["returned_at"] = "2026-10-17T22:00:00Z"

            logging.info(f"{session['user_id']} returned item {item_id}.")
            return serialize_message(build_ok_response(req_id, "CHECKIN", {"item_id": item_id, "status": "AVAILABLE"}))

        elif cmd_type == "MY_LOANS":
            user_loans = [
                {
                    "loan_id": l["loan_id"],
                    "item_id": l["item_id"],
                    "name": INVENTORY_DB.get(l["item_id"], {}).get("name", "Unknown Item"),
                    "due_date": l["due_date"]
                }
                for l in LOANS_DB.values() if l["user_id"] == session["user_id"] and l["returned_at"] is None
            ]
            logging.info(f"{session['user_id']} checked active loans (Count: {len(user_loans)}).")
            return serialize_message(build_ok_response(req_id, "MY_LOANS", {"loans": user_loans}))

        elif cmd_type == "OVERDUE_REPORT":
            if session["role"] != "STAFF":
                return serialize_message(build_error_response(req_id, "OVERDUE_REPORT", "PERMISSION_DENIED", "STAFF role required."))

            overdue_list = [
                {"loan_id": l["loan_id"], "item_id": l["item_id"], "user_id": l["user_id"], "due_date": l["due_date"]}
                for l in LOANS_DB.values() if l["returned_at"] is None
            ]
            logging.info(f"Staff '{session['user_id']}' generated overdue report.")
            return serialize_message(build_ok_response(req_id, "OVERDUE_REPORT", {"overdue": overdue_list}))

        elif cmd_type == "LOGOUT":
            logging.info(f"User '{session['user_id']}' logged out.")
            session["authenticated"] = False
            return serialize_message(build_ok_response(req_id, "LOGOUT"))

        else:
            return serialize_message(build_error_response(req_id, cmd_type, "UNKNOWN_COMMAND", f"Command '{cmd_type}' unrecognized."))

if __name__ == "__main__":
    host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 5050
    server = CampusGearServer(host, port)
    server.start()