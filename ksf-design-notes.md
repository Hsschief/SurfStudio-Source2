# Design observations from [KSF Maps](https://ksf.surf/maps)

Across the 721 maps with usable area totals after the material-name filter, 51° was the most frequent per-map leading angle (119 maps). Both 45° and 49° led on 94 maps each. The filter samples large inclined faces, including scenery. When a prompt asks for a gentle or aggressive bank, use these angles as candidates in a controlled launch test. Choose the final angle using entry speed, available landing width and whether the rider can make the next transfer.

Of 727 measured maps, 725 contain a teleport trigger and 389 contain a push trigger. Entity counts alone cannot locate a reset, bonus entrance or main-route boost. For Meridian, describe the intended recovery destination and the speed a rider should carry after a miss. Verify the recovery by deliberately missing the transfer in CS2.

| Map | Evidence in the Source 1 file | Idea to test |
| --- | --- | --- |
| surf_phantasia | Purple tile and marble recur on large inclined surfaces. Invisible and trigger materials account for more measured slope area than any individual visible material. | Try one recognizable riding-surface material across a sequence of transfers. Give the landing a visible edge and check its readability from the preceding exit. |
| surf_goliath | Concrete floor and wall materials dominate the visible-material entries. The geometry sample contains 1,363 faces within half a degree of 45°. | Build a short sequence with a consistent bank angle and vary the approach direction. Test whether the rider can predict the landing from the launch. |
| surf_atonement | Concrete, metal pipe, grate and teal waterfall materials appear in the inclined-face sample. The angle distribution includes substantial groups around 45°, 48°, 53° and 55°. | Prototype a bank-angle transition in greybox. Use a material change as a cue only after a steered run confirms where the rider needs to react. |

## What the measurements support

The angle histogram counts BSP faces of at least 4,096 square Source units with upward-facing normals in the sampled slope range. One curved bank can compile to many faces. Decorative geometry and trigger volumes also contribute. The counts cannot identify the playable route or give the number of ramps. Material names suggest a palette. Lighting, first-person sightlines, entry speed, recovery margin and the timing of successive inputs require separate evidence.

For a request such as “make the next transfer forgiving,” specify the launch point, visible landing area and acceptable entry-speed range. Use the [collision and replay notes](staggered_surf_collision.md) to test both banks, then complete a steered run through the preceding and following transfer. Record launch speed, landing location, exit speed and any seam catch. Apply the findings to original Source 2 geometry.
