# Experimental forecasts

quant_validation.predict uses one earliest eligible label per day. Require at least 90 earlier days at default settings. Reserve sequential blocks of 30 for calibration and evaluation. Ridge softmax uses training-only scaling and temperature calibration. Compare the shrinkage blend against its class prior and check uncertainty and extrapolation before using probabilities. Missing classes, insufficient observations or range failures require abstention. No trained model is approved. Synthetic probabilities in test_forecast_abstention only verify arithmetic.
