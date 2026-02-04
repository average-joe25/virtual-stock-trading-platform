"""
Order management endpoints for virtual trading.
"""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from models.models import (
    User, VirtualPortfolio, Position, Order,
    OrderType, OrderSide, OrderStatus, ProductType, ExchangeCode
)
from routes.auth import get_current_user
from services.breeze_client import get_breeze_client, BreezeClient
from models.breeze_models import QuoteRequest

router = APIRouter()


# ============ SCHEMAS ============

class PlaceOrderRequest(BaseModel):
    """Request to place a virtual order."""
    portfolio_id: UUID
    stock_code: str
    exchange_code: str = "NSE"
    product_type: str = "cash"
    
    order_side: str  # buy/sell
    order_type: str = "market"  # market/limit/stop_loss
    quantity: int
    price: Optional[Decimal] = None
    trigger_price: Optional[Decimal] = None
    
    # For F&O
    expiry_date: Optional[datetime] = None
    strike_price: Optional[Decimal] = None
    option_type: Optional[str] = None


class OrderResponse(BaseModel):
    """Order response."""
    id: UUID
    stock_code: str
    exchange_code: str
    order_side: str
    order_type: str
    quantity: int
    filled_quantity: int
    price: Optional[Decimal]
    average_fill_price: Optional[Decimal]
    status: str
    placed_at: datetime
    filled_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class ModifyOrderRequest(BaseModel):
    """Request to modify an existing order."""
    quantity: Optional[int] = None
    price: Optional[Decimal] = None
    trigger_price: Optional[Decimal] = None


# ============ HELPER FUNCTIONS ============

async def get_current_price(
    stock_code: str,
    exchange_code: str,
    breeze: BreezeClient
) -> Optional[Decimal]:
    """Get current market price for a stock."""
    if breeze.is_connected:
        response = breeze.get_quotes(QuoteRequest(
            stock_code=stock_code,
            exchange_code=ExchangeCode(exchange_code),
        ))
        if response.success and response.data:
            return response.data.ltp
    
    # Fallback for demo/testing - return mock price
    return Decimal("100.00")


async def execute_market_order(
    order: Order,
    portfolio: VirtualPortfolio,
    db: AsyncSession,
    breeze: BreezeClient
):
    """Execute a market order immediately."""
    # Get current price
    current_price = await get_current_price(
        order.stock_code,
        order.exchange_code.value if hasattr(order.exchange_code, 'value') else order.exchange_code,
        breeze
    )
    
    if not current_price:
        order.status = OrderStatus.REJECTED
        return False
    
    total_value = current_price * order.quantity
    
    # Check for buy orders - sufficient funds
    if order.order_side == OrderSide.BUY:
        if portfolio.current_balance < total_value:
            order.status = OrderStatus.REJECTED
            return False
        
        portfolio.current_balance -= total_value
    
    # Execute order
    order.average_fill_price = current_price
    order.filled_quantity = order.quantity
    order.status = OrderStatus.FILLED
    order.filled_at = datetime.utcnow()
    
    # Update position
    result = await db.execute(
        select(Position)
        .where(
            Position.portfolio_id == portfolio.id,
            Position.stock_code == order.stock_code,
            Position.exchange_code == order.exchange_code,
        )
    )
    position = result.scalar_one_or_none()
    
    if order.order_side == OrderSide.BUY:
        if position:
            # Update existing position
            total_quantity = position.quantity + order.quantity
            total_cost = (position.quantity * position.average_price) + (order.quantity * current_price)
            position.average_price = total_cost / total_quantity
            position.quantity = total_quantity
            position.current_price = current_price
        else:
            # Create new position
            position = Position(
                portfolio_id=portfolio.id,
                stock_code=order.stock_code,
                exchange_code=order.exchange_code,
                product_type=order.product_type,
                quantity=order.quantity,
                average_price=current_price,
                current_price=current_price,
            )
            db.add(position)
    
    elif order.order_side == OrderSide.SELL:
        if not position or position.quantity < order.quantity:
            order.status = OrderStatus.REJECTED
            return False
        
        # Calculate P&L
        pnl = (current_price - position.average_price) * order.quantity
        position.realized_pnl += pnl
        position.quantity -= order.quantity
        portfolio.current_balance += total_value
        
        # Remove position if fully sold
        if position.quantity == 0:
            await db.delete(position)
    
    return True


# ============ ENDPOINTS ============

