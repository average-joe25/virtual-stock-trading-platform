"""
SQLAlchemy database models for the Virtual Stock Trading Platform.
"""

import uuid
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional

from sqlalchemy import (
    Column, String, Float, Integer, Boolean, DateTime, 
    ForeignKey, Text, Enum as SQLEnum, JSON, Numeric
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

import sys
sys.path.append('..')
from database import Base


class OrderType(str, Enum):
    """Order type enumeration."""
    MARKET = "market"
    LIMIT = "limit"
    STOP_LOSS = "stop_loss"
    STOP_LOSS_MARKET = "stop_loss_market"


class OrderSide(str, Enum):
    """Order side enumeration."""
    BUY = "buy"
    SELL = "sell"


class OrderStatus(str, Enum):
    """Order status enumeration."""
    PENDING = "pending"
    OPEN = "open"
    FILLED = "filled"
    PARTIALLY_FILLED = "partially_filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


class ProductType(str, Enum):
    """Product type enumeration."""
    CASH = "cash"
    FUTURES = "futures"
    OPTIONS = "options"


class ExchangeCode(str, Enum):
    """Exchange code enumeration."""
    NSE = "NSE"
    BSE = "BSE"
    NFO = "NFO"
    BFO = "BFO"


class SimulationStatus(str, Enum):
    """Simulation status enumeration."""
    CREATED = "created"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


# ============ USER & AUTHENTICATION ============

class User(Base):
    """User model for API authentication."""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Breeze API credentials (encrypted)
    breeze_api_key = Column(String(500), nullable=True)
    breeze_api_secret = Column(String(500), nullable=True)
    breeze_session_token = Column(String(500), nullable=True)
    breeze_session_expiry = Column(DateTime, nullable=True)
    
    # Relationships
    portfolios = relationship("VirtualPortfolio", back_populates="user")
    orders = relationship("Order", back_populates="user")
    simulations = relationship("SimulationSession", back_populates="user")
    ml_models = relationship("MLModel", back_populates="user")


# ============ VIRTUAL PORTFOLIO ============

class VirtualPortfolio(Base):
    """Virtual portfolio for paper trading."""
    __tablename__ = "virtual_portfolios"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    name = Column(String(100), default="Default Portfolio")
    initial_balance = Column(Numeric(15, 2), default=1000000.00)
    current_balance = Column(Numeric(15, 2), default=1000000.00)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="portfolios")
    positions = relationship("Position", back_populates="portfolio")
    orders = relationship("Order", back_populates="portfolio")


class Position(Base):
    """Current holdings/positions in a portfolio."""
    __tablename__ = "positions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    portfolio_id = Column(UUID(as_uuid=True), ForeignKey("virtual_portfolios.id"), nullable=False)
    
    # Stock details
    stock_code = Column(String(50), nullable=False, index=True)
    exchange_code = Column(SQLEnum(ExchangeCode), default=ExchangeCode.NSE)
    product_type = Column(SQLEnum(ProductType), default=ProductType.CASH)
    
    # Position details
    quantity = Column(Integer, default=0)
    average_price = Column(Numeric(15, 4), default=0)
    current_price = Column(Numeric(15, 4), default=0)
    realized_pnl = Column(Numeric(15, 2), default=0)
    unrealized_pnl = Column(Numeric(15, 2), default=0)
    
    # For F&O
    expiry_date = Column(DateTime, nullable=True)
    strike_price = Column(Numeric(15, 2), nullable=True)
    option_type = Column(String(10), nullable=True)  # call/put
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    portfolio = relationship("VirtualPortfolio", back_populates="positions")


# ============ ORDERS ============

class Order(Base):
    """Orders placed in virtual trading."""
    __tablename__ = "orders"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    portfolio_id = Column(UUID(as_uuid=True), ForeignKey("virtual_portfolios.id"), nullable=False)
    simulation_id = Column(UUID(as_uuid=True), ForeignKey("simulation_sessions.id"), nullable=True)
    
    # Order details
    stock_code = Column(String(50), nullable=False, index=True)
    exchange_code = Column(SQLEnum(ExchangeCode), default=ExchangeCode.NSE)
    product_type = Column(SQLEnum(ProductType), default=ProductType.CASH)
    
    order_type = Column(SQLEnum(OrderType), default=OrderType.MARKET)
    order_side = Column(SQLEnum(OrderSide), nullable=False)
    
    quantity = Column(Integer, nullable=False)
    filled_quantity = Column(Integer, default=0)
    price = Column(Numeric(15, 4), nullable=True)  # For limit orders
    trigger_price = Column(Numeric(15, 4), nullable=True)  # For stop-loss
    average_fill_price = Column(Numeric(15, 4), nullable=True)
    
    status = Column(SQLEnum(OrderStatus), default=OrderStatus.PENDING)
    
    # F&O specific
    expiry_date = Column(DateTime, nullable=True)
    strike_price = Column(Numeric(15, 2), nullable=True)
    option_type = Column(String(10), nullable=True)
    
    # Timestamps
    placed_at = Column(DateTime, default=datetime.utcnow)
    filled_at = Column(DateTime, nullable=True)
    cancelled_at = Column(DateTime, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="orders")
    portfolio = relationship("VirtualPortfolio", back_populates="orders")
    simulation = relationship("SimulationSession", back_populates="orders")


