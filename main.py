"""
Women Safety Voice-Activated Emergency System
Main GUI and application entry point.
"""
import logging
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext

import config
import contacts
import emergency
from voice_listener import create_listener

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Status constants for UI
STATUS_NOT_LISTENING = "Not listening"
STATUS_LISTENING = "Listening for emergency words"
STATUS_EMERGENCY = "Emergency triggered"


class WomenSafetyApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Women Safety - Voice Emergency System")
        self.root.geometry("520x620")
        self.root.resizable(True, True)
        self.root.configure(bg="#1a1a2e")

        self.voice_listener = None
        self._building_ui()
        self._refresh_contact_list()
        self._set_status(STATUS_NOT_LISTENING)

    def _building_ui(self):
        # Main container with padding
        main = ttk.Frame(self.root, padding=16)
        main.pack(fill=tk.BOTH, expand=True)

        # Title
        title = ttk.Label(main, text="Women Safety Emergency System", font=("Segoe UI", 16, "bold"))
        title.pack(pady=(0, 12))

        # Status section
        status_frame = ttk.LabelFrame(main, text="Status", padding=8)
        status_frame.pack(fill=tk.X, pady=(0, 10))
        self.status_var = tk.StringVar(value=STATUS_NOT_LISTENING)
        self.status_label = tk.Label(
            status_frame, textvariable=self.status_var, font=("Segoe UI", 11), fg="#2c3e50", bg="#ecf0f1"
        )
        self.status_label.pack(anchor=tk.W)
        self.log_text = scrolledtext.ScrolledText(status_frame, height=4, width=50, state=tk.DISABLED, wrap=tk.WORD)
        self.log_text.pack(fill=tk.X, pady=(6, 0))

        # SOS button
        sos_frame = ttk.Frame(main)
        sos_frame.pack(pady=16)
        self.sos_btn = tk.Button(
            sos_frame,
            text="S O S",
            font=("Segoe UI", 28, "bold"),
            fg="white",
            bg="#c0392b",
            activebackground="#e74c3c",
            activeforeground="white",
            relief=tk.RAISED,
            bd=4,
            cursor="hand2",
            command=self._on_sos_click,
        )
        self.sos_btn.pack(padx=20, pady=10, ipadx=40, ipady=20)

        # Voice control
        voice_frame = ttk.Frame(main)
        voice_frame.pack(pady=8)
        self.start_listen_btn = ttk.Button(voice_frame, text="Start listening", command=self._start_listening)
        self.start_listen_btn.pack(side=tk.LEFT, padx=4)
        self.stop_listen_btn = ttk.Button(voice_frame, text="Stop listening", command=self._stop_listening, state=tk.DISABLED)
        self.stop_listen_btn.pack(side=tk.LEFT, padx=4)

        # Contacts section
        contacts_frame = ttk.LabelFrame(main, text="Emergency contacts", padding=8)
        contacts_frame.pack(fill=tk.BOTH, expand=True, pady=(12, 0))

        # Add contact
        add_frame = ttk.Frame(contacts_frame)
        add_frame.pack(fill=tk.X, pady=(0, 8))
        ttk.Label(add_frame, text="Name:").pack(side=tk.LEFT, padx=(0, 4))
        self.name_entry = ttk.Entry(add_frame, width=14)
        self.name_entry.pack(side=tk.LEFT, padx=4)
        ttk.Label(add_frame, text="Phone:").pack(side=tk.LEFT, padx=(8, 4))
        self.phone_entry = ttk.Entry(add_frame, width=14)
        self.phone_entry.pack(side=tk.LEFT, padx=4)
        ttk.Button(add_frame, text="Add contact", command=self._add_contact).pack(side=tk.LEFT, padx=6)
        ttk.Button(add_frame, text="Delete selected", command=self._delete_selected).pack(side=tk.LEFT, padx=4)

        # Contact list
        list_frame = ttk.Frame(contacts_frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(4, 0))
        columns = ("name", "phone")
        self.contacts_tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=6, selectmode="browse")
        self.contacts_tree.heading("name", text="Name")
        self.contacts_tree.heading("phone", text="Phone")
        self.contacts_tree.column("name", width=180)
        self.contacts_tree.column("phone", width=140)
        self.contacts_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scroll = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.contacts_tree.yview)
        scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.contacts_tree.configure(yscrollcommand=scroll.set)

        # Reset all contacts (own row so it's always visible)
        reset_frame = ttk.Frame(contacts_frame)
        reset_frame.pack(fill=tk.X, pady=(8, 0))
        self.reset_btn = ttk.Button(reset_frame, text="Reset contacts (delete all)", command=self._reset_contacts)
        self.reset_btn.pack()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _set_status(self, text: str):
        self.status_var.set(text)
        if text == STATUS_EMERGENCY:
            self.status_label.configure(fg="#c0392b")
        elif text == STATUS_LISTENING:
            self.status_label.configure(fg="#27ae60")
        else:
            self.status_label.configure(fg="#2c3e50")

    def _log(self, msg: str):
        self.log_text.configure(state=tk.NORMAL)
        self.log_text.insert(tk.END, msg + "\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state=tk.DISABLED)
        self.root.update_idletasks()

    def _refresh_contact_list(self):
        for item in self.contacts_tree.get_children():
            self.contacts_tree.delete(item)
        for c in contacts.get_all_contacts():
            self.contacts_tree.insert("", tk.END, values=(c.get("name", ""), c.get("phone", "")))

    def _add_contact(self):
        name = self.name_entry.get().strip()
        phone = self.phone_entry.get().strip()
        if not name or not phone:
            messagebox.showwarning("Missing data", "Please enter both name and phone number.")
            return
        if not contacts.is_valid_phone(phone):
            messagebox.showwarning(
                "Invalid phone number",
                "Please enter a valid 10-digit Indian phone number.\nExample: 9876543210 or +919876543210",
            )
            return
        if contacts.add_contact(name, phone):
            self._refresh_contact_list()
            self.name_entry.delete(0, tk.END)
            self.phone_entry.delete(0, tk.END)
            self._log(f"Added contact: {name} ({phone})")
        else:
            messagebox.showwarning("Duplicate", "A contact with this phone number already exists.")

    def _delete_selected(self):
        sel = self.contacts_tree.selection()
        if not sel:
            messagebox.showinfo("No selection", "Select a contact to delete.")
            return
        item = self.contacts_tree.item(sel[0])
        values = item["values"]
        if len(values) >= 2:
            phone = str(values[1]).strip()
            if not phone:
                messagebox.showwarning("Error", "Could not get contact phone.")
                return
            if contacts.delete_contact(phone):
                self._refresh_contact_list()
                self._log(f"Deleted contact: {phone}")
            else:
                messagebox.showwarning("Error", "Could not delete contact.")

    def _reset_contacts(self):
        """Clear all emergency contacts after confirmation."""
        if not contacts.get_all_contacts():
            messagebox.showinfo("Reset contacts", "No contacts to delete.")
            return
        if messagebox.askyesno("Reset contacts", "Delete all emergency contacts? This cannot be undone."):
            contacts.reset_all_contacts()
            self._refresh_contact_list()
            self._log("All contacts reset.")

    def _bring_app_to_front(self):
        """Bring this app window to front so WhatsApp browser goes to background."""
        try:
            self.root.lift()
            self.root.attributes("-topmost", True)
            self.root.after(200, lambda: self.root.attributes("-topmost", False))
            self.root.focus_force()
        except Exception:
            pass

    def _trigger_emergency(self):
        self._set_status(STATUS_EMERGENCY)
        self._log("Emergency triggered. Sending WhatsApp with location...")
        self.root.update_idletasks()

        def status_cb(msg: str):
            self.root.after(0, lambda m=msg: self._log(m))

        def after_send_cb():
            """After each WhatsApp send: bring our app to front so WhatsApp is in background."""
            self.root.after(0, self._bring_app_to_front)

        def run_in_thread():
            ok = emergency.run_emergency_actions(
                status_callback=status_cb,
                after_send_callback=after_send_cb,
            )
            def done():
                if ok:
                    self._log("Emergency actions completed.")
                else:
                    self._log("Emergency actions could not be completed. Check WhatsApp Web login and contacts.")
                self._bring_app_to_front()
                self.root.after(2000, lambda: self._set_status(STATUS_LISTENING if self.voice_listener and self.voice_listener.is_listening() else STATUS_NOT_LISTENING))
            self.root.after(0, done)

        threading.Thread(target=run_in_thread, daemon=True).start()

    def _on_sos_click(self):
        self._trigger_emergency()

    def _start_listening(self):
        if self.voice_listener is None:
            self.voice_listener = create_listener(
                on_emergency=self._on_voice_emergency,
                on_status=lambda msg: self.root.after(0, lambda m=msg: self._log(m)),
            )
        if self.voice_listener.start():
            self._set_status(STATUS_LISTENING)
            self.start_listen_btn.configure(state=tk.DISABLED)
            self.stop_listen_btn.configure(state=tk.NORMAL)
        else:
            messagebox.showwarning(
                "Cannot start",
                "Voice listening could not start. Install SpeechRecognition and PyAudio, and allow microphone access.",
            )

    def _on_voice_emergency(self):
        self.root.after(0, self._trigger_emergency)

    def _stop_listening(self):
        if self.voice_listener:
            self.voice_listener.stop()
        self._set_status(STATUS_NOT_LISTENING)
        self.start_listen_btn.configure(state=tk.NORMAL)
        self.stop_listen_btn.configure(state=tk.DISABLED)

    def _on_close(self):
        if self.voice_listener:
            self.voice_listener.stop()
        self.root.destroy()
        sys.exit(0)

    def run(self):
        self.root.mainloop()


def main():
    app = WomenSafetyApp()
    app.run()


if __name__ == "__main__":
    main()
