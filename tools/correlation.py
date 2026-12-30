"""Rank correlation between two quantities, controlled for others."""

import numpy as np


def partial_correlation(x, y, *controls):
    """Correlation of the residuals of x and y after linear regression on the control variables."""
    basis = np.column_stack([np.ones(len(x)), *controls])
    residual = lambda values: values - basis @ np.linalg.lstsq(basis, values, rcond=None)[0]
    return round(float(np.corrcoef(residual(x), residual(y))[0, 1]), 2)
