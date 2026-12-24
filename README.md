# AquaFin-USD

[**Open the interactive Dubai Harbour resort dashboard**](https://tejas888-tech.github.io/AquaFin-USD/) · [View the Isaac Sim gallery](https://tejas888-tech.github.io/AquaFin-USD/Previews/) · [Download the original MP4s](https://github.com/Tejas888-tech/AquaFin-USD/releases/tag/walkthroughs-v1)

[![Aerial view of the island, villas and marina](videos/island.jpg)](https://tejas888-tech.github.io/AquaFin-USD/)

Explore a 600 × 450 m island concept with three hotel towers, beachfront and overwater villas, a 36-berth marina and autonomous electric buggies. The default scenario has 24 villas. Select a dependency graph node to inspect that part of the island, adjust the scenario, or export the figures as CSV. All financial values are illustrative and expressed in AED.

## Walkthroughs

Choose **Walkthroughs** in the dashboard header, or **Videos** on a phone. The chapter selector jumps directly to each stop. Close the player to resume the interactive simulation. The videos are silent Full HD renders from NVIDIA Isaac Sim 5.1 at 24 frames per second.

| Watch | Duration | Chapters | Original MP4 |
| --- | ---: | ---: | ---: |
| [Island and resort](https://tejas888-tech.github.io/AquaFin-USD/#film=island) | 1:51 | 14 | [337 MB](https://github.com/Tejas888-tech/AquaFin-USD/releases/download/walkthroughs-v1/01-Island-Resort.mp4) |
| [Signature villa](https://tejas888-tech.github.io/AquaFin-USD/#film=villa) | 1:14.5 | 9 | [136 MB](https://github.com/Tejas888-tech/AquaFin-USD/releases/download/walkthroughs-v1/02-Signature-Villa.mp4) |
| [Motor yacht](https://tejas888-tech.github.io/AquaFin-USD/#film=yacht) | 1:10 | 12 | [123 MB](https://github.com/Tejas888-tech/AquaFin-USD/releases/download/walkthroughs-v1/03-Motor-Yacht.mp4) |
| [Autonomous buggy](https://tejas888-tech.github.io/AquaFin-USD/#film=buggy) | 1:00 | 7 | [114 MB](https://github.com/Tejas888-tech/AquaFin-USD/releases/download/walkthroughs-v1/04-Autonomous-Buggy.mp4) |

## Explore in 3D

- Orbit, pan and zoom from the aerial view. Use the camera menu to enter the hotel, villa or yacht, or follow the buggy.
- Inside a room, drag to look around and use WASD, arrow keys or the onscreen buttons to walk. Try the villa lift, the lobby robot controls and the smart room lighting.
- For offline viewing, download and extract the repository. Keep the `videos` folder beside `index.html`, then open the HTML file in a WebGL-capable browser. On Windows, `Open_AquaFin_Chrome.cmd` opens the dashboard.

## OpenUSD and Isaac Sim 5.1

On Windows, extract the project and run `Open_AquaFin_Isaac_5_1.cmd` for the live island tour and camera-specific aerial exposure. If needed, set `ISAAC_SIM_51` to the local installation directory containing the `kit` and `apps` folders.

Use `View_AquaFin_Interiors.cmd` for the path-traced lobby or `Walk_Aboard_Yacht_Isaac_5_1.cmd` to board the yacht. Keep the [materials and credits](Materials/Sources.md) with the USDA stage. The USDZ contains its own textures.

The [Python generator](generate_waterfront_isaac_sim.py) includes camera, regeneration and scripting instructions. The [financial report](AquaFin_Financial_Report.txt) records the illustrative default scenario.
