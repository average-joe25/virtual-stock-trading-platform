"""
Portfolio management endpoints.
"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from database import get_db
from models.models import User, VirtualPortfolio, Position, Order, OrderStatus
from routes.auth import get_current_user

router = APIRouter()


# ============ SCHEMAS ============

class PortfolioCreate(BaseModel):
    """Create portfolio request."""
    name: str
    initial_balance: Decimal = Decimal("1000000.00")


class PortfolioResponse(BaseModel):
    """Portfolio response."""
    id: UUID
    name: str
    initial_balance: Decimal
    current_balance: Decimal
    is_active: bool
    created_at: datetime
    total_pnl: Optional[Decimal] = None
    total_pnl_percent: Optional[Decimal] = None
    
    class Config:
        from_attributes = True


class PositionResponse(BaseModel):
    """Position response."""
    id: UUID
    stock_code: str
    exchange_code: str
    product_type: str
    quantity: int
    average_price: Decimal
    current_price: Decimal
    realized_pnl: Decimal
    unrealized_pnl: Decimal
    expiry_date: Optional[datetime] = None
    strike_price: Optional[Decimal] = None
    option_type: Optional[str] = None
    
    class Config:
        from_attributes = True


class TransactionResponse(BaseModel):
    """Transaction (order) history response."""
    id: UUID
    stock_code: str
    order_side: str
    order_type: str
    quantity: int
    price: Optional[Decimal]
    average_fill_price: Optional[Decimal]
    status: str
    placed_at: datetime
    filled_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class PortfolioSummary(BaseModel):
    """Portfolio summary with totals."""
    portfolio_id: UUID
    portfolio_name: str
    initial_capital: Decimal
    current_capital: Decimal
    invested_value: Decimal
    current_value: Decimal
    total_pnl: Decimal
    total_pnl_percent: Decimal
    day_pnl: Decimal
    total_positions: int


# ============ ENDPOINTS ============

@router.get("", response_model=List[PortfolioResponse])
async def get_portfolios(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all portfolios for the current user.
    """
    result = await db.execute(
        select(VirtualPortfolio)
        .where(VirtualPortfolio.user_id == current_user.id)
        .order_by(VirtualPortfolio.created_at.desc())
    )
    portfolios = result.scalars().all()
    
    response = []
    for p in portfolios:
        total_pnl = p.current_balance - p.initial_balance
        total_pnl_percent = (total_pnl / p.initial_balance * 100) if p.initial_balance > 0 else Decimal("0")
        
        response.append(PortfolioResponse(
            id=p.id,
            name=p.name,
            initial_balance=p.initial_balance,
            current_balance=p.current_balance,
            is_active=p.is_active,
            created_at=p.created_at,
            total_pnl=total_pnl,
            total_pnl_percent=total_pnl_percent,
        ))
    
    return response