# ============ HISTORICAL DATA CACHE ============

class HistoricalData(Base):
    """Cached historical market data."""
    __tablename__ = "historical_data"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Stock identification
    stock_code = Column(String(50), nullable=False, index=True)
    exchange_code = Column(SQLEnum(ExchangeCode), default=ExchangeCode.NSE)
    product_type = Column(SQLEnum(ProductType), default=ProductType.CASH)
    
    # Time period
    interval = Column(String(20), nullable=False)  # 1minute, 5minute, 30minute, 1day
    timestamp = Column(DateTime, nullable=False, index=True)
    
    # OHLCV data
    open = Column(Numeric(15, 4), nullable=False)
    high = Column(Numeric(15, 4), nullable=False)
    low = Column(Numeric(15, 4), nullable=False)
    close = Column(Numeric(15, 4), nullable=False)
    volume = Column(Integer, nullable=False)
    open_interest = Column(Integer, nullable=True)
    
    # F&O specific
    expiry_date = Column(DateTime, nullable=True)
    strike_price = Column(Numeric(15, 2), nullable=True)
    option_type = Column(String(10), nullable=True)
    
    # Metadata
    fetched_at = Column(DateTime, default=datetime.utcnow)
    
    class Meta:
        unique_together = ['stock_code', 'exchange_code', 'interval', 'timestamp']


# ============ SIMULATION ============

class SimulationSession(Base):
    """Simulation session for backtesting."""
    __tablename__ = "simulation_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    name = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    
    # Simulation parameters
    simulation_date = Column(DateTime, nullable=False)  # Historical date to simulate
    stock_codes = Column(JSON, nullable=False)  # List of stocks in simulation
    start_time = Column(String(10), default="09:15")  # Market open
    end_time = Column(String(10), default="15:30")  # Market close
    speed_multiplier = Column(Float, default=1.0)  # 1x, 2x, 10x speed
    
    # Capital
    initial_capital = Column(Numeric(15, 2), default=1000000.00)
    final_capital = Column(Numeric(15, 2), nullable=True)
    
    # Results
    total_trades = Column(Integer, default=0)
    winning_trades = Column(Integer, default=0)
    losing_trades = Column(Integer, default=0)
    total_pnl = Column(Numeric(15, 2), default=0)
    max_drawdown = Column(Numeric(15, 2), default=0)
    
    # Status
    status = Column(SQLEnum(SimulationStatus), default=SimulationStatus.CREATED)
    current_tick = Column(Integer, default=0)
    total_ticks = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Model used (optional)
    ml_model_id = Column(UUID(as_uuid=True), ForeignKey("ml_models.id"), nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="simulations")
    orders = relationship("Order", back_populates="simulation")
    ml_model = relationship("MLModel", back_populates="simulations")


# ============ ML MODELS ============

class MLModel(Base):
    """Trained ML model metadata."""
    __tablename__ = "ml_models"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    model_type = Column(String(50), nullable=False)  # random_forest, xgboost, lstm, etc.
    
    # Training configuration
    features = Column(JSON, nullable=True)  # List of features used
    hyperparameters = Column(JSON, nullable=True)
    training_data_start = Column(DateTime, nullable=True)
    training_data_end = Column(DateTime, nullable=True)
    
    # Performance metrics
    accuracy = Column(Float, nullable=True)
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    sharpe_ratio = Column(Float, nullable=True)
    
    # Storage
    model_path = Column(String(500), nullable=True)  # Path to saved model file
    
    # Status
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="ml_models")
    simulations = relationship("SimulationSession", back_populates="ml_model")


# ============ TRAINING JOBS ============

class TrainingJob(Base):
    """Background training job tracking."""
    __tablename__ = "training_jobs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    
    # Job configuration
    model_type = Column(String(50), nullable=False)
    features = Column(JSON, nullable=True)
    hyperparameters = Column(JSON, nullable=True)
    stock_codes = Column(JSON, nullable=True)
    training_data_start = Column(DateTime, nullable=True)
    training_data_end = Column(DateTime, nullable=True)
    
    # Status
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    progress = Column(Float, default=0.0)  # 0-100
    error_message = Column(Text, nullable=True)
    
    # Result
    ml_model_id = Column(UUID(as_uuid=True), ForeignKey("ml_models.id"), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
