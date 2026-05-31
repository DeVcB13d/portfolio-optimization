import pandas as pd
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from src.models import (
    AllocationChange,
    Constraints,
    OptimizationRequest,
    OptimizationResponse,
    PortfolioItem,
    Strategy,
)
from src.optimizers import PortfolioOptimizer
from src.utils import response_builder

app = FastAPI()
optimizer = PortfolioOptimizer()

# load security names
fund_info = pd.read_csv("src/data/Fund Info.csv")
fund_info.set_index("ticker", inplace=True)

@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")

@app.post("/optimize", response_model=OptimizationResponse)
async def optimize_portfolio(request: OptimizationRequest) -> OptimizationResponse:
    
    # Extract data from request
    strategy: Strategy = request.strategy
    portfolio: List[PortfolioItem] = request.portfolio
    tickers: List[str] = [item.ticker for item in portfolio]
    weights: List[float] = [item.weight for item in portfolio]
    constraints: Optional[Constraints] = request.constraints
    

    if not tickers:
        raise HTTPException(status_code=400, detail="Portfolio cannot be empty.")
    
    # Validate that all tickers are in the fund info

    if strategy == Strategy.EQUAL_WEIGHTS:
        result = optimizer.equal_weights(portfolio)
    elif strategy == Strategy.RISK_PARITY:
        result = optimizer.risk_parity(portfolio)
    elif strategy == Strategy.MINIMIZE_DRAWDOWN:
        result = optimizer.minimize_drawdown(portfolio, constraints)  
    elif strategy == Strategy.MINIMIZE_VOLATILITY:
        result = optimizer.minimize_volatility(portfolio, constraints)
    elif strategy == Strategy.MAXIMIZE_SHARPE_RATIO:
        result = optimizer.maximize_sharpe_ratio(portfolio, constraints)
    elif strategy == Strategy.OPTIMIZE_FACTOR_EXPOSURE:
        result = optimizer.optimize_factor_exposure(portfolio, user_constraints=constraints)
    else:
        raise HTTPException(status_code=400, detail=f"Unknown strategy: {strategy}")

    target_weights: List[float] = result["optimized_weights"]
    factor_betas = result.get("factor_betas")

    allocation_changes: List[AllocationChange] = response_builder(
        tickers, weights, target_weights, fund_info
    )

    return OptimizationResponse(
        optimization_strategy=strategy.value,
        allocation_changes=allocation_changes,
        factor_betas=factor_betas,
    )
    