# Portfolio Optimization API

A FastAPI application that provides various portfolio optimization strategies, including Risk Parity, Minimize Drawdown, Minimize Volatility, Maximize Sharpe Ratio, and Factor Exposure Optimization. It also calculates factor betas (Momentum, Value, Size) for both your current and optimized portfolios.

## Setup

1. Make sure you have Python 3.9+ installed.
2. Install the required dependencies:

```bash
pip install -r requirements.txt
```

## Running the API

Start the FastAPI server using Uvicorn:

```bash
uvicorn main:app --reload
```

## Documentation

Once the server is running, you can access the interactive API documentation (Swagger UI) by navigating to:
[http://localhost:8000/](http://localhost:8000/)

The root URL is configured to automatically redirect you to the `/docs` page where you can test the `/optimize` endpoint directly.

## Test Cases and Outputs

### 1. Basic equal-weight sanity check
**Strategy:** Equal Weights
**Constraints:** None
```json
{
  "strategy": "equal_weights",
  "portfolio": [
    { "ticker": "IEFA", "weight": 25 },
    { "ticker": "SPY",  "weight": 75 }
  ]
}
```
**Output:**
```json
{
  "optimization_strategy": "equal_weights",
  "allocation_changes": [
    {
      "ticker": "IEFA",
      "security_name": "iShares Core MSCI EAFE ETF",
      "current_weight": 25,
      "optimized_weight": 50,
      "change": -25
    },
    {
      "ticker": "SPY",
      "security_name": "State Street SPDR S&P 500 ETF Trust",
      "current_weight": 75,
      "optimized_weight": 50,
      "change": 25
    }
  ],
  "factor_betas": {
    "current_portfolio": {
      "Momentum Factor": 0.17,
      "Value Factor": 0.24,
      "Size Factor": -0.17
    },
    "optimized_portfolio": {
      "Momentum Factor": 0.17,
      "Value Factor": 0.28,
      "Size Factor": -0.13
    }
  }
}
```

### 2. Risk-based allocation across different asset classes
**Strategy:** Risk Parity
**Constraints:** None
```json
{
  "strategy": "risk_parity",
  "portfolio": [
    { "ticker": "VEA", "weight": 25 },
    { "ticker": "AGG", "weight": 75 }
  ]
}
```
**Output:**
```json
{
  "optimization_strategy": "risk_parity",
  "allocation_changes": [
    {
      "ticker": "VEA",
      "security_name": "Vanguard Developed Markets Index Fund;ETF",
      "current_weight": 25,
      "optimized_weight": 20.13,
      "change": 4.87
    },
    {
      "ticker": "AGG",
      "security_name": "iShares Core US Aggregate Bond ETF",
      "current_weight": 75,
      "optimized_weight": 79.87,
      "change": -4.87
    }
  ],
  "factor_betas": {
    "current_portfolio": {
      "Momentum Factor": 0.02,
      "Value Factor": 0.08,
      "Size Factor": -0.07
    },
    "optimized_portfolio": {
      "Momentum Factor": 0.02,
      "Value Factor": 0.06,
      "Size Factor": -0.07
    }
  }
}
```

### 3. Lowest-risk portfolio construction
**Strategy:** Minimize Volatility
**Constraints:** None
```json
{
  "strategy": "minimize_volatility",
  "portfolio": [
    { "ticker": "SPY", "weight": 60 },
    { "ticker": "AGG", "weight": 30 },
    { "ticker": "GLD", "weight": 10 }
  ]
}
```
**Output:**
```json
{
  "optimization_strategy": "minimize_volatility",
  "allocation_changes": [
    {
      "ticker": "SPY",
      "security_name": "State Street SPDR S&P 500 ETF Trust",
      "current_weight": 60,
      "optimized_weight": 6.93,
      "change": 53.07
    },
    {
      "ticker": "AGG",
      "security_name": "iShares Core US Aggregate Bond ETF",
      "current_weight": 30,
      "optimized_weight": 91.2,
      "change": -61.2
    },
    {
      "ticker": "GLD",
      "security_name": "SPDR Gold Shares",
      "current_weight": 10,
      "optimized_weight": 1.87,
      "change": 8.13
    }
  ],
  "factor_betas": {
    "current_portfolio": {
      "Momentum Factor": 0.06,
      "Value Factor": 0.16,
      "Size Factor": -0.15
    },
    "optimized_portfolio": {
      "Momentum Factor": 0.01,
      "Value Factor": -0.01,
      "Size Factor": -0.05
    }
  }
}
```

### 4. Risk-adjusted return optimization
**Strategy:** Maximize Sharpe Ratio
**Constraints:** None
```json
{
  "strategy": "maximize_sharpe_ratio",
  "portfolio": [
    { "ticker": "IEFA", "weight": 20 },
    { "ticker": "GLD",  "weight": 20 },
    { "ticker": "AGG",  "weight": 20 },
    { "ticker": "VEA",  "weight": 20 },
    { "ticker": "SPY",  "weight": 20 }
  ]
}
```
**Output:**
```json
{
  "optimization_strategy": "maximize_sharpe_ratio",
  "allocation_changes": [
    {
      "ticker": "IEFA",
      "security_name": "iShares Core MSCI EAFE ETF",
      "current_weight": 20,
      "optimized_weight": 0,
      "change": 20
    },
    {
      "ticker": "GLD",
      "security_name": "SPDR Gold Shares",
      "current_weight": 20,
      "optimized_weight": 26.88,
      "change": -6.88
    },
    {
      "ticker": "AGG",
      "security_name": "iShares Core US Aggregate Bond ETF",
      "current_weight": 20,
      "optimized_weight": 0,
      "change": 20
    },
    {
      "ticker": "VEA",
      "security_name": "Vanguard Developed Markets Index Fund;ETF",
      "current_weight": 20,
      "optimized_weight": 0,
      "change": 20
    },
    {
      "ticker": "SPY",
      "security_name": "State Street SPDR S&P 500 ETF Trust",
      "current_weight": 20,
      "optimized_weight": 73.12,
      "change": -53.12
    }
  ],
  "factor_betas": {
    "current_portfolio": {
      "Momentum Factor": 0.13,
      "Value Factor": 0.16,
      "Size Factor": -0.06
    },
    "optimized_portfolio": {
      "Momentum Factor": 0.16,
      "Value Factor": 0.15,
      "Size Factor": -0.14
    }
  }
}
```

### 5. Portfolio-level and security-level constraint handling
**Strategy:** Maximize Sharpe Ratio
**Constraints:** Min Dividend Yield: 2.50%; each security min: 5%, max: 40%
```json
{
  "strategy": "maximize_sharpe_ratio",
  "portfolio": [
    { "ticker": "IEFA", "weight": 20 },
    { "ticker": "GLD",  "weight": 20 },
    { "ticker": "AGG",  "weight": 20 },
    { "ticker": "VEA",  "weight": 20 },
    { "ticker": "SPY",  "weight": 20 }
  ],
  "constraints": {
    "min_weight": 5,
    "max_weight": 40,
    "min_dividend_yield": 2.50
  }
}
```
**Output:**
```json
{
  "optimization_strategy": "maximize_sharpe_ratio",
  "allocation_changes": [
    {
      "ticker": "IEFA",
      "security_name": "iShares Core MSCI EAFE ETF",
      "current_weight": 20,
      "optimized_weight": 13.78,
      "change": 6.22
    },
    {
      "ticker": "GLD",
      "security_name": "SPDR Gold Shares",
      "current_weight": 20,
      "optimized_weight": 5,
      "change": 15
    },
    {
      "ticker": "AGG",
      "security_name": "iShares Core US Aggregate Bond ETF",
      "current_weight": 20,
      "optimized_weight": 40,
      "change": -20
    },
    {
      "ticker": "VEA",
      "security_name": "Vanguard Developed Markets Index Fund;ETF",
      "current_weight": 20,
      "optimized_weight": 5,
      "change": 15
    },
    {
      "ticker": "SPY",
      "security_name": "State Street SPDR S&P 500 ETF Trust",
      "current_weight": 20,
      "optimized_weight": 36.22,
      "change": -16.22
    }
  ],
  "factor_betas": {
    "current_portfolio": {
      "Momentum Factor": 0.13,
      "Value Factor": 0.16,
      "Size Factor": -0.06
    },
    "optimized_portfolio": {
      "Momentum Factor": 0.1,
      "Value Factor": 0.12,
      "Size Factor": -0.09
    }
  }
}

```

### 6. Momentum factor exposure
**Strategy:** Optimize Factor Exposure
**Constraints:** Maximize Momentum
```json
{
  "strategy": "optimize_factor_exposure",
  "portfolio": [
    { "ticker": "IEFA", "weight": 20 },
    { "ticker": "GLD",  "weight": 20 },
    { "ticker": "AGG",  "weight": 20 },
    { "ticker": "VEA",  "weight": 20 },
    { "ticker": "SPY",  "weight": 20 }
  ]
}
```
**Output:**
```json
{
  "optimization_strategy": "maximize_sharpe_ratio",
  "allocation_changes": [
    {
      "ticker": "IEFA",
      "security_name": "iShares Core MSCI EAFE ETF",
      "current_weight": 20,
      "optimized_weight": 0,
      "change": 20
    },
    {
      "ticker": "GLD",
      "security_name": "SPDR Gold Shares",
      "current_weight": 20,
      "optimized_weight": 26.88,
      "change": -6.88
    },
    {
      "ticker": "AGG",
      "security_name": "iShares Core US Aggregate Bond ETF",
      "current_weight": 20,
      "optimized_weight": 0,
      "change": 20
    },
    {
      "ticker": "VEA",
      "security_name": "Vanguard Developed Markets Index Fund;ETF",
      "current_weight": 20,
      "optimized_weight": 0,
      "change": 20
    },
    {
      "ticker": "SPY",
      "security_name": "State Street SPDR S&P 500 ETF Trust",
      "current_weight": 20,
      "optimized_weight": 73.12,
      "change": -53.12
    }
  ],
  "factor_betas": {
    "current_portfolio": {
      "Momentum Factor": 0.13,
      "Value Factor": 0.16,
      "Size Factor": -0.06
    },
    "optimized_portfolio": {
      "Momentum Factor": 0.16,
      "Value Factor": 0.15,
      "Size Factor": -0.14
    }
  }
}
```
