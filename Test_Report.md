CampusGear Phase 2 — System & Protocol Test Report 

1. Identification and Context
Project Name: CampusGear Equipment Checkout System (Phase 2)
Version / Build: CGP v1.0 (Phase 2 Release)
Author / Team: Student Author
Date: October 18, 2026
Test Executed By: Student Lead / Quality Assurance
Overall Status: PASS — Core requirements verified; software is acceptable for classroom prototype release.


2. Test Environment
Operating System: Windows 11 Home / Pro (64-bit)
Runtime / Language Version: Python 3.10.12
Modules Used: Standard library socket, json, and unittest
Dependencies: None (0 third-party packages required)
Network Setup: Loopback TCP connection (127.0.0.1:5050)
Logging Subsystem: Runtime logging active via server.log


3. Scope and Approach
In Scope
TCP socket connection setup and HELLO handshake.
User authentication and role assignment (Student vs. Staff).
Full application protocol command set:
LOGIN
LIST_ITEMS
CHECKOUT
CHECKIN
MY_LOANS
OVERDUE_REPORT
LOGOUT
Exception handling, malformed NDJSON framing, line length limits (8 KB), and unknown commands.
Graceful session shutdown and socket teardown.
Out of Scope for Phase 2
Multi-client concurrent load testing (deferred per Phase 2 requirements).
TLS/SSL packet encryption.
Persistent database storage (in-memory state testing only).
Testing Methodology
Testing was performed using a combination of manual interactive terminal testing (client.py) and an automated socket test harness (test_harness.py). Server responses and socket events were recorded in server.log.


4. Summary of Results

Metric	Result
Total Test Cases	10
Passed	                10
Failed	                 0
Blocked	                 0
Pass Rate	       100%
Final Verdict	      ACCEPTABLE (PASS)


5. Detailed Test Cases (T-01 through T-10)
T-01: Connection Setup & Unsolicited Handshake
Objective: Verify that connecting to the server immediately yields an unsolicited HELLO protocol handshake.

Input / Steps:

Establish a TCP socket connection to 127.0.0.1:5050.
Read the initial response buffer.
Expected Result:

The server sends the following JSON payload:


{"type":"HELLO","session_id":"s-8841","protocol_version":"1.0"}
Actual Result: Received the expected JSON payload containing session_id and protocol_version.

Status: PASS

T-02: Flexible Student Authentication (LOGIN)
Objective: Verify that any valid username (3–20 alphanumeric characters) can authenticate as a STUDENT without a password.

Input / Steps:

Send the following request:


{"type":"LOGIN","request_id":"req-001","user_id":"malek","password":""}
Expected Result:


{"type":"OK","request_id":"req-001","in_reply_to":"LOGIN","role":"STUDENT","user_id":"malek"}
Actual Result: Authenticated successfully; role set to STUDENT.

Status: PASS

T-03: Staff Authentication & Privilege Control (mworker)
Objective: Verify password validation for the mworker staff account and role elevation.

Input / Steps:

Send a LOGIN request as mworker with the incorrect password wrong.
Send a LOGIN request as mworker with the correct password staffpassword.
Expected Result:

Step 1 returns an ERROR with code INVALID_CREDENTIALS.
Step 2 returns an OK response with role STAFF.
Actual Result: Invalid staff login was denied; the STAFF role was granted when the correct credentials were provided.

Status: PASS

T-04: View Equipment Catalog (LIST_ITEMS)
Objective: Verify that the catalog query returns all inventory items with correct status fields (IDs 101–105).

Input / Steps:

Send the following request:


{"type":"LIST_ITEMS","request_id":"req-002"}
Expected Result: An OK response containing an array of five items with IDs 101, 102, 103, 104, and 105.

Actual Result: Returned five valid item objects matching the expected numerical ID schema.

Status: PASS

T-05: Equipment Checkout (CHECKOUT)
Objective: Verify that successful checkout updates item status and records an active loan.

Input / Steps:

Send the following request:


{"type":"CHECKOUT","request_id":"req-003","item_id":"101","requested_days":7}
Expected Result: An OK response containing a loan_id (e.g., L-1001), item_id set to "101", and a calculated due_date. Item 101 changes to CHECKED_OUT.

Actual Result: Item 101 was checked out successfully, and its status changed to CHECKED_OUT.

