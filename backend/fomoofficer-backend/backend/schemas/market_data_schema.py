from pydantic import BaseModel, Field, validator
from datetime import datetime, date, time, timezone
from typing import Optional, List

class MarketDataIndicatorBase(BaseModel):
    name: str
    value: float

class MarketDataIndicatorCreate(MarketDataIndicatorBase):
    pass

class MarketDataIndicatorResponse(MarketDataIndicatorBase):
    id: int
    score: Optional[float] = None
    trend: Optional[str] = None
    interpretation: Optional[str] = None
    action: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True

class MarketDataResponse(BaseModel):
    id: int
    symbol: str
    price: Optional[float] = None
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    change_24h: Optional[float] = None
    volume: Optional[float] = None
    timestamp: datetime

    class Config:
        from_attributes = True

class MarketIndicatorRuleResponse(BaseModel):
    range_min: Optional[float] = None
    range_max: Optional[float] = None
    score: Optional[float] = None
    trend: Optional[str] = None
    interpretation: Optional[str] = None
    action: Optional[str] = None

    class Config:
        from_attributes = True

class MarketData7DResponse(BaseModel):
    id: int
    symbol: str
    date: date
    open: Optional[float] = None
    high: Optional[float] = None
    low: Optional[float] = None
    close: Optional[float] = None
    change: Optional[float] = None
    volume: Optional[float] = None
    created_at: datetime
    
    class Config:
        from_attributes = True

class MarketForwardReturnResponse(BaseModel):
    id: int
    symbol: str
    period: str
    start: datetime = Field(alias="start_date")
    end: datetime = Field(alias="end_date")
    change: Optional[float] = None
    avgDaily: Optional[float] = Field(alias="avg_daily")
    created_at: datetime

    @validator("start", "end", pre=True)
    def accept_date_period_bound(cls, value):
        if isinstance(value, date) and not isinstance(value, datetime):
            return datetime.combine(value, time.min, tzinfo=timezone.utc)
        return value

    class Config:
        from_attributes = True
        populate_by_name = True

class ForwardReturnChartResponse(BaseModel):
    year: int
    values: List[Optional[float]] = None
