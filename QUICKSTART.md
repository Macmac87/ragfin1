# ⚡ RAGFIN1 - Quick Start Guide

Get RAGFIN1 running in 5 minutes.

---

## ✅ Prerequisites

- Python 3.10 or higher
- Anthropic API key ([Get one here](https://console.anthropic.com/))

**Optional (for full features):**
- PostgreSQL 15+
- Redis 7+
- Pinecone account

---

## 🚀 Installation

### Step 1: Download RAGFIN1

Download and extract the RAGFIN1 package to your computer.

### Step 2: Install Dependencies

```bash
# Navigate to RAGFIN1 directory
cd RAGFIN1_CLEAN

# Create virtual environment
python -m venv venv

# Activate it
# On Mac/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3: Configure API Keys

```bash
# Copy example config
cp .env.example .env

# Edit .env file
# Add your Anthropic API key:
ANTHROPIC_API_KEY=sk-ant-api03-YOUR_KEY_HERE
```

**Get Anthropic API Key:**
1. Go to https://console.anthropic.com/
2. Sign up or log in
3. Settings → API Keys → Create Key
4. Copy the key (starts with `sk-ant-api03-`)

---

## 🎮 Run RAGFIN1

### Option A: Test Mode (No Database Required)

Perfect for quick testing and development.

```bash
# Set test mode
export TEST_MODE=true  # Mac/Linux
set TEST_MODE=true     # Windows

# Start the server
python main.py
```

### Option B: Full Mode (With Database)

For production use with all features.

```bash
# 1. Start PostgreSQL and Redis
docker-compose up -d postgres redis

# 2. Setup database
python scripts/setup_db.py

# 3. Start RAGFIN1
python main.py
```

### Option C: Docker (Everything Included)

Easiest way to run everything.

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f api
```

---

## ✨ Your API is Running!

**Main URL:** http://localhost:8000

**Interactive Docs:** http://localhost:8000/docs

**Health Check:** http://localhost:8000/health

---

## 🧪 Test Your API

### Test 1: Health Check

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "timestamp": "2025-10-22T14:30:00Z",
  "engine": "ready"
}
```

### Test 2: Ask a Question

```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is the cheapest way to send $500 to Mexico?"
  }'
```

### Test 3: Compare Providers

```bash
curl -X POST http://localhost:8000/api/v1/compare \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 1000,
    "from_country": "USA",
    "to_country": "MEX"
  }'
```

### Test 4: Get Exchange Rate

```bash
curl "http://localhost:8000/api/v1/rates?from_currency=USD&to_currency=MXN"
```

---

## 📱 Use the Interactive Docs

1. Open http://localhost:8000/docs in your browser
2. Click on any endpoint (e.g., `/api/v1/query`)
3. Click "Try it out"
4. Fill in the request body
5. Click "Execute"
6. See the response!

---

## 🎯 Next Steps

### Add Real Data

```bash
# Run the seed script (coming soon)
python scripts/seed_data.py
```

### Get an API Key

For production use, you'll need to:
1. Set up authentication
2. Create API keys for your users
3. Configure rate limiting

See `BUSINESS_PLAN.md` for pricing tiers.

### Deploy to Production

Ready to go live? See deployment options:

**Easy Options:**
- Railway: Railway.app (recommended)
- Render: Render.com
- Heroku: Heroku.com

**Advanced Options:**
- AWS ECS
- Google Cloud Run
- Your own server

See detailed deployment guide in documentation.

---

## ❓ Common Issues

### "Module not found" error

```bash
# Make sure virtual environment is activated
source venv/bin/activate  # Mac/Linux
venv\Scripts\activate     # Windows

# Reinstall dependencies
pip install -r requirements.txt
```

### "ANTHROPIC_API_KEY not found"

```bash
# Check .env file exists
ls .env

# Verify key is set
cat .env | grep ANTHROPIC_API_KEY

# Make sure it starts with sk-ant-api03-
```

### Port 8000 already in use

```bash
# Use a different port
export PORT=8001
python main.py

# Or kill the process using port 8000
# Mac/Linux:
lsof -ti:8000 | xargs kill -9

# Windows:
netstat -ano | findstr :8000
taskkill /PID <PID> /F
```

### Can't connect to database

```bash
# If using Docker:
docker-compose up -d postgres redis

# Wait 10 seconds for services to start
sleep 10

# Try setup again
python scripts/setup_db.py
```

---

## 📚 Learn More

- **[README.md](README.md)** - Full documentation
- **[BUSINESS_PLAN.md](BUSINESS_PLAN.md)** - Business model and strategy
- **[API Docs](http://localhost:8000/docs)** - Interactive API documentation

---

## 🆘 Need Help?

- Check the docs at http://localhost:8000/docs
- Read the README.md file
- Review example requests in the docs
- Open an issue on GitHub

---

## 🎉 You're Ready!

You now have RAGFIN1 running locally. Time to:

1. ✅ Test the API endpoints
2. ✅ Read the business plan
3. ✅ Plan your go-to-market strategy
4. ✅ Start building your fintech product!

---

**RAGFIN1** - Your remittance intelligence API is live! 🚀

*Quick Start Guide v1.0 | October 2025*
