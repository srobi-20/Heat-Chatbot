"""Quick manual test of the NWS client. Run from the project root:
    python -m scripts.check_alerts
"""
from src.live_data.nws import (
    format_alerts_for_prompt,
    format_conditions_for_prompt,
    get_current_conditions,
    get_heat_alerts,
)

if __name__ == "__main__":
    print(format_conditions_for_prompt(get_current_conditions()))
    print(format_alerts_for_prompt(get_heat_alerts()))