@router.post("", response_model=OrderResponse, status_code=status.HTTP_201_CREATED)
async def place_order(
    request: PlaceOrderRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    breeze: BreezeClient = Depends(get_breeze_client)
):
    """
    Place a new virtual order.
    Market orders are executed immediately.
    Limit orders are stored and executed when price is reached.
    """
    # Validate portfolio ownership
    result = await db.execute(
        select(VirtualPortfolio)
        .where(
            VirtualPortfolio.id == request.portfolio_id,
            VirtualPortfolio.user_id == current_user.id,
            VirtualPortfolio.is_active == True
        )
    )
    portfolio = result.scalar_one_or_none()
    
    if not portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Portfolio not found"
        )
    
    # Create order
    order = Order(
        user_id=current_user.id,
        portfolio_id=portfolio.id,
        stock_code=request.stock_code.upper(),
        exchange_code=ExchangeCode(request.exchange_code.upper()),
        product_type=ProductType(request.product_type.lower()),
        order_type=OrderType(request.order_type.lower()),
        order_side=OrderSide(request.order_side.lower()),
        quantity=request.quantity,
        price=request.price,
        trigger_price=request.trigger_price,
        expiry_date=request.expiry_date,
        strike_price=request.strike_price,
        option_type=request.option_type,
        status=OrderStatus.PENDING,
    )
    db.add(order)
    await db.flush()
    
    # Execute market orders immediately
    if order.order_type == OrderType.MARKET:
        success = await execute_market_order(order, portfolio, db, breeze)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Order execution failed. Check funds/holdings."
            )
    else:
        order.status = OrderStatus.OPEN
    
    await db.commit()
    await db.refresh(order)
    
    return OrderResponse(
        id=order.id,
        stock_code=order.stock_code,
        exchange_code=order.exchange_code.value,
        order_side=order.order_side.value,
        order_type=order.order_type.value,
        quantity=order.quantity,
        filled_quantity=order.filled_quantity,
        price=order.price,
        average_fill_price=order.average_fill_price,
        status=order.status.value,
        placed_at=order.placed_at,
        filled_at=order.filled_at,
    )


@router.get("", response_model=List[OrderResponse])
async def get_orders(
    portfolio_id: Optional[UUID] = None,
    status: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all orders for the current user.
    """
    query = (
        select(Order)
        .where(Order.user_id == current_user.id)
        .order_by(Order.placed_at.desc())
        .limit(limit)
        .offset(offset)
    )
    
    if portfolio_id:
        query = query.where(Order.portfolio_id == portfolio_id)
    
    if status:
        query = query.where(Order.status == OrderStatus(status.lower()))
    
    result = await db.execute(query)
    orders = result.scalars().all()
    
    return [
        OrderResponse(
            id=o.id,
            stock_code=o.stock_code,
            exchange_code=o.exchange_code.value,
            order_side=o.order_side.value,
            order_type=o.order_type.value,
            quantity=o.quantity,
            filled_quantity=o.filled_quantity,
            price=o.price,
            average_fill_price=o.average_fill_price,
            status=o.status.value,
            placed_at=o.placed_at,
            filled_at=o.filled_at,
        )
        for o in orders
    ]


@router.get("/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific order by ID.
    """
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id, Order.user_id == current_user.id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    return OrderResponse(
        id=order.id,
        stock_code=order.stock_code,
        exchange_code=order.exchange_code.value,
        order_side=order.order_side.value,
        order_type=order.order_type.value,
        quantity=order.quantity,
        filled_quantity=order.filled_quantity,
        price=order.price,
        average_fill_price=order.average_fill_price,
        status=order.status.value,
        placed_at=order.placed_at,
        filled_at=order.filled_at,
    )


@router.put("/{order_id}", response_model=OrderResponse)
async def modify_order(
    order_id: UUID,
    request: ModifyOrderRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Modify an open/pending order.
    Only limit orders can be modified.
    """
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id, Order.user_id == current_user.id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    if order.status not in [OrderStatus.PENDING, OrderStatus.OPEN]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending/open orders can be modified"
        )
    
    if request.quantity:
        order.quantity = request.quantity
    if request.price:
        order.price = request.price
    if request.trigger_price:
        order.trigger_price = request.trigger_price
    
    await db.commit()
    await db.refresh(order)
    
    return OrderResponse(
        id=order.id,
        stock_code=order.stock_code,
        exchange_code=order.exchange_code.value,
        order_side=order.order_side.value,
        order_type=order.order_type.value,
        quantity=order.quantity,
        filled_quantity=order.filled_quantity,
        price=order.price,
        average_fill_price=order.average_fill_price,
        status=order.status.value,
        placed_at=order.placed_at,
        filled_at=order.filled_at,
    )


@router.delete("/{order_id}")
async def cancel_order(
    order_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Cancel an open/pending order.
    """
    result = await db.execute(
        select(Order)
        .where(Order.id == order_id, Order.user_id == current_user.id)
    )
    order = result.scalar_one_or_none()
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Order not found"
        )
    
    if order.status not in [OrderStatus.PENDING, OrderStatus.OPEN]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only pending/open orders can be cancelled"
        )
    
    order.status = OrderStatus.CANCELLED
    order.cancelled_at = datetime.utcnow()
    await db.commit()
    
    return {"message": "Order cancelled successfully"}
