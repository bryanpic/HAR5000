#!/bin/bash
# Check if python is installed
if ! command -v python3 &> /dev/null; then
    echo "Python 3 is not installed. Please install it from python.org"
    exit 1
fi

# Install requirements if not already (quietly)
echo "Checking dependencies..."
pip3 install -r requirements.txt > /dev/null 2>&1
python3 -m playwright install chromium > /dev/null 2>&1

# Run the app
python3 main.py

