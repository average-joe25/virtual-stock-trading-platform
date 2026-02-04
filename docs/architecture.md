# System Architecture

## Overview

The Virtual Stock Trading Platform follows a modern microservices-inspired architecture with clear separation between frontend, backend, and external services.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT LAYER                                  │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     Next.js 15 Dashboard                            │   │
│  │  ┌─────────┐ ┌──────────┐ ┌────────┐ ┌────────────┐ ┌─────────────┐ │   │
│  │  │Dashboard│ │Portfolio │ │ Orders │ │ Simulation │ │  Training   │ │   │
│  │  └─────────┘ └──────────┘ └────────┘ └────────────┘ └─────────────┘ │   │
│  │                          React Query + API Client                   │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      │ HTTP/REST + WebSocket
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                              API LAYER                                       │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                        FastAPI Backend                                │   │
│  │  ┌────────┐ ┌───────────┐ ┌────────┐ ┌───────────┐ ┌─────────────┐  │   │
│  │  │  Auth  │ │ Portfolio │ │ Orders │ │Market Data│ │  Training   │  │   │
│  │  │ Router │ │  Router   │ │ Router │ │  Router   │ │   Router    │  │   │
│  │  └────────┘ └───────────┘ └────────┘ └───────────┘ └─────────────┘  │   │
│  │  ┌────────────────────┐  ┌────────────────────────────────────────┐ │   │
│  │  │  Simulation Router │  │              Health Router              │ │   │
│  │  └────────────────────┘  └────────────────────────────────────────┘ │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           SERVICE LAYER                                      │
│  ┌────────────────────┐  ┌───────────────────┐  ┌────────────────────────┐ │
│  │   Breeze Client    │  │ Simulation Engine │  │   Training Service     │ │
│  │ ─────────────────  │  │ ────────────────  │  │ ────────────────────── │ │
│  │ • Session Mgmt     │  │ • Tick Replay     │  │ • Feature Engineering  │ │
│  │ • Historical Data  │  │ • Order Matching  │  │ • Model Training       │ │
│  │ • Real-time Quotes │  │ • P&L Calculation │  │ • Backtesting          │ │
│  │ • WebSocket Stream │  │ • Results Export  │  │ • Model Storage        │ │
│  └────────────────────┘  └───────────────────┘  └────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                            DATA LAYER                                        │
│  ┌────────────────────────────────┐  ┌────────────────────────────────────┐│
│  │         PostgreSQL              │  │              Redis                 ││
│  │  ───────────────────────────    │  │  ──────────────────────────────   ││
│  │  • Users & Authentication       │  │  • Session Cache                  ││
│  │  • Portfolios & Positions       │  │  • Rate Limiting                  ││
│  │  • Orders & Transactions        │  │  • Real-time Tick Buffer          ││
│  │  • Historical Data Cache        │  │  • Pub/Sub for WebSocket          ││
│  │  • Simulation Sessions          │  │                                    ││
│  │  • ML Models & Training Jobs    │  │                                    ││
│  └────────────────────────────────┘  └────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         EXTERNAL SERVICES                                    │
│  ┌────────────────────────────────────────────────────────────────────────┐│
│  │                        ICICI Breeze API                                 ││
│  │  ──────────────────────────────────────────────────────────────────    ││
│  │  • OAuth Authentication          • Historical OHLCV Data               ││
│  │  • Real-time Market Data         • Option Chain Data                   ││
│  │  • WebSocket Streaming           • Portfolio & Orders (Live Trading)   ││
│  └────────────────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────┘
```

## Component Details

### Frontend (Next.js 15)

| Component | Purpose |
|-----------|---------|
| **App Router** | File-based routing with React Server Components |
| **React Query** | Server state management, caching, and synchronization |
| **Recharts** | Interactive charts for market data visualization |
| **Tailwind CSS** | Dark theme styling with glass morphism effects |

### Backend (FastAPI)

| Module | Responsibility |
|--------|---------------|
| **Auth** | JWT token generation, user management, Breeze connection |
| **Portfolio** | CRUD operations for portfolios, positions, balances |
| **Orders** | Order placement, execution, modification, cancellation |
| **Market Data** | Historical data fetching, quotes, option chains |
| **Simulation** | Tick-by-tick replay, order matching, P&L tracking |
| **Training** | Feature engineering, model training, evaluation |
| **Health** | System monitoring, connectivity checks |

### Data Models

```
┌──────────────┐     ┌─────────────────────┐     ┌──────────────────┐
│     User     │────▶│  VirtualPortfolio   │────▶│     Position     │
│──────────────│     │─────────────────────│     │──────────────────│
│ id           │     │ id                  │     │ id               │
│ email        │     │ user_id             │     │ portfolio_id     │
│ username     │     │ name                │     │ stock_code       │
│ password     │     │ initial_balance     │     │ quantity         │
│ breeze_*     │     │ current_balance     │     │ average_price    │
└──────────────┘     └─────────────────────┘     └──────────────────┘
       │                       │
       │                       ▼
       │              ┌──────────────────┐
       │              │      Order       │
       │              │──────────────────│
       │              │ id               │
       │              │ portfolio_id     │
       │              │ stock_code       │
       │              │ order_type       │
       │              │ order_side       │
       │              │ quantity         │
       │              │ status           │
       │              └──────────────────┘
       │
       ├─────────────────────────────────────┐
       │                                     │
       ▼                                     ▼
