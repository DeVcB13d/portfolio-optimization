from typing import List

import pandas as pd

from src.models import AllocationChange

    


'''
Utility to build allocation change response, given weights, target weights and fund info
'''

def response_builder(
    tickers: List[str],
    weights: List[float],
    target_weights: List[float],
    fund_info: pd.DataFrame,
) -> List[AllocationChange]:
    allocation_changes: List[AllocationChange] = []
    for ticker, weight, target_weight in zip(tickers, weights, target_weights):
        change: float = round(weight - target_weight, 2)

        allocation = AllocationChange(
            ticker=ticker,
            security_name=str(fund_info.at[ticker, 'fund_name']),
            current_weight=weight,
            optimized_weight=target_weight,
            change=change,
        )
        allocation_changes.append(allocation)
    return allocation_changes