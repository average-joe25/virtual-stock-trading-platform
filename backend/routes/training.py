"""
ML Training endpoints for model training and management.
"""

import uuid
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_db
from models.models import User, MLModel, TrainingJob
from routes.auth import get_current_user

router = APIRouter()


# ============ SCHEMAS ============

class FeatureConfig(BaseModel):
    """Feature configuration for training."""
    name: str
    enabled: bool = True
    parameters: Optional[dict] = None


class TrainingRequest(BaseModel):
    """Request to start model training."""
    model_name: str
    model_type: str = "random_forest"  # random_forest, xgboost, gradient_boost
    stock_codes: List[str]
    from_date: datetime
    to_date: datetime
    features: List[str] = [
        "sma_20", "sma_50", "ema_12", "ema_26",
        "rsi_14", "macd", "macd_signal",
        "bollinger_upper", "bollinger_lower",
        "volume_sma", "price_momentum"
    ]
    hyperparameters: Optional[dict] = None
    target_column: str = "returns"  # returns, direction


class TrainingJobResponse(BaseModel):
    """Training job response."""
    id: UUID
    status: str
    progress: float
    model_type: str
    created_at: datetime
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    error_message: Optional[str]
    
    class Config:
        from_attributes = True


class MLModelResponse(BaseModel):
    """ML model response."""
    id: UUID
    name: str
    model_type: str
    features: Optional[List[str]]
    accuracy: Optional[float]
    precision: Optional[float]
    recall: Optional[float]
    f1_score: Optional[float]
    sharpe_ratio: Optional[float]
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class TrainingDataResponse(BaseModel):
    """Training data response."""
    total_samples: int
    features: List[str]
    date_range: dict
    sample_data: List[dict]


class AvailableFeatures(BaseModel):
    """Available features for training."""
    technical_indicators: List[FeatureConfig]
    price_features: List[FeatureConfig]
    volume_features: List[FeatureConfig]


# ============ AVAILABLE FEATURES ============

TECHNICAL_INDICATORS = [
    FeatureConfig(name="sma_20", parameters={"period": 20}),
    FeatureConfig(name="sma_50", parameters={"period": 50}),
    FeatureConfig(name="ema_12", parameters={"period": 12}),
    FeatureConfig(name="ema_26", parameters={"period": 26}),
    FeatureConfig(name="rsi_14", parameters={"period": 14}),
    FeatureConfig(name="macd", parameters={"fast": 12, "slow": 26, "signal": 9}),
    FeatureConfig(name="macd_signal"),
    FeatureConfig(name="bollinger_upper", parameters={"period": 20, "std": 2}),
    FeatureConfig(name="bollinger_lower", parameters={"period": 20, "std": 2}),
    FeatureConfig(name="atr_14", parameters={"period": 14}),
    FeatureConfig(name="adx_14", parameters={"period": 14}),
    FeatureConfig(name="stochastic_k", parameters={"period": 14}),
    FeatureConfig(name="stochastic_d", parameters={"period": 3}),
]

PRICE_FEATURES = [
    FeatureConfig(name="price_momentum", parameters={"period": 10}),
    FeatureConfig(name="returns_1d"),
    FeatureConfig(name="returns_5d"),
    FeatureConfig(name="volatility_10d"),
    FeatureConfig(name="high_low_range"),
    FeatureConfig(name="close_open_ratio"),
]

VOLUME_FEATURES = [
    FeatureConfig(name="volume_sma", parameters={"period": 20}),
    FeatureConfig(name="volume_ratio"),
    FeatureConfig(name="obv"),
    FeatureConfig(name="vwap"),
]


# ============ ENDPOINTS ============

@router.get("/features", response_model=AvailableFeatures)
async def get_available_features():
    """
    Get list of available features for ML training.
    """
    return AvailableFeatures(
        technical_indicators=TECHNICAL_INDICATORS,
        price_features=PRICE_FEATURES,
        volume_features=VOLUME_FEATURES,
    )


@router.get("/data", response_model=TrainingDataResponse)
async def get_training_data(
    stock_codes: str,  # Comma-separated
    from_date: datetime,
    to_date: datetime,
    features: str = "sma_20,rsi_14,macd",  # Comma-separated
    current_user: User = Depends(get_current_user)
):
    """
    Get prepared training data with computed features.
    Returns sample data for preview.
    """
    stock_list = [s.strip().upper() for s in stock_codes.split(",")]
    feature_list = [f.strip() for f in features.split(",")]
    
    # In production, would compute actual features from historical data
    sample_data = []
    for i in range(5):
        row = {
            "date": (from_date.date()),
            "stock_code": stock_list[0] if stock_list else "RELIND",
        }
        for feature in feature_list:
            row[feature] = round(50 + i * 2, 2)
        row["target"] = 1 if i % 2 == 0 else 0
        sample_data.append(row)
    
    return TrainingDataResponse(
        total_samples=1000,  # Mock value
        features=feature_list,
        date_range={"from": from_date.isoformat(), "to": to_date.isoformat()},
        sample_data=sample_data,
    )


