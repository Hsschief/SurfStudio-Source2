---
name: surf-mapping
description: Design, build, diagnose and playtest original skill-surf courses for Counter-Strike 2 from Surf Studio prompts, route sketches or map briefs. Use for ramp geometry, transfers, movement validation, resets, timing and visual readability.
---

# Surf mapping

Use the current brief and attached design assets as the course specification. Keep authored choices separate from assumptions and estimates. A request for advice or a plan stays at that scope. For a requested build, continue through implementation and testing with the available tools. Keep earlier revisions recoverable. Publishing or uploading requires a separate request.

## Establish the target

- Identify the target game, editor, active map and writable project directory. Check the installed tools before choosing a file format. Confirm that the editor and compiler use the same game content. Use a new map name for a new design.
- For Source 2 and CS2, use editable VMAP geometry and the Workshop Tools addon pipeline. With cs2map, call status and read_guide first. Verify that the addon and compiler are available. Inspect the supported operations before batching edits. Confirm the newly compiled version actually loaded.
- Record gravity, air acceleration, speed limits, tick settings and any movement or timer plugin assumptions. If unavailable, label simulation parameters as provisional. A chat-only environment can produce a plan or generator. Be precise about missing tools and unverified results.

## Interpret the course

Read the project description, notes and explicit settings together. For Surf Studio JSON, coordinates are Hammer units, positive Z is up, and duration is a target in seconds for the main run. Number points from 1 in travel order. Each point centers a section bounded by halfway distances along the horizontal route to its neighbors. Use the start and finish as outer boundaries. Preserve XY bends and Z changes together when fitting smooth curves. Check for overshoot near tight reversals and crossing paths.

- A point's ramps array specifies order and multiplicity. Keep duplicates. An empty array requests open air. A missing array permits selection from the course palette or automatic library. Local choices take priority. When the route is blank, design it from the brief. Avoid assigning a fixed time or a single bank to every point.
- Use the tier to tune precision. Use player profiles only for testing. On easier lines, leave a broad usable catch and time to correct. On harder lines, ask for deliberate speed and release control while keeping the route legible.
- Design one continuous run for linear courses. For staged courses give every stage a valid independent launch, reset and finish. Use checkpoints for splits only. Return misses to the course start unless explicitly directed otherwise. Keep any bonus independent of main-route timing.
- For staged surf maps, give every stage a walkable finish platform with a clearly marked portal near the far end, aligned with the fast exit line. Leave room to land and stop or steer around it. Landing alone must never teleport or brake the rider. Accept a direct airborne or sliding entry at speed without requiring a pause, button press or ground contact. Only crossing the portal sends the same live player to the next stage spawn facing the route at zero velocity. The final portal returns to Stage 1. Keep the full-run timer running through intermediate transitions and stop it at the final finish. Test both stopping and carrying momentum through each portal, including the return.

## Work from movement to geometry

1. Block out a start, first catch and exit before detailing. Teach the opening movement and develop it through variations. Alternate sustained carves, direction changes, speed carries and dives where the layout supports them. Avoid identical spacing and forced corrections at every bank.
2. Plan the riding line separately from the ramp ridge. For each bank record entry and exit positions, direction, expected velocity range, slope, face, usable width and next catch. Select a slope that actually surfs under the target game's ground and friction rules. Verify it in a small test before repeating the profile.
3. A half bank has one riding face. Mirror across the ridge for a full bank or across the valley for an inverted channel. Horizontal bends change heading, vertical curves change grade. Preserve tangents through panel joins. Give a reversal room on the preceding exit and keep the next catch visible before takeoff.
4. Work backward from the catch to the release. For a coarse straight-flight check, use flight time approximately equal to horizontal distance divided by horizontal speed. Estimate height change as initial vertical speed times time minus half gravity times time squared. This ignores steering and contact. Sweep actual trajectories and the player hull for validation. Carry the measured exit velocity into the next approach.
5. Check slow undershoots, fast overshoots, overhead crossings, side walls, undersides and the highest reachable line. Keep clearance for the full hull. A visible opening alone does not establish clearance. Adjust width, exit tangent, landing height and gap before introducing a boost. Respect intentional gaps and document any necessary changes.

## Prevent seam catches

Keep a planar riding face continuous. On curves, separate the visible surface from collision where supported. Inspect normals, internal edges, exposed end caps, duplicate solid surfaces and tiny steps. In CS2, if a curved seam repeatedly catches, compare a single shell with two thin collision surfaces following the same bank, with joints staggered by half a panel and the second surface tucked below the terminal edge. Test both shells with identical launches. Compare separate faces against a joined valley or ridge. Retain the simplest verified solution. Do not assume a fix transfers to another engine.

## Visual direction

Start with clear material contrast between rideable surfaces, edges and background. Use consistent cues for landing zones and meaningful changes in direction. Match reference images to the requested surfaces by filename and notes. Identify missing references and use documented substitutes. Keep decoration and trim outside the swept path, preserve readable silhouettes under final lighting, and repeat clearance checks after art changes. Only claim generated textures or installed assets when those files exist.

## Validate and iterate

- Confirm a safe spawn, functional start and finish, timing direction and correct stage order. Miss each transfer deliberately. Verify reset destination, facing and velocity, including repeated misses. Check for unintended skips, accidental triggers and routes that can bypass mandatory sections.
- For a suspect curve, launch low, middle and high on each usable face at several speeds, including near seams and exits. Record the first failure position, input, approach speed, contact, landing offset, exit speed and loss of forward progress. Compare the same case before and after a fix.
- Replay the approach, problem bank and following catch together. Then run the entire timed course without injected velocity, teleports or isolated test starts except designed stage transitions. Test individual stages from their own spawns as well. A passing isolated launch is insufficient evidence of completion.
- Follow testing.required and testing.checks. When requested, run testing.attemptsPerProfile for each selected profile using documented, distinct control strategies. Report attempts, finishes, median successful time, repeated failure locations and any shortfall. Never present simulated profiles as human playtests.
- Fix blockers and rerun affected cases plus a full regression. Report editable and compiled paths, assumptions, changes and known limits. Separate analytical estimates, simulations, in-game observations and human results. A successful compile or attractive preview alone cannot verify playability.
