import pandas as pd
import numpy as np
from scipy.optimize import minimize
from typing import List, Optional

from src.models import PortfolioItem, Constraints 

class PortfolioOptimizer:
    def __init__(self):
        print("Loading financial datasets into memory...")
        # Load the data 
        self.fund_returns = pd.read_csv("src/data/Fund Returns.csv")
        self.factor_returns = pd.read_csv("src/data/Factor Returns.csv")
        self.fund_details = pd.read_csv("src/data/Fund Info.csv")
        
        self._preprocess_data()
        
    def _preprocess_data(self) -> None:
        # 1. Clean return strings into floats
        self.fund_returns['total_return'] = self.fund_returns['total_return'].str.rstrip('%').astype(float) / 100.0
        self.fund_returns['date'] = pd.to_datetime(self.fund_returns['date'])
        
        # 2. Pivot to get tickers as columns and dates as index
        self.returns_pivot: pd.DataFrame = self.fund_returns.pivot_table(
            index='date',
            columns='ticker',
            values='total_return'
        )    

        # 3. Clean the fund details for dividend yields
        self.fund_details['dividend_yield'] = (
            self.fund_details['dividend_yield']
            .fillna('0.0%')
            .str.replace('%', '')
            .astype(float) / 100.0
        )
        
        # Dictionary for O(1) yield lookups
        self.yield_dict = dict(zip(self.fund_details['ticker'], self.fund_details['dividend_yield']))
        
        # Clean Factor Returns
        self.factor_returns['total_return'] = self.factor_returns['total_return'].str.rstrip('%').astype(float) / 100.0
        self.factor_returns['date'] = pd.to_datetime(self.factor_returns['date'])
        
        # Pivot the factors
        self.factor_pivot: pd.DataFrame = self.factor_returns.pivot_table(
            index='date',
            columns='index_ticker',
            values='total_return'
        )

    def _build_constraints(self, user_constraints: Constraints, returns_array, cov_matrix, tickers, mean_returns=None):
        # Base Constraint: Weights must sum to 1.0
        constraints_list = [{'type': 'eq', 'fun': lambda w: np.sum(w) - 1.0}]
        
        if not user_constraints:
            return constraints_list

        # Minimum dividend yield
        if user_constraints.min_dividend_yield is not None:
            target_yield = user_constraints.min_dividend_yield / 100.0
            asset_yields = np.array([self.yield_dict.get(t, 0.0) for t in tickers])
            constraints_list.append({
                'type': 'ineq', 
                'fun': lambda w: np.sum(w * asset_yields) - target_yield
            })

        # CAGR Constraint
        if user_constraints.min_cagr is not None and mean_returns is not None:
            target_cagr = user_constraints.min_cagr / 100.0
            constraints_list.append({
                'type': 'ineq',
                'fun': lambda w: np.sum(mean_returns * w) - target_cagr
            })

        # Volatiltiy Constraints
        if user_constraints.max_volatility is not None:
            max_vol = user_constraints.max_volatility / 100.0
            constraints_list.append({
                'type': 'ineq',
                'fun': lambda w: max_vol - np.sqrt(w.T @ cov_matrix @ w)
            })
            
        if user_constraints.min_volatility is not None:
            min_vol = user_constraints.min_volatility / 100.0
            constraints_list.append({
                'type': 'ineq',
                'fun': lambda w: np.sqrt(w.T @ cov_matrix @ w) - min_vol
            })

        # MDD constraint
        if user_constraints.max_drawdown is not None:
            target_mdd = abs(user_constraints.max_drawdown) / 100.0
            def mdd(w):
                port_returns = returns_array @ w
                wealth = np.cumprod(1 + port_returns)
                running_max = np.maximum.accumulate(wealth)
                drawdowns = (wealth - running_max) / running_max
                return abs(np.min(drawdowns))
                
            constraints_list.append({
                'type': 'ineq',
                'fun': lambda w: target_mdd - mdd(w)
            })

        return constraints_list
    
    # Get the weight value bounds
    def _get_bounds(self, num_assets: int, user_constraints=None):
        min_w, max_w = 0.0, 1.0
        if user_constraints:
            if user_constraints.min_weight is not None:
                min_w = user_constraints.min_weight / 100.0
            if user_constraints.max_weight is not None:
                max_w = user_constraints.max_weight / 100.0
        return tuple((min_w, max_w) for _ in range(num_assets))

    def _get_factor_betas(self, tickers: List[str], initial_weights: List[float], optimized_weights: List[float]) -> dict:
        aligned_data = pd.concat(
            [self.returns_pivot[tickers], self.factor_pivot], 
            axis=1, 
            join='inner'
        ).dropna()
        
        if aligned_data.empty:
            return {"current_portfolio": {}, "optimized_portfolio": {}}

        fund_returns = aligned_data[tickers].values
        factor_names = ['Momentum Factor', 'Value Factor', 'Size Factor']
        factors = aligned_data[factor_names].values
        
        X = np.hstack([np.ones((len(factors), 1)), factors])
        Y = fund_returns 
        
        coeffs, _, _, _ = np.linalg.lstsq(X, Y, rcond=None)
        fund_betas = coeffs[1:] 
        
        beta_dict = {
            factor_names[i]: fund_betas[i] for i in range(len(factor_names))
        }

        current_portfolio_betas = {
            factor: float(round(np.dot(initial_weights, betas), 2))
            for factor, betas in beta_dict.items()
        }

        opt_w_decimal = [w / 100.0 for w in optimized_weights]
        optimized_portfolio_betas = {
            factor: float(round(np.dot(opt_w_decimal, betas), 2))
            for factor, betas in beta_dict.items()
        }
        
        return {
            "current_portfolio": current_portfolio_betas,
            "optimized_portfolio": optimized_portfolio_betas
        }

    # STRATEGY 1: EQUAL WEIGHTS
    def equal_weights(self, portfolio: List[PortfolioItem]) -> dict:
        num_assets = len(portfolio)
        target_weight = round(100.0 / num_assets, 2)
        optimized_weights = [target_weight for _ in range(num_assets)]
        
        tickers = [item.ticker for item in portfolio]
        initial_weights = [item.weight / 100.0 for item in portfolio]
        
        return {
            "optimized_weights": optimized_weights,
            "factor_betas": self._get_factor_betas(tickers, initial_weights, optimized_weights)
        }

    # STRATEGY 2: RISK PARITY 
    def risk_parity(self, portfolio: List[PortfolioItem]) -> dict:
        tickers: List[str] = [item.ticker for item in portfolio]
        returns_df: pd.DataFrame = self.returns_pivot[tickers].dropna()
        
        if returns_df.empty:
            return self.equal_weights(portfolio)
        
        # Calculate individual annualized volatilities
        volatilities = returns_df.std() * np.sqrt(252)
        
        # Inverse Volatility 
        inv_vol = 1.0 / volatilities
        optimized_weights_array = inv_vol / inv_vol.sum()
        
        optimized_weights = [round(optimized_weights_array[ticker] * 100, 2) for ticker in tickers]
        initial_weights = [item.weight / 100.0 for item in portfolio]
        
        return {
            "optimized_weights": optimized_weights,
            "factor_betas": self._get_factor_betas(tickers, initial_weights, optimized_weights)
        }
        
    # STRATEGY 3: MINIMIZE DRAWDOWN
    def minimize_drawdown(self, portfolio: List[PortfolioItem], user_constraints: Constraints) -> dict:
        initial_weights: List[float] = [item.weight / 100.0 for item in portfolio]
        tickers: List[str] = [item.ticker for item in portfolio]
        num_assets = len(tickers)
        
        returns_df: pd.DataFrame = self.returns_pivot[tickers].dropna()
        if returns_df.empty: return self.equal_weights(portfolio)
        
        returns_array = returns_df.values 
        cov_matrix = returns_df.cov().values * 252 
        mean_returns = returns_df.mean().to_numpy() * 252
        
        def mdd_objective(weights):
            portfolio_daily_returns = returns_array @ weights
            wealth_index = np.cumprod(1 + portfolio_daily_returns)
            running_max = np.maximum.accumulate(wealth_index)
            drawdowns = (wealth_index - running_max) / running_max
            return abs(np.min(drawdowns))

        constraints = self._build_constraints(user_constraints, returns_array, cov_matrix, tickers, mean_returns)
        bounds = self._get_bounds(num_assets, user_constraints)
        
        result = minimize(mdd_objective, initial_weights, method='SLSQP', bounds=bounds, constraints=constraints, tol=1e-9)
        
        if not result.success: raise ValueError(f"Optimization failed: {result.message}")
        optimized_weights = [round(result.x[i] * 100, 2) for i in range(num_assets)]
        
        return {
            "optimized_weights": optimized_weights,
            "factor_betas": self._get_factor_betas(tickers, initial_weights, optimized_weights)
        }

    # STRATEGY 4: MINIMIZE VOLATILITY
    def minimize_volatility(self, portfolio: List[PortfolioItem], user_constraints: Constraints) -> dict:
        initial_weights = [item.weight / 100.0 for item in portfolio]
        tickers = [item.ticker for item in portfolio]
        num_assets = len(tickers)
        
        returns_df = self.returns_pivot[tickers].dropna()
        if returns_df.empty: return self.equal_weights(portfolio)
        
        returns_array = returns_df.values
        cov_matrix = returns_df.cov().values * 252
        mean_returns = returns_df.mean().to_numpy() * 252

        def min_volatility_objective(weights):
            return weights.T @ cov_matrix @ weights
            
        constraints = self._build_constraints(user_constraints, returns_array, cov_matrix, tickers, mean_returns)
        bounds = self._get_bounds(num_assets, user_constraints)
        
        result = minimize(min_volatility_objective, initial_weights, method='SLSQP', bounds=bounds, constraints=constraints, tol=1e-9)
        
        if not result.success: raise ValueError(f"Optimization failed: {result.message}")
        optimized_weights = [round(result.x[i] * 100, 2) for i in range(num_assets)]
        
        return {
            "optimized_weights": optimized_weights,
            "factor_betas": self._get_factor_betas(tickers, initial_weights, optimized_weights)
        }

    # STRATEGY 5: MAXIMIZE SHARPE RATIO
    def maximize_sharpe_ratio(self, portfolio: List[PortfolioItem], user_constraints: Constraints) -> dict:
        initial_weights = [item.weight / 100.0 for item in portfolio]
        tickers = [item.ticker for item in portfolio]
        num_assets = len(tickers)
        
        returns_df = self.returns_pivot[tickers].dropna()
        if returns_df.empty: return self.equal_weights(portfolio)
        
        returns_array = returns_df.values
        cov_matrix = returns_df.cov().values * 252
        mean_returns = returns_df.mean().to_numpy() * 252
        
        risk_free_rate = 0.03

        def negative_sharpe(weights):
            port_return = np.sum(mean_returns * weights)
            port_volatility = np.sqrt(weights.T @ cov_matrix @ weights)
            excess_return = port_return - risk_free_rate
            # Minimize negative Sharpe = Maximize Sharpe
            return -(excess_return / port_volatility)

        constraints = self._build_constraints(user_constraints, returns_array, cov_matrix, tickers, mean_returns)
        bounds = self._get_bounds(num_assets, user_constraints)

        result = minimize(negative_sharpe, initial_weights, method='SLSQP', bounds=bounds, constraints=constraints, tol=1e-9)
        
        if not result.success: raise ValueError(f"Optimization failed: {result.message}")
        optimized_weights = [round(result.x[i] * 100, 2) for i in range(num_assets)]
        
        return {
            "optimized_weights": optimized_weights,
            "factor_betas": self._get_factor_betas(tickers, initial_weights, optimized_weights)
        }
    
    # STRATEGY 6: OPTIMIZE FACTOR EXPOSURE (BONUS)
    def optimize_factor_exposure(self, portfolio: List[PortfolioItem], target_factor="Momentum Factor", user_constraints=None) -> dict:
        initial_weights = np.array([item.weight / 100.0 for item in portfolio])
        tickers = [item.ticker for item in portfolio]
        num_assets = len(tickers)
        
        # Align Dates between Funds and Factors using an inner join
        aligned_data = pd.concat(
            [self.returns_pivot[tickers], self.factor_pivot], 
            axis=1, 
            join='inner'
        ).dropna()
        
        if aligned_data.empty:
            raise ValueError("No overlapping dates found between funds and factors.")

        fund_returns = aligned_data[tickers].values
        factor_names = ['Momentum Factor', 'Value Factor', 'Size Factor']
        factors = aligned_data[factor_names].values
        
        # Run Multiple Linear Regression for all funds simultaneously
        # We add a column of 1s to the factors array to calculate the alpha
        X = np.hstack([np.ones((len(factors), 1)), factors])
        Y = fund_returns 
        
        # Multiple linear regression
        coeffs, _, _, _ = np.linalg.lstsq(X, Y, rcond=None)
        fund_betas = coeffs[1:] 
        
        # Create a dictionary of factor betas for easy lookup
        beta_dict = {
            factor_names[i]: fund_betas[i] for i in range(len(factor_names))
        }

        # Portfolio Beta = dot product of initial weights and individual fund betas
        current_portfolio_betas = {
            factor: round(np.dot(initial_weights, betas), 2)
            for factor, betas in beta_dict.items()
        }

        # 4. Set up the Objective Function
        target_betas = beta_dict[target_factor]
        
        def maximize_factor_objective(weights):
            # The portfolio exposure to the target factor
            portfolio_exposure = np.dot(weights, target_betas)
            # We want to MAXIMIZE exposure, so we tell SciPy to MINIMIZE the negative exposure
            return -portfolio_exposure

        # 5. Build Constraints and Bounds (Reusing your excellent architecture)
        cov_matrix = aligned_data[tickers].cov().values * 252
        mean_returns = aligned_data[tickers].mean().to_numpy() * 252
        
        constraints = self._build_constraints(user_constraints, fund_returns, cov_matrix, tickers, mean_returns)
        bounds = self._get_bounds(num_assets, user_constraints)

        # 6. Run Optimizer
        result = minimize(
            maximize_factor_objective, 
            initial_weights, 
            method='SLSQP', 
            bounds=bounds, 
            constraints=constraints, 
            tol=1e-9
        )
        
        if not result.success:
            raise ValueError(f"Optimization failed: {result.message}")

        optimized_weights_array = result.x

        # 7. Calculate Betas for the OPTIMIZED Portfolio
        optimized_portfolio_betas = {
            factor: round(np.dot(optimized_weights_array, betas), 2)
            for factor, betas in beta_dict.items()
        }

        # 8. Return exactly what the JSON requires
        optimized_weights = [round(w * 100, 2) for w in optimized_weights_array]
        
        return {
            "optimized_weights": optimized_weights,
            "factor_betas": {
                "current_portfolio": current_portfolio_betas,
                "optimized_portfolio": optimized_portfolio_betas
            }
        }

