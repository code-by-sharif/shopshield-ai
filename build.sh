#!/usr/bin/env bash
# Exit on error
set -o errexit

echo "--- Installing Python Backend Dependencies ---"
pip install --upgrade pip
pip install -r requirements.txt

echo "--- Building React Vite Frontend ---"
cd frontend
npm install
npm run build
cd ..

echo "--- Build Completed Successfully ---"
