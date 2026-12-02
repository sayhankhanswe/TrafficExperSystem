import inference

inference.speak = lambda m: None

def alerts(obj, direction, proximity, movement="Unknown"):
    inference.last_spoken_alerts.clear()
    return [a["rule_id"] for a in inference.evaluate_rules(
        [{"object": obj, "direction": direction, "proximity": proximity, "movement": movement, "track_id": 1}])]

assert alerts("car", "Center", "Medium", "Approaching") == ["R4"]
assert alerts("car", "Center", "Near", "Approaching") == ["R4"]
assert alerts("car", "Center", "Near", "Stationary") == ["R2"]
assert alerts("stop sign", "Left", "Far") == ["R1"]
assert alerts("animal", "Right", "Near") == ["R5"]
assert alerts("obstacle", "Center", "Near") == ["R6"]
assert alerts("obstacle", "Left", "Near") == []
print("ok")
