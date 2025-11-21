# Passive AirDNA Logger

A simple, non-intrusive tool that passively captures AirDNA listing data while you browse. No bots, no scraping logic that risks bans—just a listener that records what you see.

## Features

-   **Passive Capture**: Sits in the background and records JSON data as you browse AirDNA.
-   **No Bans**: Uses a real browser instance controlled by you.
-   **Excel Export**: Saves captured listings to an Excel file.
-   **Live Logs**: Shows you exactly what is being captured in real-time.

## Prerequisites

-   Python 3.8+
-   Google Chrome or Chromium installed

## Installation

1.  **Clone or Download** this repository.
2.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
3.  **Install Playwright Browsers**:
    ```bash
    playwright install chromium
    ```

## Usage

1.  **Run the Script**:
    ```bash
    python main.py
    ```
2.  **Click "Open Browser & Start"**: This will launch a Chromium window.
3.  **Log In to AirDNA**: Log in to your account manually in the opened window.
4.  **Browse**: Navigate to any map or list view. As you move around, the tool will automatically capture listing data.
5.  **Save**: Click "Save Captured Data" to export unique listings to an Excel file.

## Troubleshooting

-   **No data capturing?** Make sure you are browsing pages that load listing data (map views, market overviews).
-   **Browser closes immediately?** Ensure you have run `playwright install chromium`.

## License

MIT

