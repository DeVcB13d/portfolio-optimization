from pydantic import BaseModel, field_validator, model_validator
from typing import List, Optional
from enum import Enum
import pandas as pd

'''
Input models
'''

fund_info = pd.read_csv("src/data/Fund Info.csv")
fund_info.set_index("ticker", inplace=True)
ticker_set = set(fund_info.index)

class PortfolioItem(BaseModel):
    ticker: str
    weight: float
    
    #Ticker Validation
    @field_validator('ticker')
    @classmethod
    def validate_ticker(cls, v: str):
        v = v.upper() # Standardize to uppercase
        if v not in ticker_set:
            raise ValueError(f"Invalid ticker: {v}. Must be one of {ticker_set}")
        return v

    # Negative Weight Validation
    @field_validator('weight')
    @classmethod
    def validate_positive_weight(cls, v: float):
        if v < 0:
            raise ValueError("Weights cannot be negative.")
        return v

class Constraints(BaseModel):
    min_weight: Optional[float] = 0.0
    max_weight: Optional[float] = 100.0
    min_dividend_yield: Optional[float] = None
    min_cagr: Optional[float] = None
    min_volatility: Optional[float] = None
    max_volatility: Optional[float] = None
    max_drawdown: Optional[float] = None

    @model_validator(mode='after')
    def validate_constraints(self):
        if self.min_weight is not None and self.min_weight < 0:
            raise ValueError("min_weight cannot be negative.")
        if self.max_weight is not None and self.max_weight > 100.0:
            raise ValueError("max_weight cannot be greater than 100.0.")
        if self.min_weight is not None and self.max_weight is not None and self.min_weight > self.max_weight:
            raise ValueError("min_weight cannot be greater than max_weight.")
            
        if self.min_volatility is not None and self.min_volatility < 0:
            raise ValueError("min_volatility cannot be negative.")
        if self.max_volatility is not None and self.max_volatility < 0:
            raise ValueError("max_volatility cannot be negative.")
        if self.min_volatility is not None and self.max_volatility is not None and self.min_volatility > self.max_volatility:
            raise ValueError("min_volatility cannot be greater than max_volatility.")
            
        return self

class Strategy(str, Enum):
    EQUAL_WEIGHTS = "equal_weights"
    RISK_PARITY = "risk_parity"
    MINIMIZE_DRAWDOWN = "minimize_drawdown"
    MINIMIZE_VOLATILITY = "minimize_volatility"
    MAXIMIZE_SHARPE_RATIO = "maximize_sharpe_ratio"
    OPTIMIZE_FACTOR_EXPOSURE = "optimize_factor_exposure"

class OptimizationRequest(BaseModel):
    strategy: Strategy
    portfolio: List[PortfolioItem]
    constraints: Optional[Constraints] = None
    
    @model_validator(mode='after')
    def validate_total_weight(self):
        # Calculate the sum of all current_weights 
        total_weight = sum(item.weight for item in self.portfolio)
        
        # Floating point buffer 
        if not (99.9 <= total_weight <= 100.1):
            raise ValueError(f"Portfolio weights must sum to 100%. Current sum is {round(total_weight, 2)}%")
        return self

    

'''
Output Models
'''

class AllocationChange(BaseModel):
    ticker: str
    security_name: str
    current_weight: float
    optimized_weight: float
    change: float

class FactorBetas(BaseModel):
    current_portfolio: dict
    optimized_portfolio: dict

class OptimizationResponse(BaseModel):
    optimization_strategy: str
    allocation_changes: List[AllocationChange]
    factor_betas: Optional[FactorBetas] = None