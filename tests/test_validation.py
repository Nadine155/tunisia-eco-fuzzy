import math
from fuzzy_engine import load_config, validate_inputs

cfg = load_config("config/fuzzy_config.json")
valid = {name: 50.0 for name in cfg["inputs"]}

cleaned = validate_inputs(valid, cfg["inputs"])
assert len(cleaned) == len(cfg["inputs"])

bad_high = dict(valid)
bad_high["heat_stress"] = 150
try:
    validate_inputs(bad_high, cfg["inputs"])
    assert False, "Expected ValueError for ^> 100"
except ValueError as e:
    assert "between 0 and 100" in str(e)

bad_low = dict(valid)
bad_low["water_salinity"] = -5
try:
    validate_inputs(bad_low, cfg["inputs"])
    assert False, "Expected ValueError for ^< 0"
except ValueError as e:
    assert "between 0 and 100" in str(e)

bad_nan = dict(valid)
bad_nan["soil_moisture"] = math.nan
try:
    validate_inputs(bad_nan, cfg["inputs"])
    assert False, "Expected ValueError for NaN"
except ValueError as e:
    assert "between 0 and 100" in str(e)

print("All validation tests passed!")
