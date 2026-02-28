#!/bin/bash
# Installation script for Diary CLI

set -e

echo "Installing Diary CLI..."

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Python version: $python_version"

# Check if pip is available
if ! command -v pip3 &> /dev/null; then
    echo "Error: pip3 is not installed"
    exit 1
fi

# Install dependencies
echo "Installing dependencies..."
pip3 install -r requirements.txt

# Install package
echo "Installing Diary CLI..."
pip3 install -e .

# Check installation
if command -v diary &> /dev/null; then
    echo ""
    echo "Diary CLI installed successfully!"
    diary --version
    echo ""
    echo "Run 'diary doctor' to check dependencies."
else
    echo "Warning: diary command not found in PATH"
    echo "You may need to add Python scripts directory to your PATH"
fi
