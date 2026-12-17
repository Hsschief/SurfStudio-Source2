import json
from pathlib import Path

OUTPUT = Path(__file__).with_name("design_profiles.json")


def profile(tier, stages):
    """Return fresh design candidates and a rough total time budget in seconds.

    'checkpoints' is the cohort's rounded median KSF cp_count (stage count on
    staged maps). Timing is a design default, not a predicted completion time.
    """
    if type(tier) is not int or not 1 <= tier <= 8 or type(stages) is not int or stages < 1:
        raise ValueError("Expected integer tier 1–8 and a positive integer stage count")
    data = json.loads(OUTPUT.read_text(encoding="utf8"))
    row = data["linear" if stages == 1 else "staged"][str(tier)]
    sections = row["checkpoints"] if stages == 1 else stages
    row["seconds"] = round(data["seconds_per_section"] * sections)
    row["timing_basis"] = (f"Rough budget using {sections} sections and the median seconds per "
                           f"KSF cp_count unit across {data['records']} local rank-one records")
    return row
