"""Advisory checks only. Use the current plan, including post-review edits."""
from math import remainder


def bank_review(plan):
    lines = [
        '# Bank playtest notes', '',
        'Cross-slope angles are measured from horizontal. These are test prompts, not measured results.',
        'Compare low, middle and high launches at course speed. Record first contact, speed loss, exit height and catch margin.',
        '', '| Bank | Slope | Entry yaw | What to check |', '|---|---:|---:|---|',
    ]
    previous = None
    for i, ramp in enumerate(plan['ramps'], 1):
        bank = ramp['bank']
        headings = ramp['headings']
        yaw = headings[0]
        checks = []
        if previous and previous.get('stage') == ramp.get('stage') and previous['bank'] != bank:
            checks.append(f"Changed from {previous['bank']:g}°. Compare landing and release timing.")
        if bank <= 47:
            checks.append('Shallow bank. Verify enough exit height for the intended line.')
        elif bank >= 53:
            checks.append('Steep bank. Measure speed retained through a gradual release.')
        if abs(remainder(yaw, 90)) > 0.01:
            checks.append('Off-axis entry. Check first contact for a snag or deflection.')
        if any(abs(remainder(h-yaw, 360)) > 0.01 for h in headings[1:]):
            checks.append('Turn. Cross each seam at the high edge as well as mid-face and low.')
        if not checks:
            checks.append('Check continuous contact and a planar exit on both edges and center.')
        lines.append(f"| {i} | {bank:g}° | {yaw:g}° | {' '.join(checks)} |")
        previous = ramp
    lines.extend(['', 'Repeat misses under banks, in transfers and outside turns before and after splits.',
                  'Verify the same live player returns to the start facing down-course with zero velocity, unchanged health and no death sound.',
                  'Check finish timing on fast and edge approaches and test packaged assets on a clean install.', ''])
    return '\n'.join(lines)
