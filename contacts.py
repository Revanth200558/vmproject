"""Contact management for emergency contacts."""
import json
from pathlib import Path
from typing import List, Dict, Optional

import config


def _ensure_contacts_file() -> Path:
    path = config.CONTACTS_FILE
    if not path.exists():
        path.write_text("[]", encoding="utf-8")
    return path


def load_contacts() -> List[Dict[str, str]]:
    """Load all emergency contacts from file."""
    path = _ensure_contacts_file()
    try:
        data = path.read_text(encoding="utf-8")
        return json.loads(data)
    except (json.JSONDecodeError, OSError):
        return []


def save_contacts(contacts: List[Dict[str, str]]) -> None:
    """Save contacts to file."""
    path = _ensure_contacts_file()
    path.write_text(json.dumps(contacts, indent=2), encoding="utf-8")


def is_valid_phone(phone: str) -> bool:
    """Return True only if the string is a valid Indian phone number (10 digits or 91 + 10 digits)."""
    if not phone or not phone.strip():
        return False
    digits = "".join(c for c in phone if c.isdigit())
    if len(digits) == 10:
        return True
    if len(digits) == 12 and digits.startswith("91"):
        return True
    return False


def add_contact(name: str, phone: str) -> bool:
    """Add a new emergency contact. Returns True on success. Rejects invalid phone numbers."""
    if not name.strip() or not phone.strip():
        return False
    if not is_valid_phone(phone):
        return False
    phone = _normalize_phone(phone)
    contacts = load_contacts()
    for c in contacts:
        if c.get("phone") == phone:
            return False  # duplicate
    contacts.append({"name": name.strip(), "phone": phone})
    save_contacts(contacts)
    return True


def _normalize_phone(phone: str) -> str:
    """Ensure phone has + and country code (91 for 10-digit Indian)."""
    raw = phone.strip()
    digits = "".join(c for c in raw if c.isdigit())
    if not digits:
        return raw
    if raw.startswith("+"):
        return "+" + digits
    # 10-digit Indian number: add 91
    if len(digits) == 10:
        digits = "" + digits
    return "" + digits


def _digits_only(phone: str) -> str:
    """Return only digits from a phone string (e.g. +919876543210 -> 919876543210)."""
    return "".join(c for c in (phone or "") if c.isdigit())


def delete_contact(phone: str) -> bool:
    """Remove a contact by phone number. Matches by digit sequence so +91, 91, or 10-digit all work."""
    phone = (phone or "").strip()
    if not phone:
        return False
    input_digits = _digits_only(phone)
    if not input_digits:
        return False
    contact_list = load_contacts()
    new_list = []
    removed = False
    for c in contact_list:
        stored = (c.get("phone") or "").strip()
        stored_digits = _digits_only(stored)
        # Match: exact string, or same digits, or one is 10-digit suffix of the other
        if stored == phone or stored_digits == input_digits:
            removed = True
            continue
        if len(stored_digits) >= 10 and len(input_digits) >= 10:
            if stored_digits[-10:] == input_digits[-10:]:
                removed = True
                continue
        new_list.append(c)
    if removed:
        save_contacts(new_list)
        return True
    return False


def get_all_contacts() -> List[Dict[str, str]]:
    """Return list of all contacts (name, phone)."""
    return load_contacts()


def reset_all_contacts() -> None:
    """Delete all emergency contacts. Saves an empty list."""
    save_contacts([])
