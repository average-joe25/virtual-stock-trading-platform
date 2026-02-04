# Virtual Stock Trading Platform

A comprehensive virtual trading platform with ICICI Breeze API integration, historical simulation engine, and ML model training capabilities.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![Next.js](https://img.shields.io/badge/next.js-15-black.svg)

## Features

- **Virtual Trading** - Paper trade with ₹10,00,000 virtual capital
- **ICICI Breeze Integration** - Real-time market data via Breeze API
- **Historical Simulation** - Backtest strategies on historical data with tick-by-tick replay
- **ML Model Training** - Train and evaluate trading models with technical indicators
- **Real-time Dashboard** - Monitor portfolio, orders, and market data

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | FastAPI, SQLAlchemy, PostgreSQL, Redis |
| Frontend | Next.js 15, React 19, Tailwind CSS, Recharts |
| API Integration | ICICI Breeze Connect |
| Authentication | JWT (python-jose) |

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- PostgreSQL 15+
- Redis 7+
- ICICI Direct account with API access

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/stock-virtual-trading.git
cd stock-virtual-trading

# Backend setup
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Frontend setup
cd ../frontend
npm install
```

### Configuration

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your credentials
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/trading
REDIS_URL=redis://localhost:6379/0
BREEZE_API_KEY=your_api_key
BREEZE_API_SECRET=your_api_secret
JWT_SECRET=your-secure-secret
```

### Running

```bash
# Terminal 1: Start backend
cd backend
uvicorn main:app --reload --port 8000

# Terminal 2: Start frontend
cd frontend
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

## Project Structure

```
stock-virtual-trading/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── database.py          # Database setup
│   ├── models/              # SQLAlchemy models
│   ├── services/            # Business logic
│   └── routes/              # API endpoints
├── frontend/
│   ├── src/app/             # Next.js pages
│   ├── src/components/      # React components
│   └── src/lib/             # Utilities
└── docs/
    └── architecture.md      # System architecture
```

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `POST /api/auth/register` | User registration |
| `POST /api/auth/login` | JWT authentication |
| `GET /api/portfolio` | Get portfolios |
| `POST /api/orders` | Place order |
| `GET /api/market/historical` | Historical data |
| `POST /api/simulation` | Create simulation |
| `POST /api/training/start` | Start ML training |
| `GET /api/health` | System health |

## ICICI Breeze Setup

1. Register at [api.icicidirect.com](https://api.icicidirect.com/)
2. Create an API application
3. Generate API key and secret
4. Add credentials to `.env`
5. Login to ICICI Direct web and copy session token

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

MIT License - see [LICENSE](LICENSE) for details
