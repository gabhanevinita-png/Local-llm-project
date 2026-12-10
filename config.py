import os

DB_PATH = os.getenv("TS_DB", "data/stats.db")
ENCODING = "o200k_base"          # tokenizer used for estimates

# --- Compute / energy assumptions (ESTIMATES, edit to match your model) ---
# Forward pass costs roughly 2 * active_parameters FLOPs per token.
ACTIVE_PARAMS_B = float(os.getenv("TS_ACTIVE_PARAMS_B", "100"))   # billions
# Rough inference energy per 1,000 tokens in watt-hours.
WH_PER_1K_TOKENS = float(os.getenv("TS_WH_PER_1K", "0.3"))
FLOPS_PER_TOKEN = 2 * ACTIVE_PARAMS_B * 1e9
