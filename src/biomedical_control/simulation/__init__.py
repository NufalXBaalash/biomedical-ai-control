"""Closed-loop simulation (Phase 2-3).

Planned:
    environment   Zero-order-hold loop: integrate model between 5-min samples.
    sensor        CGM model: interstitial glucose + noise (constant CV), dropouts, bias.
    disturbances  Meals (grams CHO over an eating period), sensitivity changes, pump faults.
    safety        Identical safety layer for both controllers: limits, hypo suspension,
                  missing-data fallback. It does not make a controller clinically safe.
"""