@router.post("/start", response_model=TrainingJobResponse, status_code=status.HTTP_202_ACCEPTED)
async def start_training(
    request: TrainingRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Start a new ML model training job.
    Training runs in the background.
    """
    # Create training job
    job = TrainingJob(
        user_id=current_user.id,
        model_type=request.model_type,
        features=request.features,
        hyperparameters=request.hyperparameters or {},
        stock_codes=request.stock_codes,
        training_data_start=request.from_date,
        training_data_end=request.to_date,
        status="pending",
        progress=0.0,
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    
    # Start background training (in production, use Celery or similar)
    background_tasks.add_task(
        run_training_job,
        job_id=str(job.id),
        model_name=request.model_name,
        model_type=request.model_type,
        features=request.features,
        stock_codes=request.stock_codes,
        user_id=str(current_user.id),
    )
    
    return TrainingJobResponse(
        id=job.id,
        status=job.status,
        progress=job.progress,
        model_type=job.model_type,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        error_message=job.error_message,
    )


@router.get("/status/{job_id}", response_model=TrainingJobResponse)
async def get_training_status(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get status of a training job.
    """
    result = await db.execute(
        select(TrainingJob)
        .where(TrainingJob.id == job_id, TrainingJob.user_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Training job not found"
        )
    
    return TrainingJobResponse(
        id=job.id,
        status=job.status,
        progress=job.progress,
        model_type=job.model_type,
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        error_message=job.error_message,
    )


@router.get("/jobs", response_model=List[TrainingJobResponse])
async def get_training_jobs(
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all training jobs for the current user.
    """
    result = await db.execute(
        select(TrainingJob)
        .where(TrainingJob.user_id == current_user.id)
        .order_by(TrainingJob.created_at.desc())
        .limit(limit)
    )
    jobs = result.scalars().all()
    
    return [
        TrainingJobResponse(
            id=j.id,
            status=j.status,
            progress=j.progress,
            model_type=j.model_type,
            created_at=j.created_at,
            started_at=j.started_at,
            completed_at=j.completed_at,
            error_message=j.error_message,
        )
        for j in jobs
    ]


@router.get("/models", response_model=List[MLModelResponse])
async def get_models(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all trained ML models for the current user.
    """
    result = await db.execute(
        select(MLModel)
        .where(MLModel.user_id == current_user.id)
        .order_by(MLModel.created_at.desc())
    )
    models = result.scalars().all()
    
    return [
        MLModelResponse(
            id=m.id,
            name=m.name,
            model_type=m.model_type,
            features=m.features,
            accuracy=m.accuracy,
            precision=m.precision,
            recall=m.recall,
            f1_score=m.f1_score,
            sharpe_ratio=m.sharpe_ratio,
            is_active=m.is_active,
            created_at=m.created_at,
        )
        for m in models
    ]


@router.get("/models/{model_id}", response_model=MLModelResponse)
async def get_model(
    model_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific ML model.
    """
    result = await db.execute(
        select(MLModel)
        .where(MLModel.id == model_id, MLModel.user_id == current_user.id)
    )
    model = result.scalar_one_or_none()
    
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )
    
    return MLModelResponse(
        id=model.id,
        name=model.name,
        model_type=model.model_type,
        features=model.features,
        accuracy=model.accuracy,
        precision=model.precision,
        recall=model.recall,
        f1_score=model.f1_score,
        sharpe_ratio=model.sharpe_ratio,
        is_active=model.is_active,
        created_at=model.created_at,
    )


@router.delete("/models/{model_id}")
async def delete_model(
    model_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a trained model.
    """
    result = await db.execute(
        select(MLModel)
        .where(MLModel.id == model_id, MLModel.user_id == current_user.id)
    )
    model = result.scalar_one_or_none()
    
    if not model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Model not found"
        )
    
    model.is_active = False
    await db.commit()
    
    return {"message": "Model deleted successfully"}


# ============ BACKGROUND TRAINING ============

async def run_training_job(
    job_id: str,
    model_name: str,
    model_type: str,
    features: List[str],
    stock_codes: List[str],
    user_id: str,
):
    """
    Background task to run model training.
    In production, this would be a Celery task.
    """
    import asyncio
    from database import async_session_maker
    
    async with async_session_maker() as db:
        # Get job
        result = await db.execute(
            select(TrainingJob).where(TrainingJob.id == UUID(job_id))
        )
        job = result.scalar_one_or_none()
        
        if not job:
            return
        
        try:
            # Update status to running
            job.status = "running"
            job.started_at = datetime.utcnow()
            await db.commit()
            
            # Simulate training progress
            for progress in [10, 25, 50, 75, 90, 100]:
                job.progress = progress
                await db.commit()
                await asyncio.sleep(1)  # Simulate work
            
            # Create model record
            model = MLModel(
                user_id=UUID(user_id),
                name=model_name,
                model_type=model_type,
                features=features,
                accuracy=0.72 + (0.1 * (len(features) / 10)),  # Mock
                precision=0.70,
                recall=0.68,
                f1_score=0.69,
                sharpe_ratio=1.2,
                model_path=f"/models/{job_id}.pkl",
            )
            db.add(model)
            await db.flush()
            
            # Update job
            job.status = "completed"
            job.progress = 100
            job.completed_at = datetime.utcnow()
            job.ml_model_id = model.id
            await db.commit()
            
        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)
            job.completed_at = datetime.utcnow()
            await db.commit()
