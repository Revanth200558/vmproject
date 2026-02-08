# Women Safety Voice-Activated Emergency System

A Python desktop application that provides voice-activated and manual emergency alerts. When triggered, it sends the **same emergency message via WhatsApp** to your contacts with your **current position as a Google Maps link**, using **pywhatkit** (WhatsApp Web).

## Features

- **Voice-activated trigger**: Listens continuously for keywords: *help*, *danger*, *emergency*, *stop*, *save me*
- **Manual SOS button**: Large red button to trigger the same emergency actions instantly
- **Emergency actions** (when triggered):
  - Gets your approximate location using IP-based geolocation
  - Sends **WhatsApp message to all saved contacts** with the message and your **current position link** (Google Maps)
- **Contact management**: Add, view, and delete emergency contacts (name + phone)
- **Status display**: Shows *Not listening*, *Listening for emergency words*, or *Emergency triggered*

## Requirements

- Python 3.8+
- Microphone (for voice activation)
- **WhatsApp Web**: You must be logged into WhatsApp Web in your default browser (Chrome recommended)
- Internet connection

## Setup

### 1. Clone or download this project

```bash
cd vmprojecct
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
venv\Scripts\activate    # Windows
# source venv/bin/activate  # macOS/Linux
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

**Note**: On Windows, if `PyAudio` fails to install, try installing it from a wheel:

- Download a wheel from [here](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio) (match your Python version), then:
  ```bash
  pip install path\to\downloaded\PyAudio‑...‑.whl
  ```

### 4. WhatsApp (pywhatkit)

1. **No API key needed.** The app uses **pywhatkit**, which opens WhatsApp Web in your browser and sends messages.
2. **Before using SOS**: Open [web.whatsapp.com](https://web.whatsapp.com) in your default browser and log in with your phone (scan QR code). Keep the browser available (it may open new tabs when sending).
3. **Phone numbers**: Add contacts with 10-digit Indian numbers (e.g. `9876543210` or `+919876543210`). Recipients must have WhatsApp and the number must be in your WhatsApp contacts for best results.

### 5. Run the application



```bash
python main.py
```

## Usage

1. **Add contacts**: Enter name and 10-digit phone number (e.g. 9876543210), then click *Add contact*.
2. **Start voice listening**: Click *Start listening*. The app will listen for the emergency keywords.
3. **Trigger emergency**:
   - Say one of: *help*, *danger*, *emergency*, *stop*, *save me*, or
   - Click the red **S O S** button.
4. The app will:
   - Get your approximate location (IP-based)
   - Open WhatsApp Web and send to each contact: *"EMERGENCY: I am in danger. Please help me. Current position: [Google Maps link]"*

## Technologies

- **Python** – main language
- **Tkinter** – GUI
- **SpeechRecognition + PyAudio** – voice detection
- **pywhatkit** – WhatsApp messages (via WhatsApp Web)
- **ip-api.com** – IP-based geolocation (no API key)
- **python-dotenv** – optional .env support

## Demo tips

- Log into WhatsApp Web in Chrome (or default browser) before triggering SOS.
- Add at least one contact with a valid 10-digit Indian number that has WhatsApp.
- The first time you send, the app opens a browser tab and may take ~12 seconds to load before sending; then it sends and can close the tab.
- Ensure the microphone is allowed and say *"help"* or *"emergency"* to test voice trigger.

## License

This project is for educational and safety purposes. Use responsibly.
