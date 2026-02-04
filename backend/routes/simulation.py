"""
Simulation endpoints for historical backtesting.
"""

import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
from typing import List, Optional, Dict, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from models.models import (
    User, VirtualPortfolio, Order, SimulationSession, MLModel,
    SimulationStatus, OrderType, OrderSide, OrderStatus, ExchangeCode, ProductType
)
from routes.auth import get_current_user

router = APIRouter()


# ============ SCHEMAS ============

class SimulationCreateRequest(BaseModel):
    """Request to create a new simulation."""
    name: Optional[str] = None
    description: Optional[str] = None
    simulation_date: datetime  # The historical date to simulate
    stock_codes: List[str]
    start_time: str = "09:15"
    end_time: str = "15:30"
    speed_multiplier: float = 1.0  # 1x, 10x, 100x
    initial_capital: Decimal = Decimal("1000000.00")
    ml_model_id: Optional[UUID] = None


class SimulationResponse(BaseModel):
    """Simulation session response."""
    id: UUID
    name: Optional[str]
    simulation_date: datetime
    stock_codes: List[str]
    status: str
    current_tick: int
    total_ticks: int
    initial_capital: Decimal
    final_capital: Optional[Decimal]
    total_pnl: Decimal
    total_trades: int
    winning_trades: int
    losing_trades: int
    max_drawdown: Decimal
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class SimulationOrderRequest(BaseModel):
    """Order request during simulation."""
    stock_code: str
    order_side: str
    order_type: str = "market"
    quantity: int
    price: Optional[Decimal] = None


class SimulationTickData(BaseModel):
    """Real-time tick data during simulation."""
    tick_number: int
    timestamp: datetime
    prices: Dict[str, dict]
    portfolio_value: Decimal
    unrealized_pnl: Decimal
    positions: List[dict]


class AvailableDatesResponse(BaseModel):
    """Available dates for simulation."""
    dates: List[str]
    stock_code: str


class SimulationResultsResponse(BaseModel):
    """Detailed simulation results."""
    simulation_id: UUID
    summary: dict
    trades: List[dict]
    equity_curve: List[dict]
    metrics: dict


# ============ IN-MEMORY SIMULATION STATE ============

# Store active simulations in memory (in production, use Redis)
active_simulations: Dict[str, dict] = {}


# ============ ENDPOINTS ============

@router.get("/available-dates", response_model=AvailableDatesResponse)
async def get_available_dates(
    stock_code: str,
    from_date: Optional[datetime] = None,
    to_date: Optional[datetime] = None,
):
    """
    Get dates with available historical data for simulation.
    """
    # In production, would query cached historical data
    from_date = from_date or datetime.now() - timedelta(days=365)
    to_date = to_date or datetime.now() - timedelta(days=1)
    
    dates = []
    current = from_date
    while current <= to_date:
        # Skip weekends
        if current.weekday() < 5:
            dates.append(current.strftime("%Y-%m-%d"))
        current += timedelta(days=1)
    
    return AvailableDatesResponse(
        dates=dates[-30:],  # Return last 30 trading days
        stock_code=stock_code.upper(),
    )