@router.post("", response_model=PortfolioResponse, status_code=status.HTTP_201_CREATED)
async def create_portfolio(
    portfolio_data: PortfolioCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new virtual portfolio.
    """
    portfolio = VirtualPortfolio(
        user_id=current_user.id,
        name=portfolio_data.name,
        initial_balance=portfolio_data.initial_balance,
        current_balance=portfolio_data.initial_balance,
    )
    db.add(portfolio)
    await db.commit()
    await db.refresh(portfolio)
    
    return PortfolioResponse(
        id=portfolio.id,
        name=portfolio.name,
        initial_balance=portfolio.initial_balance,
        current_balance=portfolio.current_balance,
        is_active=portfolio.is_active,
        created_at=portfolio.created_at,
        total_pnl=Decimal("0"),
        total_pnl_percent=Decimal("0"),
    )


@router.get("/{portfolio_id}", response_model=PortfolioResponse)
async def get_portfolio(
    portfolio_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific portfolio by ID.
    """
    result = await db.execute(
        select(VirtualPortfolio)
        .where(
            VirtualPortfolio.id == portfolio_id,
            VirtualPortfolio.user_id == current_user.id
        )
    )
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    
    total_pnl = portfolio.current_balance - portfolio.initial_balance
    total_pnl_percent = (total_pnl / portfolio.initial_balance * 100) if portfolio.initial_balance > 0 else Decimal("0")
    
    return PortfolioResponse(
        id=portfolio.id,
        name=portfolio.name,
        initial_balance=portfolio.initial_balance,
        current_balance=portfolio.current_balance,
        is_active=portfolio.is_active,
        created_at=portfolio.created_at,
        total_pnl=total_pnl,
        total_pnl_percent=total_pnl_percent,
    )


@router.get("/{portfolio_id}/summary", response_model=PortfolioSummary)
async def get_portfolio_summary(
    portfolio_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed portfolio summary with positions value.
    """
    result = await db.execute(
        select(VirtualPortfolio)
        .where(
            VirtualPortfolio.id == portfolio_id,
            VirtualPortfolio.user_id == current_user.id
        )
        .options(selectinload(VirtualPortfolio.positions))
    )
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    
    # Calculate values from positions
    invested_value = sum(p.quantity * p.average_price for p in portfolio.positions if p.quantity > 0)
    current_value = sum(p.quantity * p.current_price for p in portfolio.positions if p.quantity > 0)
    total_pnl = portfolio.current_balance - portfolio.initial_balance
    total_pnl_percent = (total_pnl / portfolio.initial_balance * 100) if portfolio.initial_balance > 0 else Decimal("0")
    
    return PortfolioSummary(
        portfolio_id=portfolio.id,
        portfolio_name=portfolio.name,
        initial_capital=portfolio.initial_balance,
        current_capital=portfolio.current_balance,
        invested_value=invested_value,
        current_value=current_value,
        total_pnl=total_pnl,
        total_pnl_percent=total_pnl_percent,
        day_pnl=Decimal("0"),  # Would need historical tracking
        total_positions=len([p for p in portfolio.positions if p.quantity > 0]),
    )


@router.get("/positions", response_model=List[PositionResponse])
async def get_positions(
    portfolio_id: Optional[UUID] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all positions, optionally filtered by portfolio.
    """
    query = (
        select(Position)
        .join(VirtualPortfolio)
        .where(VirtualPortfolio.user_id == current_user.id)
    )
    
    if portfolio_id:
        query = query.where(Position.portfolio_id == portfolio_id)
    
    result = await db.execute(query)
    positions = result.scalars().all()
    
    return [
        PositionResponse(
            id=p.id,
            stock_code=p.stock_code,
            exchange_code=p.exchange_code.value if hasattr(p.exchange_code, 'value') else str(p.exchange_code),
            product_type=p.product_type.value if hasattr(p.product_type, 'value') else str(p.product_type),
            quantity=p.quantity,
            average_price=p.average_price,
            current_price=p.current_price,
            realized_pnl=p.realized_pnl,
            unrealized_pnl=p.unrealized_pnl,
            expiry_date=p.expiry_date,
            strike_price=p.strike_price,
            option_type=p.option_type,
        )
        for p in positions
    ]


@router.get("/history", response_model=List[TransactionResponse])
async def get_transaction_history(
    portfolio_id: Optional[UUID] = None,
    limit: int = 50,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get transaction (order) history.
    """
    query = (
        select(Order)
        .where(Order.user_id == current_user.id)
        .where(Order.status.in_([OrderStatus.FILLED, OrderStatus.PARTIALLY_FILLED]))
        .order_by(Order.placed_at.desc())
        .limit(limit)
        .offset(offset)
    )
    
    if portfolio_id:
        query = query.where(Order.portfolio_id == portfolio_id)
    
    result = await db.execute(query)
    orders = result.scalars().all()
    
    return [
        TransactionResponse(
            id=o.id,
            stock_code=o.stock_code,
            order_side=o.order_side.value if hasattr(o.order_side, 'value') else str(o.order_side),
            order_type=o.order_type.value if hasattr(o.order_type, 'value') else str(o.order_type),
            quantity=o.quantity,
            price=o.price,
            average_fill_price=o.average_fill_price,
            status=o.status.value if hasattr(o.status, 'value') else str(o.status),
            placed_at=o.placed_at,
            filled_at=o.filled_at,
        )
        for o in orders
    ]


@router.delete("/{portfolio_id}")
async def delete_portfolio(
    portfolio_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a portfolio (soft delete - marks as inactive).
    """
    result = await db.execute(
        select(VirtualPortfolio)
        .where(
            VirtualPortfolio.id == portfolio_id,
            VirtualPortfolio.user_id == current_user.id
        )
    )
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    
    portfolio.is_active = False
    await db.commit()
    
    return {"message": "Portfolio deleted successfully"}
