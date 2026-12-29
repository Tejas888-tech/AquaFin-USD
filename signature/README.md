# AquaFin · Signature Model Yacht

Double-click `Open_Signature_Dubai_Ride_Isaac_5_1.cmd` in the project folder. The launcher opens a separate scene in Isaac Sim 5.1 and starts the 4 minute 54 second loop. Keep `Signature_Model_Yacht_Dubai.usdc`, `Materials`, `signature`, and `generate_waterfront_isaac_sim.py` together. Set `ISAAC_SIM_51` to the installation folder if you move Isaac Sim.

- **Replay** starts at Dubai Marina. **Previous** and **Next** change landmarks. **Pause** lets you explore while the boat is stationary.
- **Full ride** returns to the moving scenic camera at the current point in the trip. **Stern** and **Dolphins** track the boat from outside.
- The ride opens maximized in **Smooth 900p**. Click **Smooth 900p** to switch to **Detail 1080p** for a closer look, then click again to return. Both modes use the same geometry and camera route.
- Select a deck or room in the panel to board. Keep the panel or viewport focused. Use **WASD** or the arrow keys to walk, **Q / E** to turn, **U / J** to look up or down, and **R** to return to the selected spot. You can walk with playback running.
- The journey follows AquaFin's scenic, compressed Dubai waterfront. It is an architectural visualization. Distances and relative landmark locations are illustrative.

The USDC contains the animated ship and cameras. If you open it directly, choose **Dubai | Full ride** and press Play. Use the launcher for the controls. Keep the three Signature PNG texture maps and the Signature sky inside the Materials folder.

## Rebuilding after source changes

Close the ride before rebuilding. From the AquaFin project directory, run the following in PowerShell using Node.js and the Python shipped with Isaac Sim 5.1.

```powershell
& 'C:\Omniverse\isaac-sim-standalone-5.1.0-windows-x86_64\kit\python\python.exe' -B .\signature\build.py
```

This reads the local island USDZ, Three.js module in `index.html`, and the coast and camera functions in `voyage`. It writes the ride USDC and its own sky lighting map. The original island stage and web dashboard are independent. The launcher logs the current chapter to `.isaac51/voyage-status.txt` and saves missing views of the 3D scene under `Previews/Isaac/Signature_*.png`.

`surface.py` builds the Gulf wave normals and an opaque, contoured foam mesh that stays above the water. The build uses NumPy and Pillow from Isaac Sim. To inspect the moving Atlantis shot, set `AF_RIDE_START` to `4` in the launching process. Normal launches start at Dubai Marina. Set `AF_RIDE_PREVIEWS` to `1` to refresh the native previews once per session.
