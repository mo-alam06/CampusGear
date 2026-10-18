Application-Layer Protocol Specification (CGP v1.0) — Phase 2
1. Overview & Protocol Architecture
Protocol Name: CampusGear Protocol (CGP)
Protocol Version: 1.0
Transport Layer: TCP
Framing Strategy: Newline-Delimited JSON (NDJSON). Every request and response is a single-line UTF-8-encoded JSON object terminated by exactly one newline byte (\n).
Maximum Message Line Size: 8,192 bytes (8 KB).
Asynchronous Response Matching: All client requests carry a mandatory "request_id": "<string>" field. Every server response echoes "request_id": "<string>" alongside "in_reply_to": "<COMMAND>" to ensure unambiguous request-response pairing.

2. Session State Machine
CONNECTED: Established immediately after the TCP three-way handshake. The server automatically transmits an unsolicited HELLO handshake. Only LOGIN is accepted in this state.
AUTHENTICATED: Entered after a successful LOGIN. Commands are accepted subject to role privileges (STUDENT or STAFF).
CLOSED: Entered after LOGOUT or socket termination. Connection resources are released. Active loans remain recorded server-side; equipment is not automatically checked in.

3. Data Types & Item Conventions
Item IDs: Numerical strings starting at 101, such as "101", "102", "103", "104", and "105".
User IDs: Flexible string formats containing 3–20 alphanumeric characters, underscores, or hyphens.
Loan IDs: Server-generated unique identifiers prefixed with L-, such as "L-1001" and "L-1002".

4. Message Schemas & Examples


4.1 HELLO (Server-Initiated Handshake)
Sender: Server → Client
Description: Sent automatically upon connection acceptance, before the server reads client input.
Payload Example:

{"type":"HELLO","session_id":"s-8841","protocol_version":"1.0"}


4.2 LOGIN
Sender: Client → Server
Required Fields:
type (string, value: "LOGIN")
request_id (string)
user_id (string)
password (string)
Rules:

General student usernames require no pre-set password.
The fixed staff account mworker requires the password "staffpassword".
Request Example:


{"type":"LOGIN","request_id":"req-101","user_id":"malek","password":""}
Success Response Example:


{"type":"OK","request_id":"req-101","in_reply_to":"LOGIN","role":"STUDENT","user_id":"malek"}
Error Response Example:


{"type":"ERROR","request_id":"req-101","in_reply_to":"LOGIN","code":"INVALID_CREDENTIALS","message":"Incorrect staff password."}


4.3 LIST_ITEMS (Equipment Catalog)
Sender: Client → Server
Required Fields:
type (string, value: "LIST_ITEMS")
request_id (string)
Request Example:


{"type":"LIST_ITEMS","request_id":"req-102"}
Success Response Example:


{"type":"OK","request_id":"req-102","in_reply_to":"LIST_ITEMS","items":[{"item_id":"101","name":"Dell Laptop","category":"Laptop","status":"AVAILABLE"},{"item_id":"105","name":"DSLR Camera","category":"Camera","status":"CHECKED_OUT"}]}


4.4 CHECKOUT (Borrow Equipment)
Sender: Client → Server
Required Fields:
type (string, value: "CHECKOUT")
request_id (string)
item_id (string)
Optional Fields:
requested_days (integer, default: 7, valid range: 1–30)
Request Example:


{"type":"CHECKOUT","request_id":"req-103","item_id":"101","requested_days":7}
Success Response Example:


{"type":"OK","request_id":"req-103","in_reply_to":"CHECKOUT","loan_id":"L-1001","item_id":"101","due_date":"2026-10-24"}


4.5 CHECKIN (Return Equipment)
Sender: Client → Server
Required Fields:
type (string, value: "CHECKIN")
request_id (string)
item_id (string)
Rules:

The requesting user_id must match the current holder of the active loan.
Request Example:


{"type":"CHECKIN","request_id":"req-104","item_id":"101"}
Success Response Example:


{"type":"OK","request_id":"req-104","in_reply_to":"CHECKIN","item_id":"101","status":"AVAILABLE"}


4.6 MY_LOANS (View Personal Loans)
Sender: Client → Server
Required Fields:
type (string, value: "MY_LOANS")
request_id (string)
Request Example:


{"type":"MY_LOANS","request_id":"req-105"}
Success Response Example:


{"type":"OK","request_id":"req-105","in_reply_to":"MY_LOANS","loans":[{"loan_id":"L-1001","item_id":"101","name":"Dell Laptop","due_date":"2026-10-24"}]}


4.7 OVERDUE_REPORT (Staff Role Only)
Sender: Client → Server
Required Fields:
type (string, value: "OVERDUE_REPORT")
request_id (string)
Request Example:


{"type":"OVERDUE_REPORT","request_id":"req-106"}
Success Response Example:


{"type":"OK","request_id":"req-106","in_reply_to":"OVERDUE_REPORT","overdue":[{"loan_id":"L-1001","item_id":"101","user_id":"malek","due_date":"2026-10-24"}]}


4.8 LOGOUT
Sender: Client → Server
Required Fields:
type (string, value: "LOGOUT")
request_id (string)
Request Example:


{"type":"LOGOUT","request_id":"req-107"}
Success Response Example:


{"type":"OK","request_id":"req-107","in_reply_to":"LOGOUT"}


5. Error Code Reference Table

Error Code	           Description / Trigger Condition
BAD_REQUEST	           Incoming message line could not be parsed as valid JSON.
UNKNOWN_COMMAND	           The type field value is unrecognized by the server.
MISSING_FIELD	           A mandatory field was omitted from the request object.
INVALID_FIELD	           A field value is outside allowable domain bounds or format, such as username criteria.
MESSAGE_TOO_LARGE	   Incoming line size exceeded the maximum limit of 8,192 bytes.
NOT_LOGGED_IN	           A command was attempted before completing a successful LOGIN.
INVALID_CREDENTIALS	   An incorrect password was provided for the staff account mworker.
ITEM_NOT_FOUND	           The referenced item_id does not exist in the inventory catalog.
ITEM_NOT_AVAILABLE	   The referenced item is currently CHECKED_OUT or UNAVAILABLE.
NOT_HOLDER	           Check-in was attempted by a user who does not hold the active loan.
PERMISSION_DENIED	   Command execution requires STAFF role privileges.


6. Protocol Implementation Notes
All messages must be encoded as UTF-8.
Each request and response must occupy exactly one line and end with a newline byte (\n).
The maximum message line size is 8,192 bytes.
Every client request must include a unique request_id.
Every response to a client request must include the corresponding request_id and the command name in in_reply_to.
The server must send the HELLO message immediately after accepting a new connection.
The server must enforce session state and role-based permissions before executing commands.
Equipment availability and active loan records must remain consistent after successful checkout and check-in operations.
Logging out or disconnecting must not automatically return equipment associated with active loans.