@router.post("", response_model=SimulationResponse, status_code=status.HTTP_201_CREATED)
async def create_simulation(
    request: SimulationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new simulation session.
    """
    # Validate ML model if provided
    if request.ml_model_id:
        result = await db.execute(
            select(MLModel)
            .where(MLModel.id == request.ml_model_id, MLModel.user_id == current_user.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="ML model not found"
            )
    
    # Create simulation
    simulation = SimulationSession(
        user_id=current_user.id,
        name=request.name or f"Simulation {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        description=request.description,
        simulation_date=request.simulation_date,
        stock_codes=[s.upper() for s in request.stock_codes],
        start_time=request.start_time,
        end_time=request.end_time,
        speed_multiplier=request.speed_multiplier,
        initial_capital=request.initial_capital,
        ml_model_id=request.ml_model_id,
        status=SimulationStatus.CREATED,
        total_ticks=calculate_total_ticks(request.start_time, request.end_time),
    )
    db.add(simulation)
    await db.commit()
    await db.refresh(simulation)
    
    return simulation_to_response(simulation)


@router.post("/{simulation_id}/start", response_model=SimulationResponse)
async def start_simulation(
    simulation_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Start a simulation session.
    """
    result = await db.execute(
        select(SimulationSession)
        .where(SimulationSession.id == simulation_id, SimulationSession.user_id == current_user.id)
    )
    simulation = result.scalar_one_or_none()
    
    if not simulation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    
    if simulation.status != SimulationStatus.CREATED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Simulation already started")
    
    # Update status
    simulation.status = SimulationStatus.RUNNING
    simulation.started_at = datetime.utcnow()
    await db.commit()
    
    # Initialize simulation state
    active_simulations[str(simulation_id)] = {
        "simulation": simulation,
        "current_tick": 0,
        "positions": {},
        "cash": float(simulation.initial_capital),
        "trades": [],
        "equity_curve": [],
    }
    
    # Start background simulation
    background_tasks.add_task(run_simulation, str(simulation_id))
    
    await db.refresh(simulation)
    return simulation_to_response(simulation)


@router.post("/{simulation_id}/pause")
async def pause_simulation(
    simulation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Pause a running simulation.
    """
    result = await db.execute(
        select(SimulationSession)
        .where(SimulationSession.id == simulation_id, SimulationSession.user_id == current_user.id)
    )
    simulation = result.scalar_one_or_none()
    
    if not simulation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    
    if simulation.status != SimulationStatus.RUNNING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Simulation is not running")
    
    simulation.status = SimulationStatus.PAUSED
    await db.commit()
    
    return {"message": "Simulation paused"}


@router.post("/{simulation_id}/resume")
async def resume_simulation(
    simulation_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Resume a paused simulation.
    """
    result = await db.execute(
        select(SimulationSession)
        .where(SimulationSession.id == simulation_id, SimulationSession.user_id == current_user.id)
    )
    simulation = result.scalar_one_or_none()
    
    if not simulation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    
    if simulation.status != SimulationStatus.PAUSED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Simulation is not paused")
    
    simulation.status = SimulationStatus.RUNNING
    await db.commit()
    
    # Resume background simulation
    background_tasks.add_task(run_simulation, str(simulation_id))
    
    return {"message": "Simulation resumed"}


@router.get("/{simulation_id}", response_model=SimulationResponse)
async def get_simulation(
    simulation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get simulation status and details.
    """
    result = await db.execute(
        select(SimulationSession)
        .where(SimulationSession.id == simulation_id, SimulationSession.user_id == current_user.id)
    )
    simulation = result.scalar_one_or_none()
    
    if not simulation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    
    return simulation_to_response(simulation)


@router.get("/{simulation_id}/tick", response_model=SimulationTickData)
async def get_current_tick(
    simulation_id: UUID,
    current_user: User = Depends(get_current_user),
):
    """
    Get current tick data for a running simulation.
    """
    sim_state = active_simulations.get(str(simulation_id))
    
    if not sim_state:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not active")
    
    return SimulationTickData(
        tick_number=sim_state["current_tick"],
        timestamp=datetime.utcnow(),
        prices=sim_state.get("current_prices", {}),
        portfolio_value=Decimal(str(sim_state["cash"])),
        unrealized_pnl=Decimal("0"),
        positions=[],
    )


@router.post("/{simulation_id}/order")
async def place_simulation_order(
    simulation_id: UUID,
    request: SimulationOrderRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Place an order during simulation.
    """
    sim_state = active_simulations.get(str(simulation_id))
    
    if not sim_state:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not active")
    
    result = await db.execute(
        select(SimulationSession)
        .where(SimulationSession.id == simulation_id, SimulationSession.user_id == current_user.id)
    )
    simulation = result.scalar_one_or_none()
    
    if not simulation or simulation.status != SimulationStatus.RUNNING:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Simulation not running")
    
    # Get current price from simulation state
    current_prices = sim_state.get("current_prices", {})
    stock_price = current_prices.get(request.stock_code.upper(), {}).get("ltp", 100)
    
    # Execute order in simulation
    order_value = stock_price * request.quantity
    
    if request.order_side.lower() == "buy":
        if sim_state["cash"] < order_value:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient funds")
        
        sim_state["cash"] -= order_value
        stock_code = request.stock_code.upper()
        if stock_code not in sim_state["positions"]:
            sim_state["positions"][stock_code] = {"quantity": 0, "avg_price": 0}
        
        pos = sim_state["positions"][stock_code]
        total_qty = pos["quantity"] + request.quantity
        pos["avg_price"] = (pos["quantity"] * pos["avg_price"] + order_value) / total_qty
        pos["quantity"] = total_qty
    
    elif request.order_side.lower() == "sell":
        stock_code = request.stock_code.upper()
        pos = sim_state["positions"].get(stock_code)
        
        if not pos or pos["quantity"] < request.quantity:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Insufficient holdings")
        
        sim_state["cash"] += order_value
        pnl = (stock_price - pos["avg_price"]) * request.quantity
        pos["quantity"] -= request.quantity
        
        if pos["quantity"] == 0:
            del sim_state["positions"][stock_code]
        
        sim_state["trades"].append({
            "stock_code": stock_code,
            "pnl": pnl,
            "quantity": request.quantity,
            "price": stock_price,
        })
    
    # Create order record
    order = Order(
        user_id=current_user.id,
        portfolio_id=None,  # Simulation order
        simulation_id=simulation_id,
        stock_code=request.stock_code.upper(),
        exchange_code=ExchangeCode.NSE,
        product_type=ProductType.CASH,
        order_type=OrderType(request.order_type.lower()),
        order_side=OrderSide(request.order_side.lower()),
        quantity=request.quantity,
        price=request.price,
        average_fill_price=Decimal(str(stock_price)),
        filled_quantity=request.quantity,
        status=OrderStatus.FILLED,
        filled_at=datetime.utcnow(),
    )
    db.add(order)
    await db.commit()
    
    return {
        "success": True,
        "order_id": str(order.id),
        "fill_price": stock_price,
        "remaining_cash": sim_state["cash"],
    }


@router.get("/{simulation_id}/results", response_model=SimulationResultsResponse)
async def get_simulation_results(
    simulation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed simulation results after completion.
    """
    result = await db.execute(
        select(SimulationSession)
        .where(SimulationSession.id == simulation_id, SimulationSession.user_id == current_user.id)
    )
    simulation = result.scalar_one_or_none()
    
    if not simulation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Simulation not found")
    
    # Get orders from simulation
    orders_result = await db.execute(
        select(Order)
        .where(Order.simulation_id == simulation_id)
        .order_by(Order.placed_at)
    )
    orders = orders_result.scalars().all()
    
    trades = [
        {
            "stock_code": o.stock_code,
            "side": o.order_side.value,
            "quantity": o.quantity,
            "price": float(o.average_fill_price) if o.average_fill_price else 0,
            "timestamp": o.filled_at.isoformat() if o.filled_at else None,
        }
        for o in orders
    ]
    
    return SimulationResultsResponse(
        simulation_id=simulation_id,
        summary={
            "initial_capital": float(simulation.initial_capital),
            "final_capital": float(simulation.final_capital) if simulation.final_capital else 0,
            "total_pnl": float(simulation.total_pnl),
            "total_trades": simulation.total_trades,
            "winning_trades": simulation.winning_trades,
            "losing_trades": simulation.losing_trades,
            "win_rate": (simulation.winning_trades / simulation.total_trades * 100) if simulation.total_trades > 0 else 0,
        },
        trades=trades,
        equity_curve=[],  # Would be populated from simulation history
        metrics={
            "max_drawdown": float(simulation.max_drawdown),
            "sharpe_ratio": 0,
            "sortino_ratio": 0,
        },
    )


@router.get("", response_model=List[SimulationResponse])
async def get_simulations(
    status: Optional[str] = None,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all simulations for the current user.
    """
    query = (
        select(SimulationSession)
        .where(SimulationSession.user_id == current_user.id)
        .order_by(SimulationSession.created_at.desc())
        .limit(limit)
    )
    
    if status:
        query = query.where(SimulationSession.status == SimulationStatus(status.lower()))
    
    result = await db.execute(query)
    simulations = result.scalars().all()
    
    return [simulation_to_response(s) for s in simulations]


# ============ HELPER FUNCTIONS ============

def calculate_total_ticks(start_time: str, end_time: str) -> int:
    """Calculate total ticks for a trading session."""
    start = datetime.strptime(start_time, "%H:%M")
    end = datetime.strptime(end_time, "%H:%M")
    minutes = (end - start).seconds // 60
    return minutes  # One tick per minute


def simulation_to_response(simulation: SimulationSession) -> SimulationResponse:
    """Convert simulation model to response."""
    return SimulationResponse(
        id=simulation.id,
        name=simulation.name,
        simulation_date=simulation.simulation_date,
        stock_codes=simulation.stock_codes,
        status=simulation.status.value,
        current_tick=simulation.current_tick,
        total_ticks=simulation.total_ticks,
        initial_capital=simulation.initial_capital,
        final_capital=simulation.final_capital,
        total_pnl=simulation.total_pnl,
        total_trades=simulation.total_trades,
        winning_trades=simulation.winning_trades,
        losing_trades=simulation.losing_trades,
        max_drawdown=simulation.max_drawdown,
        created_at=simulation.created_at,
        started_at=simulation.started_at,
        completed_at=simulation.completed_at,
    )


async def run_simulation(simulation_id: str):
    """Background task to run simulation ticks."""
    from database import async_session_maker
    import random
    
    sim_state = active_simulations.get(simulation_id)
    if not sim_state:
        return
    
    async with async_session_maker() as db:
        result = await db.execute(
            select(SimulationSession).where(SimulationSession.id == UUID(simulation_id))
        )
        simulation = result.scalar_one_or_none()
        
        if not simulation:
            return
        
        # Generate mock tick data
        base_prices = {code: random.uniform(100, 2000) for code in simulation.stock_codes}
        
        while simulation.current_tick < simulation.total_ticks:
            # Check if still running
            await db.refresh(simulation)
            if simulation.status != SimulationStatus.RUNNING:
                break
            
            # Generate price updates
            current_prices = {}
            for code in simulation.stock_codes:
                change = random.uniform(-0.01, 0.01)
                base_prices[code] *= (1 + change)
                current_prices[code] = {
                    "ltp": round(base_prices[code], 2),
                    "change": round(change * 100, 2),
                }
            
            sim_state["current_prices"] = current_prices
            sim_state["current_tick"] = simulation.current_tick + 1
            
            # Update simulation
            simulation.current_tick += 1
            await db.commit()
            
            # Calculate equity
            equity = sim_state["cash"]
            for code, pos in sim_state["positions"].items():
                equity += pos["quantity"] * current_prices.get(code, {}).get("ltp", 0)
            
            sim_state["equity_curve"].append({
                "tick": simulation.current_tick,
                "equity": equity,
            })
            
            # Wait based on speed multiplier
            await asyncio.sleep(0.1 / simulation.speed_multiplier)
        
        # Complete simulation
        if simulation.status == SimulationStatus.RUNNING:
            simulation.status = SimulationStatus.COMPLETED
            simulation.completed_at = datetime.utcnow()
            
            # Calculate final results
            final_equity = sim_state["cash"]
            for code, pos in sim_state["positions"].items():
                final_equity += pos["quantity"] * base_prices.get(code, 0)
            
            simulation.final_capital = Decimal(str(round(final_equity, 2)))
            simulation.total_pnl = simulation.final_capital - simulation.initial_capital
            simulation.total_trades = len(sim_state["trades"])
            simulation.winning_trades = len([t for t in sim_state["trades"] if t.get("pnl", 0) > 0])
            simulation.losing_trades = len([t for t in sim_state["trades"] if t.get("pnl", 0) < 0])
            
            await db.commit()
        
        # Cleanup
        if simulation_id in active_simulations:
            del active_simulations[simulation_id]
