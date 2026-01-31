#!/bin/bash
# Quick Start Script for LinkedIn Automation

echo "========================================="
echo "LinkedIn Automation - Quick Start Setup"
echo "========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python $python_version"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Install dependencies
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✓ Dependencies installed"
echo ""

# Create necessary directories
echo "Creating project directories..."
mkdir -p data logs
echo "✓ Directories created"
echo ""

# Check for .env file
echo "Checking configuration..."
if [ ! -f ".env" ]; then
    echo "⚠ .env file not found!"
    echo "Creating .env from template..."
    cp .env.template .env
    echo "✓ .env file created"
    echo ""
    echo "⚠ IMPORTANT: Edit .env file with your API credentials!"
    echo "   Run: nano .env"
else
    echo "✓ .env file exists"
fi
echo ""

# Summary
echo "========================================="
echo "Setup Complete!"
echo "========================================="
echo ""
echo "Next Steps:"
echo "1. Edit .env file with your API credentials:"
echo "   nano .env"
echo ""
echo "2. Review and customize config.yaml"
echo ""
echo "3. Test the connection:"
echo "   python main.py test-collect"
echo ""
echo "4. Run the automation:"
echo "   python main.py run-once    (single run)"
echo "   python main.py             (scheduled)"
echo ""
echo "For detailed instructions, see README.md"
echo ""
