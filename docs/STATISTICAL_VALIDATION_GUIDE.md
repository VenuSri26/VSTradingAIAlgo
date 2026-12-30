# Validation boundaries

Use split_events on chronological starts and ends. Remove overlapping intervals and embargo neighboring samples. Forward mode restricts training to the past. Check uniqueness for shared windows. Study folds partition fixed daily outcomes, including flat days. They do not refit a model in each fold. The per-capital adjustment covers 11 variants only. Bootstrap totals assume exchangeable days and ignore serial dependence. Require untouched dates, block sensitivity, nested fits and a locked comparison before promotion.
