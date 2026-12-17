from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

class TechnicalDataResponse(BaseModel):
    indicator: str
    waarde: float = 0.0
    score: Optional[float] = None
    advies: str
    uitleg: str
    timestamp: datetime

    class Config:
        from_attributes = True

class TechnicalIndicatorConfig(BaseModel):
    name: str
    display_name: str

class TechnicalIndicatorRuleResponse(BaseModel):
    id: int
    indicator: str
    range_min: Optional[float] = None
    range_max: Optional[float] = None
    score: Optional[float] = None
    trend: Optional[str] = None
    interpretation: Optional[str] = None
    action: Optional[str] = None

    class Config:
        from_attributes = True

class TechnicalIndicatorHistoryResponse(BaseModel):
    value: float
    timestamp: datetime
    reference_price: Optional[float] = None

    class Config:
        from_attributes = True


class TechnicalIndicatorPreferenceItem(BaseModel):
    indicator: str
    priority: int = 100


class TechnicalIndicatorPreferenceResponse(BaseModel):
    scope: str
    symbol: Optional[str] = None
    asset_class: Optional[str] = None
    indicators: List[TechnicalIndicatorPreferenceItem]


class TechnicalIndicatorPreferenceUpdate(BaseModel):
    symbol: Optional[str] = None
    asset_class: Optional[str] = None
    indicators: List[TechnicalIndicatorPreferenceItem]
