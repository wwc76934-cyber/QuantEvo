import numpy as np
import pandas as pd


def compute(data: dict) -> pd.DataFrame:
    """
    Compute 10-session trailing volatility factor.
    
    Hypothesis: higher trailing 10-session volatility predicts LOWER forward returns.
    Assigned direction: -1
    
    Parameters
    ----------
    data : dict
        Dictionary containing wide DataFrames:
        - hfq_close: date x instrument, back-adjusted close prices
        - hfq_open: date x instrument, back-adjusted open prices  
        - volume: date x instrument, trading volume
        - amount: date x instrument, trading amount
        - tradable: date x instrument, tradable flag (1/0)
        - in_csi500: date x instrument, CSI 500 membership flag (1/0)
    
    Returns
    -------
    pd.DataFrame
        Factor values as date x instrument DataFrame.
        NaN for gaps (inactive observations).
    """
    # Extract close prices
    close = data['hfq_close']
    
    # Calculate log returns: log(close_t / close_{t-1})
    # Use np.log for numerical stability
    log_returns = np.log(close / close.shift(1))
    
    # Calculate rolling 10-session volatility with ddof=0 (population std)
    # min_periods=10 ensures full window
    # Use .rolling with center=False for trailing window
    volatility = log_returns.rolling(window=10, min_periods=10).std(ddof=0)
    
    # Annualize by multiplying by sqrt(252)
    # Daily volatility * sqrt(252) = annualized volatility
    annualized_vol = volatility * np.sqrt(252)
    
    # Return factor values
    # Note: The factor is volatility itself. According to hypothesis,
    # higher volatility should predict lower returns (direction = -1)
    return annualized_vol