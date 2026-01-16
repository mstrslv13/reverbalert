# Reverb Price Alert & Auto-Offer Tool

A simple price alert and auto-offer tool for Reverb.com buyers. This is a standalone desktop application and algorithmic tool to monitor specific musical gear on Reverb.com, set price alerts, and calculate optimized offers based on user-defined strategies.

## Features

- **Multi-Query Support**: Monitor multiple items simultaneously with independent price ranges.
- **Real-time Notifications**: Receive email alerts as soon as matching items are listed.
- **Offer Strategy Calculator**:
  - Enable "Offers Only" filtering.
  - Calculate "Auto-Offers" either by percentage below asking or hard-coded target amounts.
- **Persistent Storage**: Saves your API tokens, email credentials, and search queries locally for easy restarts.
- **Verbose Logging**: See exactly what the API is returning and why items are being matched or ignored.

## Technology Stack

- **Python 3.x**
- **Tkinter** for the native GUI.
- **Reverb API v3.0** (Accept-Version: 3.0).
- **Requests** for robust HTTP interactions.
- **SMTPLIB** for email notifications.

## Getting Started

### Prerequisites

1. **Reverb API Token**: You will need a Personal Access Token from your Reverb.com account settings.
2. **Email SMTP Access**:
   - For Gmail: Use an "App Password" to allow the script to send emails.
   - Port 587 (TLS) is recommended.

### Installation

1. Create a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the application:
   ```bash
   python3 main_gui.py
   ```

## Design Principles

- **Real-Time Efficiency**: Optimized polling to respect Reverb's rate limits while remaining responsive.
- **User Safety**: Credentials stored locally. **Never** share your `config.json` file.
- **Transparency**: Every API call and response is logged in the console window.

## License

MIT
