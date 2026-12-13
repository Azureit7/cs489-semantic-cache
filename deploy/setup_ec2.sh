#!/usr/bin/env bash
# One-time setup on a fresh Ubuntu 24.04 EC2 instance. Run from the repo folder:
#   bash deploy/setup_ec2.sh
set -euo pipefail
sudo apt-get update -y
sudo apt-get install -y python3-venv python3-pip git unzip time
python3 -m venv ~/venv
source ~/venv/bin/activate
pip install --upgrade pip
# CPU-only PyTorch first, so pip does not pull multi-GB CUDA wheels
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python -c "import torch, faiss, sentence_transformers; print('torch', torch.__version__, '| faiss', faiss.__version__, '| st', sentence_transformers.__version__)"
echo "Setup complete. Next: source ~/venv/bin/activate && bash deploy/run_all.sh"