Status: PASS

T-06: View Personal Active Loans (MY_LOANS)
Objective: Verify that a user can retrieve their active loan records, including item details.

Input / Steps:

Send the following request during a logged-in session:


{"type":"MY_LOANS","request_id":"req-004"}
Expected Result: An OK response containing a loan list with loan_id, item_id, name, and due_date.

Actual Result: Returned active loan L-1001, matching item 101 (Dell Laptop).

Status: PASS

T-07: Return Equipment (CHECKIN)
Objective: Verify that returning borrowed equipment restores its status to AVAILABLE.

Input / Steps:

Send the following request:


{"type":"CHECKIN","request_id":"req-005","item_id":"101"}
Expected Result: An OK response with status AVAILABLE. A subsequent LIST_ITEMS request shows item 101 as AVAILABLE.

Actual Result: Item 101 was returned successfully, and its state transitioned back to AVAILABLE.

Status: PASS

T-08: Staff Overdue Report & Role Enforcement (OVERDUE_REPORT)
Objective: Verify that OVERDUE_REPORT is restricted to STAFF sessions only.

Input / Steps:

Attempt OVERDUE_REPORT under a STUDENT session.
Attempt OVERDUE_REPORT under a STAFF session (mworker).
Expected Result:

The STUDENT session receives an ERROR with code PERMISSION_DENIED.
The STAFF session receives an OK response containing the system-wide active loan array.
Actual Result: Permission checks were enforced correctly. The student was blocked, and staff access was allowed.

Status: PASS

T-09: Exception Handling & Malformed Input
Objective: Verify protocol resilience against non-JSON text, unknown commands, and line size violations.

Input / Steps:

Send the invalid JSON string NOT_JSON_DATA.
Send an unknown command:

{"type":"BAD_CMD","request_id":"req-999"}
Send a message exceeding 8,192 bytes.
Expected Result:

Returns an ERROR with code BAD_REQUEST.
Returns an ERROR with code UNKNOWN_COMMAND.
Returns an ERROR with code MESSAGE_TOO_LARGE.
Actual Result: All three malformed input cases were handled cleanly without crashing the server.

Status: PASS

T-10: Graceful Session Teardown & Logout (LOGOUT)
Objective: Verify proper session closing and TCP socket cleanup.

Input / Steps:

Send the following request and close the client socket:


{"type":"LOGOUT","request_id":"req-010"}
Expected Result: The server replies with an OK response for LOGOUT and closes the connection gracefully without socket leaks.

Actual Result: The server logged the user logout and freed the socket connection.

Status: PASS


6. Evidence
Server Audit Log Excerpt (server.log)

2026-10-18 00:35:53,544 INFO  Server listening on 127.0.0.1:5050
2026-10-18 00:35:58,619 INFO  Client connected from 127.0.0.1:64617
2026-10-18 00:35:58,620 INFO  User 'malek' logged in successfully as STUDENT.
2026-10-18 00:35:58,621 INFO  malek viewed equipment catalog (Count: 5).
2026-10-18 00:35:58,621 INFO  malek checked out item 101 (Loan: L-1001).
2026-10-18 00:35:58,723 INFO  malek viewed equipment catalog (Count: 5).
2026-10-18 00:35:58,724 INFO  malek checked active loans (Count: 1).
2026-10-18 00:35:58,724 INFO  malek viewed equipment catalog (Count: 5).
2026-10-18 00:35:58,750 INFO  User 'malek' logged out.
2026-10-18 00:35:58,751 INFO  Client 127.0.0.1:64617 disconnected cleanly.

7. Defects & Known Limitations
Discovered Defects
Open Defects: 0
All protocol requirements were implemented and verified.
Architectural Limitations
In-Memory Volatility: Inventory and loan data reside in memory and reset if the server process restarts. This is acceptable within the Phase 2 prototype scope.
Unencrypted Transport: Network messages are transmitted over plain TCP sockets without TLS wrappers. This is acceptable for a local prototype demonstration.


8. Conclusion
The CampusGear Phase 2 implementation successfully passes all 10 defined system and protocol test cases (T-01 through T-10).

Request/response matching via request_id, NDJSON message framing, input validation, role-based access controls, and terminal menu workflows function in accordance with the Phase 2 specification.

Recommendation: The software is APPROVED and ready for Phase 2 submission.