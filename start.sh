#!/bin/bash
# Quick start script for Solar Battery Optimizer

echo "🔧 Installing dependencies..."
pip install -r requirements.txt

echo ""
echo "✅ Installation complete!"
echo ""
echo "🚀 Starting Streamlit dashboard..."
echo "   Access at: http://localhost:8501"
echo ""

streamlit run app.py
