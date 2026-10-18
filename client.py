import socket
import sys
import uuid
import json
from protocol import NDJSONFramer, serialize_message, ProtocolError

class CampusGearClient:
    def __init__(self, host: str, port: int):
        self.host = host
        self.port = port
        self.sock = None
        self.framer = NDJSONFramer()
        self.user_id = None
        self.role = None

    def connect(self) -> bool:
        print(f"Connecting to {self.host}:{self.port}...")
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.settimeout(5.0)
            self.sock.connect((self.host, self.port))
            
            data = self.sock.recv(4096)
            self.framer.append_bytes(data)
            msgs = self.framer.extract_messages()
            if msgs and msgs[0].get("type") == "HELLO":
                print("Connected to CampusGear Server.\n")
                return True
            else:
                print("[-] Handshake failed: Unexpected response from server.")
                return False
        except ConnectionRefusedError:
            print(f"[-] Error: Could not connect to server at {self.host}:{self.port}. Is the server running?")
            return False
        except Exception as e:
            print(f"[-] Connection failed: {e}")
            return False

    def send_request(self, req: dict) -> dict:
        req_id = f"req-{uuid.uuid4().hex[:6]}"
        req["request_id"] = req_id
        
        try:
            self.sock.sendall(serialize_message(req))
            
            while True:
                msgs = self.framer.extract_messages()
                for msg in msgs:
                    if msg.get("request_id") == req_id or msg.get("in_reply_to") == req.get("type"):
                        return msg
                
                data = self.sock.recv(4096)
                if not data:
                    return {"type": "ERROR", "code": "CONNECTION_CLOSED", "message": "Server disconnected."}
                self.framer.append_bytes(data)

        except socket.timeout:
            return {"type": "ERROR", "code": "TIMEOUT", "message": "Request timed out."}
        except Exception as e:
            return {"type": "ERROR", "code": "COMM_ERROR", "message": str(e)}

    def prompt_login(self) -> bool:
        username = input("Enter your username: ").strip()
        if not username:
            print("Username cannot be empty.")
            return False

        password = ""
        if username == "mworker":
            password = input("Enter staff password: ").strip()

        res = self.send_request({"type": "LOGIN", "user_id": username, "password": password})
        if res.get("type") == "OK":
            self.user_id = username
            self.role = res.get("role")
            print(f"\nWelcome to CampusGear Checkout System.")
            print(f"Logged in as: {self.user_id}\n")
            return True
        else:
            print(f"[-] Login failed: [{res.get('code')}] {res.get('message')}\n")
            return False

    def view_available_equipment(self):
        res = self.send_request({"type": "LIST_ITEMS"})
        if res.get("type") == "OK":
            items = res.get("items", [])
            print("\nAvailable Equipment\n")
            print(f"{'ID':<8} {'Name':<25} {'Category':<18} {'Status':<12}")
            print("-" * 65)
            for item in items:
                print(f"{item['item_id']:<8} {item['name']:<25} {item['category']:<18} {item['status']:<12}")
            print()
        else:
            print(f"[-] Error: [{res.get('code')}] {res.get('message')}\n")

    def checkout_equipment(self):
        item_id = input("Enter Equipment ID to Checkout: ").strip()
        if not item_id:
            return

        res = self.send_request({"type": "CHECKOUT", "item_id": item_id, "requested_days": 7})
        if res.get("type") == "OK":
            print(f"[+] Success! Checked out item {res['item_id']} (Loan ID: {res['loan_id']}, Due Date: {res['due_date']})\n")
        else:
            print(f"[-] Checkout Failed: [{res.get('code')}] {res.get('message')}\n")

    def return_equipment(self):
        item_id = input("Enter Equipment ID to Return: ").strip()
        if not item_id:
            return

        res = self.send_request({"type": "CHECKIN", "item_id": item_id})
        if res.get("type") == "OK":
            print(f"[+] Success! Item {res['item_id']} returned and marked AVAILABLE.\n")
        else:
            print(f"[-] Return Failed: [{res.get('code')}] {res.get('message')}\n")

    def view_my_loans(self):
        res = self.send_request({"type": "MY_LOANS"})
        if res.get("type") == "OK":
            loans = res.get("loans", [])
            print("\nMy Equipment\n")
            if not loans:
                print("You currently have no checked out equipment.\n")
            else:
                print(f"{'ID':<8} {'Name':<25} {'Loan ID':<10} {'Due Date':<12} {'Status':<12}")
                print("-" * 70)
                for l in loans:
                    print(f"{l['item_id']:<8} {l.get('name', 'Unknown'):<25} {l['loan_id']:<10} {l['due_date']:<12} {'CHECKED_OUT':<12}")
                print()
        else:
            print(f"[-] Error: [{res.get('code')}] {res.get('message')}\n")

    def view_overdue_report(self):
        res = self.send_request({"type": "OVERDUE_REPORT"})
        if res.get("type") == "OK":
            overdue = res.get("overdue", [])
            print("\nOverdue Equipment Report (Staff)")
            print(f"{'Loan ID':<10} {'Item ID':<10} {'Borrower':<15} {'Due Date':<12}")
            print("-" * 50)
            if not overdue:
                print("No items currently checked out.\n")
            else:
                for o in overdue:
                    print(f"{o['loan_id']:<10} {o['item_id']:<10} {o['user_id']:<15} {o['due_date']:<12}")
                print()
        else:
            print(f"[-] Error: [{res.get('code')}] {res.get('message')}\n")

    def display_menu(self):
        print("================================================")
        print("        CampusGear Checkout System")
        print("================================================")
        print("1. View available equipment")
        print("2. Checkout equipment")
        print("3. Return equipment")
        print("4. View my loans")
        if self.role == "STAFF":
            print("5. Overdue report (Staff)")
            print("6. Exit & Logout")
        else:
            print("5. Exit & Logout")
        print("================================================")

    def close_session(self):
        self.send_request({"type": "LOGOUT"})
        print("\nGoodbye!")
        print("Session closed gracefully.")
        print("Client connection closed.")
        if self.sock:
            self.sock.close()
        input("Press any key to continue . . . ")

    def run(self):
        if not self.prompt_login():
            if self.sock:
                self.sock.close()
            return

        while True:
            self.display_menu()
            choice = input("Select an option: ").strip()

            if choice == "1":
                self.view_available_equipment()
            elif choice == "2":
                self.checkout_equipment()
            elif choice == "3":
                self.return_equipment()
            elif choice == "4":
                self.view_my_loans()
            elif choice == "5" and self.role != "STAFF":
                self.close_session()
                break
            elif choice == "5" and self.role == "STAFF":
                self.view_overdue_report()
            elif choice == "6" and self.role == "STAFF":
                self.close_session()
                break
            else:
                print("[-] Invalid option selected. Please try again.\n")

if __name__ == "__main__":
    host = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    port = int(sys.argv[2]) if len(sys.argv) > 2 else 5050
    client = CampusGearClient(host, port)
    if client.connect():
        client.run()