┌──────────────────┐              ┌──────────────────┐
│SimulationSession │              │     MLModel      │
│──────────────────│              │──────────────────│
│ id               │              │ id               │
│ user_id          │              │ user_id          │
│ simulation_date  │              │ name             │
│ stock_codes[]    │              │ model_type       │
│ speed_multiplier │              │ features[]       │
│ status           │              │ accuracy         │
│ total_pnl        │              │ model_path       │
└──────────────────┘              └──────────────────┘
```

## Data Flow

### Order Execution Flow

```
User places order
        │
        ▼
┌───────────────────┐
│  Validate Order   │
│  (funds, qty)     │
└───────────────────┘
        │
        ▼
┌───────────────────┐     ┌───────────────────┐
│   Market Order?   │─Yes─▶│ Fetch Current     │
│                   │      │ Price via Breeze  │
└───────────────────┘      └───────────────────┘
        │ No                       │
        ▼                          ▼
┌───────────────────┐     ┌───────────────────┐
│  Add to Pending   │     │  Execute Order    │
│  Orders Queue     │     │  Update Position  │
└───────────────────┘     │  Update Balance   │
                          └───────────────────┘
```

### Simulation Flow

```
Select Date + Stocks
        │
        ▼
┌───────────────────┐
│ Load Historical   │
│ Data for Date     │
└───────────────────┘
        │
        ▼
┌───────────────────────────────────┐
│         Tick-by-Tick Loop         │◀──┐
│  ─────────────────────────────    │   │
│  1. Emit current prices           │   │
│  2. Check pending orders          │   │
│  3. Execute matched orders        │   │
│  4. Update positions & P&L        │   │
│  5. Record equity curve           │   │
└───────────────────────────────────┘   │
        │                               │
        ▼                               │
   End of session? ─────No──────────────┘
        │
        Yes
        ▼
┌───────────────────┐
│ Calculate Final   │
│ Results & Metrics │
└───────────────────┘
```

## Security

| Layer | Mechanism |
|-------|-----------|
| **Authentication** | JWT tokens with expiration |
| **Password Storage** | bcrypt hashing |
| **API Keys** | Encrypted storage for Breeze credentials |
| **CORS** | Restricted origins in production |
| **Rate Limiting** | Redis-based request throttling |

## Scalability Considerations

- **Async I/O**: FastAPI with async SQLAlchemy for non-blocking operations
- **Connection Pooling**: PostgreSQL connection pool with configurable limits
- **Caching**: Redis for session data and frequently accessed market data
- **Background Tasks**: FastAPI BackgroundTasks for training jobs (Celery for production)
- **Stateless Design**: JWT authentication enables horizontal scaling
