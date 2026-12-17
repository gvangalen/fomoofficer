from pydantic import BaseModel, Field
from datetime import datetime, date
from typing import Optional, List

# Basis response object voor Macro Data
class MacroDataResponse(BaseModel):
    id: Optional[int] = None
    name: str
    value: float
    score: Optional[float] = None
    trend: Optional[str] = None
    interpretation: Optional[str] = None
    action: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True

# Aggregatie model voor de week/maand/kwartaal weergaves (de oude frontend verwacht specifieke fields)
class MacroAggregateResponse(BaseModel):
    indicator: str
    waarde: float
    trend: Optional[str] = None
    interpretation: Optional[str] = None
    action: Optional[str] = None
    score: Optional[float] = None
    timestamp: datetime

    class Config:
        from_attributes = True

# Voor het toevoegen reponse
class MacroAddResponse(BaseModel):
    message: str
    value: float
    score: Optional[float] = None
    trend: Optional[str] = None
    interpretation: Optional[str] = None
    action: Optional[str] = None

class MacroIndicatorRuleResponse(BaseModel):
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

class MacroIndicatorNamesResponse(BaseModel):
    name: str
    display_name: str
    asset_symbols: Optional[List[str]] = None
