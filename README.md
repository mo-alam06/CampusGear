CampusGear — Phase 2

OVERVIEW

CampusGear is a TCP client-server equipment checkout application.
It uses Python sockets and newline-delimited JSON (NDJSON).

Requirements

Python 3.10 or newer

No external dependencies

FILES

protocol.py: NDJSON framing and JSON serialization

server.py: TCP server, authentication, inventory and loan operations

client.py: interactive terminal client

test_harness.py: protocol and application test suite

server.bat: Windows batch launcher script for the server

client.bat: Windows batch launcher script for the client

server.log: server activity log, generated at runtime

Updated_Protocol_Spec.md: updated CGP v1.0 protocol specification

Design_Change_Summary.md: architectural and design change summary

Test_Report.md: Phase 2 test execution report


START THE SERVER

Double-click server.bat or open a terminal in this directory:

py server.py 127.0.0.1 5050


START THE CLIENT

Double-click client.bat or open a second terminal in the same directory:

python client.py 127.0.0.1 5050


Demonstration accounts

Student:

User ID: Any valid username (e.g., malek, jsmith)

Password: Not required for student accounts

Staff:

User ID: mworker

Password: staffpassword

These credentials are for the classroom prototype only.

Run tests

python test_harness.py


Supported operations:

View available equipment

Checkout equipment

Return equipment

View my loans

View overdue loans (staff only)

Log out gracefully

Protocol:

Each message is a UTF-8 JSON object followed by a newline (\n).
The maximum encoded message size is 8192 bytes.
Direct responses use in_reply_to and request_id to identify the request
they answer. Collection responses use compact JSON formatting.

Limitations:

One active client is processed at a time in Phase 2.

Inventory and loan data are held in memory and are lost on restart.

The demonstration authentication registry is embedded in source.

The prototype does not encrypt network traffic.

Troubleshooting:

Connection refused: start the server first.

Address already in use: choose a different port.

Invalid credentials: use mworker / staffpassword for staff access.

Protocol error: verify that client and server use the same protocol version and matching protocol.py implementation.