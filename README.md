# AquaFin-USD

[**Open the interactive Dubai Harbour resort dashboard**](https://tejas888-tech.github.io/AquaFin-USD/) · [View the Isaac Sim gallery](https://tejas888-tech.github.io/AquaFin-USD/Previews/) · [Download the original MP4s](https://github.com/Tejas888-tech/AquaFin-USD/releases/tag/walkthroughs-v1)

[![Aerial view of the island, villas and marina](videos/island.jpg)](https://tejas888-tech.github.io/AquaFin-USD/)

Explore a 600 × 450 m island concept with three hotel towers, beachfront and overwater villas, a 36-berth marina and autonomous electric buggies. The default scenario has 24 villas. Select a dependency graph node to inspect that part of the island, adjust the scenario, or export the figures as CSV. All financial values are illustrative and expressed in AED.

## Dubai yacht tour

[**Start the full Dubai ride**](https://tejas888-tech.github.io/AquaFin-USD/?ride=1#voyage) · [Explore the decks](https://tejas888-tech.github.io/AquaFin-USD/#voyage) · [Isaac Sim 5.1 controls](signature/README.md)

Open **Dubai yacht tour** in the AquaFin header (**Sail** on a phone) to board the **Signature Model Yacht**. Choose **AquaFin** to return to the island with your scenario intact.

- **Dubai ride** follows the coast from Dubai Marina to Dubai Creek. Allow about five minutes at Sport speed. The 11 chapters include a flight above the Palm, a water-level pass with dolphins and sunset over the city. Use the arrows or route slider to skip ahead and Space to pause or resume. Drag to take over the camera. Add `?ride=1#voyage` to the dashboard URL to start the ride directly.
- **Guided tour** takes you through the three decks. Select a room to leave the cinematic ride and walk around while the yacht sails.
- Start in **Stern panorama** for a view of the glass pool, lit stairs and swim platform. Choose **Atlantis** from the coastal stops to frame the hotel behind the yacht. Select **Marine life** to watch dolphins and trevally alongside the bow.
- The Signature model is docked at **Yacht 05** and also sails offshore. Walk aft around the pool lounge and down either staircase to the swim platform. The **Sky bar** and **Spa bar** are on the upper deck. The shorter marina yachts share the cabin layout and have a smaller stern.
- Walk with WASD, the arrows or the touch stick. Drag to look, or turn with Q and E. Use the stairs by the galley to reach the cabins and the stern stairs to reach the flybridge. The location menu also takes you directly to each room.
- Press F to sit or stand. Press Space to pause or resume sailing. Choose a coastal stop, use **Look ashore** to follow a landmark and change the speed, sea state or time of day. The speaker enables optional wind, water and engine sound. H hides the controls.
- Select **VR** with a WebXR headset connected on HTTPS or localhost. Use the left stick to walk and the right stick to snap turn. The left trigger changes the coastal stop and the right trigger changes the room. The left grip pauses or resumes the cruise and the right grip toggles the seat.
- The route is a compressed 3D interpretation of the Dubai coast for sightseeing. Adding #voyage to the dashboard URL opens it directly.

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
- For offline viewing, download and extract the repository. Keep the `videos` and `voyage` folders beside `index.html`, then open the HTML file in a WebGL-capable browser. On Windows, `Open_AquaFin_Chrome.cmd` opens the dashboard.

## OpenUSD and Isaac Sim 5.1

On Windows, extract the project and run `Open_AquaFin_Isaac_5_1.cmd` for the live island tour and camera-specific aerial exposure. If needed, set `ISAAC_SIM_51` to the local installation directory containing the `kit` and `apps` folders.

Use `View_AquaFin_Interiors.cmd` for the path-traced lobby or `Walk_Aboard_Yacht_Isaac_5_1.cmd` to board the yacht. Keep the [materials and credits](Materials/Sources.md) with the USDA stage. The USDZ contains its own textures.

For the **11-stop Dubai ride in Isaac Sim**, [download the project](https://github.com/Tejas888-tech/AquaFin-USD/archive/refs/heads/main.zip), extract it and double-click `Open_Signature_Dubai_Ride_Isaac_5_1.cmd`. This opens `Signature_Model_Yacht_Dubai.usdc` with the ride controls. Select **Full ride** for the moving camera, **Stern** or **Dolphins** for exterior views, or choose a room to walk aboard. The launcher targets 60 FPS at 1280 × 720. Performance depends on your hardware and other running applications.

In the Isaac Sim island tour, **Stern** and **Dolphins** follow the lead cruising yacht. Choose **Lounge aft**, **Stern pool**, **Swim step**, **Sky bar** or **Spa bar** to walk aboard. **Atlantis**, **Burj** and **Dubai** show the waterfront architecture. The four recorded walkthroughs show the earlier design.

The [Python generator](generate_waterfront_isaac_sim.py) includes camera, regeneration and scripting instructions. The [financial report](AquaFin_Financial_Report.txt) records the illustrative default scenario.
