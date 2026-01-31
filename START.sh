#!/bin/bash
echo "========================================"
echo " LinkedIn Automation - Web Interface"
echo "========================================"
echo ""
echo "Starting web interface..."
echo ""
echo "The interface will open in your browser at:"
echo "http://localhost:5000"
echo ""
echo "Press Ctrl+C to stop the server"
echo "========================================"
echo ""

cd "$(dirname "$0")"
python3 web_interface.py
