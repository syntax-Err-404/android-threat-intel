#!/usr/bin/env bash
set -e

echo ""
echo "  Arc Invest — Setup"
echo "  =========================="
echo ""

# ── Python virtual environment ──────────────────────────────────────────────
if [ ! -d ".venv" ]; then
  echo "  Creating virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate

echo "  Installing dependencies..."
pip install --upgrade pip -q
pip install -r requirements.txt -q

# ── .env file ───────────────────────────────────────────────────────────────
if [ ! -f "config/.env" ]; then
  cp config/.env.example config/.env
  SECRET=$(python3 -c "import secrets; print(secrets.token_hex(32))")
  if [[ "$OSTYPE" == "darwin"* ]]; then
    sed -i '' "s/generate_a_strong_secret_here/$SECRET/" config/.env
  else
    sed -i "s/generate_a_strong_secret_here/$SECRET/" config/.env
  fi
  echo ""
  echo "  config/.env created with a fresh TOKEN_SIGNING_SECRET."
  echo "  *** Open config/.env and fill in your API keys before running. ***"
  echo ""
else
  echo "  config/.env already exists — skipping."
fi

# ── Directory scaffolding ───────────────────────────────────────────────────
mkdir -p logs data

# ── Run safety tests ────────────────────────────────────────────────────────
echo ""
echo "  Running safety tests..."
python -m pytest tests/ -v --tb=short

echo ""
echo "  Setup complete."
echo ""
echo "  Next steps:"
echo "    1. Open config/.env and add your Alpaca, Polygon, and Pushover keys"
echo "    2. Run: source .venv/bin/activate && python main.py --run-now"
echo ""
