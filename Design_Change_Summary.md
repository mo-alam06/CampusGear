# Phase 2 Design Change Summary

During the Phase 2 vertical slice implementation, several refinements were introduced to address evaluation criteria from Phase 1, enhance security, and streamline user interaction:

---

## 1. Authentication & Role Privilege Controls
- **Staff Password Enforcement:** Added password verification specifically for the pre-configured staff account (`mworker` / `staffpassword`). This prevents student clients from claiming `STAFF` role privileges simply by declaring a staff user ID.
- **Flexible Student Usernames:** Implemented flexible username criteria (3–20 alphanumeric characters) allowing any student borrower to log in directly without pre-registering passwords.

---

## 2. Request Tracking & Asynchronous Matching
- **Explicit Request IDs:** Added a mandatory `"request_id": "<string>"` field to all client request schemas. Every server response echoes `"request_id"` alongside `"in_reply_to"` to guarantee unambiguous response matching across socket reads.

---

## 3. Inventory Identifier Standardization
- **Numerical Item IDs:** Updated item identifiers from alphanumeric strings (e.g., `CAM-01`) to standardized numerical IDs (`101`, `102`, `103`, `104`, `105`) matching department asset tagging conventions.

---

## 4. UI/UX & Menu Refinements
- **Direct Catalog View:** Option 1 (`View available equipment`) directly outputs the entire catalog with real-time statuses (`AVAILABLE`, `CHECKED_OUT`, `UNAVAILABLE`), removing redundant sub-category filter prompts.
- **Enhanced Personal Loans View:** Option 4 (`View my loans`) now includes equipment `Name` alongside `ID`, `Loan ID`, `Due Date`, and `Status` in a formatted table.
- **Clean Disconnection Flow:** Structured graceful exit procedures displaying `Goodbye!`, `Session closed gracefully.`, `Client connection closed.`, and a key press prompt upon logging out.

---

## 5. One-Click Execution & Portability
- **Batch Script Launchers:** Created `server.bat` and `client.bat` for Windows environments to allow one-click execution without requiring users to manually configure command prompt paths or environment variables.