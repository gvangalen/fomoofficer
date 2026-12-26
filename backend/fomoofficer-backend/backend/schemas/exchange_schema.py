from pydantic import BaseModel, SecretStr, Field, constr
from typing import Optional, List, Dict, Any, Literal

class ExchangeKeySchema(BaseModel):
    exchange_name: str
    api_key: str
    api_secret: str
    api_passphrase: Optional[str] = None

class ExchangeBalanceResponse(BaseModel):
    broker_connection_id: Optional[int] = None
    broker_credential_version: Optional[int] = None
    broker_region: Optional[str] = None
    display_label: Optional[str] = None
    status: Optional[str] = None
    exchange: str
    total: Dict[str, float]
    free: Dict[str, float]
    used: Dict[str, float]
    total_eur: Optional[float] = None

class ExchangeStatusResponse(BaseModel):
    broker_connection_id: Optional[int] = None
    broker_credential_version: Optional[int] = None
    broker_region: Optional[str] = None
    display_label: Optional[str] = None
    status: Optional[str] = None
    exchange: str
    is_connected: bool
    message: Optional[str] = None


class BrokerConnectionCreate(BaseModel):
    broker_name: Literal['bitvavo','bybit']
    region: Literal['eu']
    display_label: constr(strip_whitespace=True,min_length=1,max_length=80)
    api_key: SecretStr = Field(min_length=1,max_length=512)
    api_secret: SecretStr = Field(min_length=1,max_length=1024)
    api_passphrase: Optional[SecretStr] = Field(default=None,max_length=512)

    class Config:
        extra = 'forbid'
