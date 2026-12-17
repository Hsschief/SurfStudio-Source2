# Riding surfaces in Source 2

Use the following method for final banks. The Python exporter provides a staggered Mesh comparison blockout.

- Keep approaches smooth. Merge coplanar riding faces. Use a continuous straight plane with a trimmed 2-unit Mesh clip where detailing would split it. Disable visual collision when clips provide it. Recess reachable back and side clips below the riding line and trim crossing faces.
- On turns fit adjacent planes to share both ends of every transverse joint. Check the height difference at both edges and center. Keep outward bends continuous with merged unthickened Mesh surfaces and no internal caps. On inward bends extend clips along their own edge directions beneath rising neighbors. Start with 42 units of overlap and check that exposed ends cannot contact the hull. Use 2-unit Multiple Convex Hulls clips on individual curved panels.
- Finish on one straight plane along the exit tangent. Inspect both edges and center for abrupt grade changes or upward curls. Omit lips unless explicitly requested. Gain height by adjusting the preceding grade or lowering the catch.
- Compare with collision.py using identical CS2 launches. Its second shell offsets joints by half a panel and dips below the terminal edge. Compare joined and separate faces at ridges and valleys. Repeat low, middle and high lines across every joint and exit. Record position, input, velocity and first contact before and after fixes. Check for gaps, kicks, snags and speed loss.

See [Puop's clipping demonstration](https://www.youtube.com/watch?v=S0l_T1atPIc&t=613s), including curves at 12:00 and convex surfaces at 12:45.
