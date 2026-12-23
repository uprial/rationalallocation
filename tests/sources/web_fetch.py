"""Bounded backoff for live HTTPS evidence. No cached fallback on failure."""
import json
import re
import subprocess
import time


def public_document(command, fetch=subprocess.check_output, pause=time.sleep):
    for attempt in range(6):
        try:
            return fetch(command, stderr=subprocess.PIPE)
        except subprocess.CalledProcessError as error:
            lines = (error.stderr or b'').strip().splitlines()
            if (attempt == 5 or error.returncode != 22 or not lines
                    or not re.search(rb'returned error: (502|503|504)$', lines[-1])):
                raise
            pause(3 * 2**attempt)


def parse_public_json(data, refresh):
    """Retry a missing JSON response once. Never substitute a different value."""
    try:
        return json.loads(data)
    except json.JSONDecodeError:
        return json.loads(refresh())