def test_optimizer() -> None:
    """Test the optimizer with multiple allocation strategies."""
    
    engine = PortfolioOptimizer()
    constraints = Constraints()
    
    # Define the starting Portfolio Items (20% each)
    portfolio: List[PortfolioItem] = [
        PortfolioItem(ticker="IEFA", weight=20.0),
        PortfolioItem(ticker="GLD", weight=20.0),
        PortfolioItem(ticker="AGG", weight=20.0),
        PortfolioItem(ticker="VEA", weight=20.0),
        PortfolioItem(ticker="SPY", weight=20.0)
    ]
    
    tickers = [item.ticker for item in portfolio]

    def print_results(strategy_name: str, result: dict):
        optimized_weights = result["optimized_weights"]
        factor_betas = result.get("factor_betas", {})
        
        print(f"\n=== {strategy_name.upper()} ===")
        for ticker, weight in zip(tickers, optimized_weights):
            print(f"{ticker:>4}: {weight:>5.2f}%")
        print(f"Total: {sum(optimized_weights):.2f}%")
        
        if factor_betas:
            print("Current Portfolio Factors:", factor_betas.get("current_portfolio"))
            print("Optimized Portfolio Factors:", factor_betas.get("optimized_portfolio"))

    print("Running optimizations...")

    # --- 1. Equal Weights ---
    # Scenario 1 Check
    weights_eq = engine.equal_weights(portfolio)
    print_results("Strategy 1: Equal Weights", weights_eq)

    # --- 2. Risk Parity (Inverse Volatility) ---
    # Scenario 2 Check
    weights_rp = engine.risk_parity(portfolio)
    print_results("Strategy 2: Risk Parity", weights_rp)

    # --- 3. Minimize Volatility ---
    # Scenario 3 Check
    weights_mv = engine.minimize_volatility(portfolio,constraints)
    print_results("Strategy 3: Minimize Volatility", weights_mv)

    # --- 4. Minimize Drawdown ---
    # (Not explicitly in the scenario list, but required by instructions)
    weights_md = engine.minimize_drawdown(portfolio,constraints)
    print_results("Strategy 4: Minimize Drawdown", weights_md)

    # --- 5. Maximize Sharpe Ratio (Unconstrained) ---
    # Scenario 4 Check
    weights_msr = engine.maximize_sharpe_ratio(portfolio,constraints)
    print_results("Strategy 5: Maximize Sharpe Ratio (Unconstrained)", weights_msr)

    # --- 6. Maximize Sharpe Ratio (CONSTRAINED) ---
    # Scenario 5 Check: Min Dividend Yield 2.50%, Min Weight 5%, Max Weight 40%
    try:
        scenario_5_constraints = Constraints(
            min_dividend_yield=2.50,
            min_weight=5.0,
            max_weight=40.0
        )
        
        weights_msr_constrained = engine.maximize_sharpe_ratio(
            portfolio, 
            user_constraints=scenario_5_constraints
        )
        print_results("Strategy 5b: Maximize Sharpe Ratio (Constrained)", weights_msr_constrained)
        
    except ValueError as e:
        print(f"\n=== STRATEGY 5b FAILED ===")
        print(str(e))

if __name__ == "__main__":
    test_optimizer()