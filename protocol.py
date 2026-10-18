import json
from typing import Tuple, List, Dict, Any, Optional

MAX_MESSAGE_SIZE = 8192  # 8 KB per line limit

class ProtocolError(Exception):
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(message)

class NDJSONFramer:
    """Handles stream accumulation, split reads, and multi-message extraction."""
    def __init__(self):
        self.buffer = bytearray()

    def append_bytes(self, data: bytes):
        self.buffer.extend(data)

    def extract_messages(self) -> List[Dict[str, Any]]:
        messages = []
        while b'\n' in self.buffer:
            newline_idx = self.buffer.index(b'\n')
            if newline_idx > MAX_MESSAGE_SIZE:
                self.buffer = self.buffer[newline_idx + 1:]
                raise ProtocolError("MESSAGE_TOO_LARGE", "Message line exceeded maximum size of 8 KB.")

            line_bytes = self.buffer[:newline_idx]
            self.buffer = self.buffer[newline_idx + 1:]

            line_str = line_bytes.decode('utf-8').rstrip('\r')
            if not line_str.strip():
                continue

            try:
                msg = json.loads(line_str)
                messages.append(msg)
            except json.JSONDecodeError:
                raise ProtocolError("BAD_REQUEST", "Could not parse message as valid JSON.")

        if len(self.buffer) > MAX_MESSAGE_SIZE:
            self.buffer.clear()
            raise ProtocolError("MESSAGE_TOO_LARGE", "Unterminated message line exceeded maximum size of 8 KB.")

        return messages

def serialize_message(msg_obj: Dict[str, Any]) -> bytes:
    """Serializes a dictionary to compact NDJSON bytes."""
    compact_json = json.dumps(msg_obj, separators=(',', ':'))
    return (compact_json + '\n').encode('utf-8')

def build_ok_response(request_id: str, in_reply_to: str, payload: Dict[str, Any] = None) -> Dict[str, Any]:
    res = {
        "type": "OK",
        "request_id": request_id,
        "in_reply_to": in_reply_to
    }
    if payload:
        res.update(payload)
    return res

def build_error_response(request_id: Optional[str], in_reply_to: Optional[str], code: str, message: str) -> Dict[str, Any]:
    res = {
        "type": "ERROR",
        "code": code,
        "message": message
    }
    if request_id:
        res["request_id"] = request_id
    if in_reply_to:
        res["in_reply_to"] = in_reply_to
    return res