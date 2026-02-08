"""Emergency actions: geolocation and WhatsApp message via pywhatkit (browser minimized to background)."""
import logging
import sys
import threading
import time
from typing import Optional, Callable
import requests

import config

logger = logging.getLogger(__name__)

# Optional pywhatkit import
try:
    import pywhatkit as kit
    PYWHATKIT_AVAILABLE = True
except ImportError:
    kit = None
    PYWHATKIT_AVAILABLE = False


def _get_browser_hwnds():
    """Return list of (hwnd, title) for browser/WhatsApp windows. Uses ctypes on Windows."""
    if sys.platform != "win32":
        return []
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        titles_match = ("whatsapp", "chrome", "edge", "browser", "mozilla")
        found = []

        def enum_cb(hwnd, _):
            if not user32.IsWindowVisible(hwnd):
                return True
            length = user32.GetWindowTextLengthW(hwnd) + 1
            buf = ctypes.create_unicode_buffer(length)
            if user32.GetWindowTextW(hwnd, buf, length) and buf.value:
                title = buf.value.lower()
                if any(t in title for t in titles_match):
                    found.append((hwnd, buf.value))
            return True

        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        user32.EnumWindows(WNDENUMPROC(enum_cb), 0)
        return found
    except Exception:
        return []


def _minimize_browser_windows() -> None:
    """Minimize browser windows (WhatsApp Web) so sending happens in background. Uses only stdlib ctypes on Windows."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        user32 = ctypes.windll.user32
        SW_MINIMIZE = 6
        for hwnd, _ in _get_browser_hwnds():
            try:
                user32.ShowWindow(hwnd, SW_MINIMIZE)
            except Exception:
                pass
    except Exception as e:
        logger.debug("Could not minimize browser: %s", e)


def _press_enter_and_minimize(wait_seconds: int = 20) -> None:
    """
    After pywhatkit types the message it does NOT send (known bug). Message stays in draft.
    If "Enter is send" is OFF in WhatsApp, Enter adds newline; we must click the Send button.
    This runs in a thread: wait, bring browser to front, click Send button + press Enter, then minimize.
    Uses only ctypes on Windows.
    """
    if sys.platform != "win32":
        return
    time.sleep(wait_seconds)
    try:
        import ctypes
        user32 = ctypes.windll.user32
        SW_MINIMIZE = 6
        VK_RETURN = 0x0D
        KEYEVENTF_KEYUP = 0x2
        MOUSE_LEFT_DOWN = 0x0002
        MOUSE_LEFT_UP = 0x0004

        hwnds = _get_browser_hwnds()
        if not hwnds:
            return
        hwnd = hwnds[0][0]
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.5)

        # Get browser window rect to click Send button (bottom-right of chat input area)
        rect = ctypes.wintypes.RECT()
        if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            left, top, right, bottom = rect.left, rect.top, rect.right, rect.bottom
            # WhatsApp Web Send button: bottom-right, ~50px from right, ~60px from bottom
            click_x = max(left + 50, right - 50)
            click_y = max(top + 50, bottom - 60)
            user32.SetCursorPos(click_x, click_y)
            time.sleep(0.15)
            user32.mouse_event(MOUSE_LEFT_DOWN, 0, 0, 0, 0)
            time.sleep(0.05)
            user32.mouse_event(MOUSE_LEFT_UP, 0, 0, 0, 0)
            time.sleep(0.3)

        # Also press Enter (for users who have "Enter is send" ON, or if click missed)
        user32.keybd_event(VK_RETURN, 0, 0, 0, 0)
        time.sleep(0.05)
        user32.keybd_event(VK_RETURN, 0, KEYEVENTF_KEYUP, 0, 0)
        time.sleep(0.4)
        user32.ShowWindow(hwnd, SW_MINIMIZE)
    except Exception as e:
        logger.debug("Send / minimize: %s", e)


def get_location_from_ip() -> Optional[dict]:
    """
    Get approximate location using IP-based geolocation (ip-api.com, no key required).
    Returns dict with lat, lon, and optional city/region/country, or None on failure.
    """
    try:
        r = requests.get(
            "http://ip-api.com/json/?fields=lat,lon,city,regionName,country",
            timeout=5,
        )
        r.raise_for_status()
        data = r.json()
        if data.get("lat") is not None and data.get("lon") is not None:
            return data
    except Exception as e:
        logger.warning("IP geolocation failed: %s", e)
    return None


def get_google_maps_link(lat: float, lon: float) -> str:
    """Return a Google Maps link for the given coordinates."""
    return f"https://www.google.com/maps?q={lat},{lon}"


def _phone_for_whatsapp(phone: str) -> str:
    """Ensure phone has + and country code for pywhatkit (e.g. +919876543210)."""
    digits = "".join(c for c in phone if c.isdigit())
    if not digits:
        return phone.strip()
    if phone.strip().startswith("+"):
        return "+" + digits
    if len(digits) == 10:
        digits = "91" + digits
    return "+" + digits


def _send_whatsapp(phone: str, message: str, status_callback: Optional[Callable[[str], None]] = None) -> bool:
    """
    Send WhatsApp via pywhatkit. Pywhatkit types the message but doesn't press Enter (known bug),
    so we run a thread that presses Enter after typing is done, then minimize browser.
    """
    if not PYWHATKIT_AVAILABLE:
        if status_callback:
            status_callback("pywhatkit not installed. Run: pip install pywhatkit")
        return False

    wait_time = 12
    # Time for page load (12s) + typing (up to ~10s for long message) = click Send at 22s
    enter_delay = wait_time + 10

    def minimize_after_delay():
        time.sleep(3)
        _minimize_browser_windows()
        time.sleep(1)
        _minimize_browser_windows()

    # Press Enter after pywhatkit has typed (so message actually sends), then minimize
    enter_thread = threading.Thread(target=_press_enter_and_minimize, args=(enter_delay,), daemon=True)
    enter_thread.start()

    # Minimize browser soon after it opens so user doesn't see it
    threading.Thread(target=minimize_after_delay, daemon=True).start()

    try:
        kit.sendwhatmsg_instantly(phone, message, wait_time=wait_time, tab_close=True, close_time=3)
        return True
    except Exception as e:
        logger.exception("WhatsApp send failed for %s: %s", phone, e)
        if status_callback:
            status_callback(f"WhatsApp error: {e}")
        return False
    finally:
        _minimize_browser_windows()


def run_emergency_actions(
    status_callback: Optional[Callable[[str], None]] = None,
    after_send_callback: Optional[Callable[[], None]] = None,
) -> bool:
    """
    Get current position, then send the same emergency message via WhatsApp to all contacts.
    Uses pywhatkit (WhatsApp Web). User must be logged into WhatsApp Web in the default browser.
    after_send_callback: called after each successful send so the app can bring itself to front (WhatsApp to background).
    """
    def status(msg: str) -> None:
        if status_callback:
            status_callback(msg)
        logger.info(msg)

    if not PYWHATKIT_AVAILABLE:
        status("pywhatkit not installed. Run: pip install pywhatkit")
        return False

    contacts = __import__("contacts", fromlist=["get_all_contacts"]).get_all_contacts()
    if not contacts:
        status("No emergency contacts saved. Add contacts first.")
        return False

    location = get_location_from_ip()
    location_text = "Location unknown."
    if location:
        lat = location["lat"]
        lon = location["lon"]
        maps_link = get_google_maps_link(lat, lon)
        location_text = f"Current position: {maps_link}"
        status(f"Location: {lat}, {lon}")
    else:
        status("Could not get location. Sending WhatsApp without location link.")

    message_body = f"EMERGENCY: I am in danger. Please help me. {location_text}"

    any_ok = False
    for i, contact in enumerate(contacts):
        phone = (contact.get("phone") or "").strip()
        name = contact.get("name", "Contact")
        if not phone:
            continue
        to_number = _phone_for_whatsapp(phone)
        if len("".join(c for c in to_number if c.isdigit())) < 10:
            status(f"Skip {name}: invalid number {phone}")
            continue
        if i > 0:
            time.sleep(3)  # Brief delay between contacts so WhatsApp Web can handle
        if _send_whatsapp(to_number, message_body, status_callback):
            status(f"WhatsApp sent to {name} ({phone})")
            any_ok = True
            if after_send_callbac
            k:
                after_send_callback()  # So app can bring itself to front; WhatsApp goes to background
        else:
            status(f"Failed to send WhatsApp to {name} ({phone})")

    return any_ok
