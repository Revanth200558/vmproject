"""Configuration for the Women Safety Emergency System."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass

# Emergency keywords to listen for
EMERGENCY_KEYWORDS = ["help", "danger", "emergency", "stop", "save me"]

# Path to store contacts
DATA_DIR = Path(__file__).resolve().parent
CONTACTS_FILE = DATA_DIR / "emergency_contacts.json"
