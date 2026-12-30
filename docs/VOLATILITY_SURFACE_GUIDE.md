# Chain adapter

Supply spot, aware now, decimal rate and unique strike, side CE or PE, expiry, at, bid, ask, lot and oi rows to quant_context.surface. Midpoints imply European zero-dividend IV. Quotes older than ten seconds, future quotes and invalid inversions fail. Basic vertical checks cannot ensure a complete arbitrage-free term structure. Historical candles cannot substitute for this chain.
