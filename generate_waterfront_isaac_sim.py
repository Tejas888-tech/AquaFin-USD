r"""AquaFin-USD: Net-Zero Luxury Waterfront Resort & Smart Marina Dependency Twin (Dubai Harbour Concept)

Windows with Isaac Sim 5.1:
    Open_AquaFin_Isaac_5_1.cmd  # start the live island tour and the patrol
    View_AquaFin_Interiors.cmd   # path-traced lobby, paused for light accumulation
    Keep Materials beside the USDA. The USDZ is a self-contained copy.
    Choose Stern to follow the Signature Model Yacht, then Spa bar or Lounge aft to walk aboard.
    Dolphins follows the bow wave. Atlantis and Dubai frame the two shorelines.
    The launcher also refreshes AquaFin_Financial_Report.txt from the open stage.
    In Island tour, choose a room. Tap or hold Forward / Back, WASD or arrows.
    Q and E turn. R resets the view. In Lobby, M or Manual hands you the robot.
    Auto returns to walking and sends the robot back on patrol. Use Play for animation.
    Keep the tour panel or viewport focused for the keyboard shortcuts.
    Press L in the villa to ride between floors and C for the salon curtains.
    Pool deck shows the west swimming pontoon and its cabanas.
    Choose Stern, Lounge aft, Spa bar or Dolphins for the offshore tracking views.
    On Yacht 05 or an offshore boat take either aft stair to the swim platform.
    Select Saloon, Cabins or Flybridge to board. Stairs beside the galley
    lead down. Stairs at the stern lead up. Cruise switches between a boat
    offshore and Yacht 05. Next yacht cycles the fleet. Aerial returns to the island.

Standalone (usd-core or Isaac Sim's Python):
    python generate_waterfront_isaac_sim.py
    python generate_waterfront_isaac_sim.py --sync-web  # also update data inside index.html

In the Isaac Sim Script Editor, save any open stage first, then run:
    import runpy
    aqua = runpy.run_path(r"C:\AquaFin-USD\generate_waterfront_isaac_sim.py")
    aqua["launch_in_kit"]()
In the viewport select HotelLobbyCam, VillaLivingCam, VillaSuiteCam,
OceanDiningCam, VillaTwinCam, MarbleBathCam, AquariumSpaCam, YachtSaloonCam,
YachtCabinCam or YachtBridgeCam. YachtViewCam and BeachfrontCam show the exteriors. The launcher
defaults to RenderCam. SolarCanopiesCam, CoolingLoadCam, DEWASavingsCam,
ESGValuationCam, VillasADRCam, TotalCapExCam, PaybackCam and MarinaPierCam
frame the island systems. FollowBuggyCam tracks the pilot shuttle. The launcher
selects the matching utility or capital overlay when changing cameras. On /World/Utilities choose solar, cooling or dewa
from the flow variant set to show the corresponding service network. Set AQUAFIN_VIEW to a camera name to start inside.
At Villa_03/Interior use the villaView and smartRoom variant controls.
Press Play. Use aqua["stop_live"]() to release the update subscription.
Opening just the USDA also works, using the baked patrol. All lengths are
metres. +Y points inland, +Z up. All financial inputs are illustrative AED.
"""
from __future__ import annotations

import base64
import asyncio
import contextlib
import importlib.util
import io
import json
import math
import os
import random
import sys
from pathlib import Path
from math import cos, sin, pi, radians, sqrt, atan2, degrees

# Windows Kit standalone Python can run offline before the USD extension loads.
if importlib.util.find_spec("pxr") is None and sys.platform == "win32":
    kit = Path(sys.executable).resolve().parents[1]
    if kit.name.lower() == "kit":
        packages = sorted((kit.parent / "extscache").glob("omni.usd.libs*"))
        bundle = next((p for p in reversed(packages) if (p / "pxr").is_dir()), None)
        if bundle:
            sys.path.insert(0, str(bundle))
            _dlls = [os.add_dll_directory(str(p)) for p in
                     (bundle / "bin", kit, kit / "kernel/plugins") if p.is_dir()]

from pxr import Gf, Sdf, Usd, UsdGeom, UsdLux, UsdPhysics, UsdShade, Vt

TITLE = "AquaFin-USD: Net-Zero Luxury Waterfront Resort & Smart Marina Dependency Twin (Dubai Harbour Concept)"
ROOT = Path(__file__).resolve().parent
FILE = ROOT / "Dubai_Waterfront_Resort_Twin.usda"
AERIAL_EV = 0.5  # Match the web masterplan. Only RenderCam gets this offset.
HOTEL, VILLAS, PLANT, MARINA = ZONES = (
    "Hotel_Tower", "Beachfront_Villas", "Solar_District_Cooling", "Marina_Promenade"
)
# Shared illustrative development assumptions. All cash flows are annual AED.
A = dict(villas=24, solar=True, ai=True, fleet=True,
         occupancy=.78, adr=28_700, days=365, coolingShare=.70, coolingCostPerKwh=.50, solarSaving=.34,
         recovery=.30, wasteShare=.45, aiSaving=.24, fleetSaving=.30, guestBase=88, guestGain=6,
         towerCost=311_000_000, villaCost=25_600_000, plantCost=78_000_000, marinaCost=61_000_000,
         towerSales=129_000_000, marinaSales=26_000_000, towerBill=22_680_000,
         villaBill=540_000, plantBill=8_500_000, marinaBill=4_500_000,
         fixedFacilities=26_000_000, villaFacilities=420_000,
         solarCost=58_000_000, canopyCost=1_250_000, aiCost=13_000_000,
         fleetCost=12_000_000, carbon=1_200_000, otherCostShare=.38,
         solarUplift=.035, aiUplift=.015, baseCoverage=28, solarCoverage=82,
         cop=4.65, farmKw=1860, towerKw=3220, canopyKw=14.5)
ROUTE = dict(west=-91, east=91, y=51.7, radius=2.4, z=1.11, seconds=60, start=72)
FPS = 30
TIP = degrees(math.acos(-96/224))
HOTEL_XY = (0, 93)
FLAG_XY = (123, 66)
# Each entry gives a fixed camera eye and focus, in site metres.
VIEWS = dict(SolarCanopies=([172,-19,60],[58,79,25]),
             CoolingLoad=([66,105,57],[0,165,3]),
             DEWASavings=([160,-334,472],[0,34,10]),
             VillasADR=([65,-97,63],[144,-16,3]),
             ESGValuation=([378,-570,500],[0,12,6]),
             TotalCapEx=([65,-439,640],[0,4,5]),
             Payback=([-193,-535,541],[0,6,5]),
             PoolDeck=([-272.7,-184.7,18.7],[-289.7,-159.7,1.78]),
             YachtView=([-111.41,-17.93,9.871],[-84.019,-42.314,4.572]),
             Atlantis=([14,1115,81],[0,1466,36]),
             DubaiMarina=([-375,1133,27],[-489,1531,98]),
             MarinaApartments=([440,1371,12],[380,1544,48]),
             SkyTerraces=([336,1188,29],[269,1396,49]),
             BurjAlArab=([1036,1098,42],[1160,1420,100]),
             Beachfront=([115.92,46.47,8.32],[123,65.27,4.018]),
             MarinaPier=([66,-73,22],[130,-24,4]))

# Each value is (sRGB swatch, roughness, metallic, emission intensity).
MATS = {
    "Porcelain": ("faf8f5", .32, .04, 0), "Limestone": ("e9d7bd", .62, 0, 0),
    "Champagne": ("d4af37", .23, .77, 0), "Bronze": ("ae7547", .31, .5, 0),
    "Navy": ("0f2537", .24, .28, 0), "Emerald": ("0e6b50", .28, .24, 0),
    "Glass": ("347987", .13, .48, 0), "ReefGlass": ("60b4b3", .16, .44, 0),
    "AzureGlass": ("27637b", .13, .5, 0), "SkyGlass": ("94c9cb", .18, .41, 0),
    "Solar": ("183d59", .2, .45, 0), "PVCell": ("245273", .21, .47, 0),
    "Alloy": ("acc2c6", .27, .7, 0), "Graphite": ("33434a", .48, .38, 0),
    "Tire": ("1e242b", .72, .02, 0), "Sea": ("159ea9", .15, .2, 0),
    "Lagoon": ("20d6df", .14, .22, .09), "Tile": ("28acb9", .26, .1, 0),
    "Sand": ("f3d6a6", .88, 0, 0), "Rock": ("bfae97", .87, 0, 0),
    "Timber": ("ba8559", .62, 0, 0), "Teak": ("deae7e", .56, 0, 0),
    "Walnut": ("7f5035", .66, 0, 0), "Grass": ("7aab61", .88, 0, 0),
    "Lawn": ("518459", .87, 0, 0), "Leaves": ("286542", .77, 0, 0),
    "Palm": ("398458", .7, 0, 0), "Frond": ("73a347", .66, 0, 0),
    "Shade": ("1c533e", .73, 0, 0), "Flower": ("e27774", .5, 0, 0),
    "Coral": ("e56e44", .42, .04, 0), "Canvas": ("ffe7bc", .87, 0, 0),
    "Citrus": ("c38324", .187,.13,.013), "WarmLamp": ("ffcd74", .3, 0, 2.2), "Signal": ("23efc7", .22, 0, 1.25),
    "LagoonFringe": ("38c7bf",.23,.17,.03), "Shallows": ("69d9cf",.2,.17,.04),
    "Foam": ("c5fcf3",.28,.06,.25), "Band": ("24baca",.31,.2,.24),
    "Ruby": ("ea423b", .26, 0, .7)
}


def rotate(x, y, angle):
    a = radians(angle)
    return x*cos(a)-y*sin(a), x*sin(a)+y*cos(a)


def rounded(x, y, w, d, r, steps=6, yaw=0):
    """Counterclockwise rounded rectangle."""
    r = min(r, w/2-.0001, d/2-.0001)
    points = []
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for k in range(steps+1):
            t = pi*.5*(i+k/steps)
            u, v = rotate(sx*(w*.5-r)+r*cos(t), sy*(d*.5-r)+r*sin(t), yaw)
            points.append((u+x, v+y))
    return points


class Model:
    """Material-batched indexed triangles in local coordinates, shared by USD and WebGL."""
    def __init__(self):
        self.data = {}

    def mesh(self, m, pts, faces):
        verts, indices = self.data.setdefault(m, [[], []])
        offset = len(verts)//3
        verts.extend(round(float(v), 4) for p in pts for v in p)
        for face in faces:
            for i in range(2, len(face)):
                indices.extend((offset+face[0], offset+face[i-1], offset+face[i]))

    def loft(self, m, rings, caps=True):
        n = len(rings[0])
        last = n*(len(rings)-1)
        faces = []
        for base in range(0, last, n):
            for i in range(n):
                a, b = base+i, base+(i+1) % n
                faces.append((a, b, b+n, a+n))
        if caps:
            faces += [list(reversed(range(n))), list(range(last, last+n))]
        self.mesh(m, [p for ring in rings for p in ring], faces)

    def slab(self, m, pts, z, height):
        self.loft(m, [[(x, y, h) for x, y in pts] for h in (z, z+height)])

    def box(self, m, x, y, z, w, d, h, yaw=0):
        corners = [rotate(u*w/2, v*d/2, yaw) for u, v in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.slab(m, [(x+u, y+v) for u, v in corners], z-h/2, h)

    def deck(self, m, x, y, z, w, d, h, r, yaw=0, steps=5):
        self.slab(m, rounded(x, y, w, d, r, steps, yaw), z-h/2, h)

    def cyl(self, m, x, y, z, r, h, n=16, top=None):
        self.loft(m, [[(x+rad*cos(2*pi*i/n), y+rad*sin(2*pi*i/n), alt)
                       for i in range(n)] for rad, alt in ((r, z-h/2), (top if top is not None else r, z+h/2))])

    def rod(self, m, a, b, r, n=7):
        direction = (Gf.Vec3d(*b)-Gf.Vec3d(*a)).GetNormalized()
        normal = Gf.Cross(direction, Gf.Vec3d(0, 0, 1) if abs(direction[2]) < .95 else Gf.Vec3d(0, 1, 0)).GetNormalized()
        across = Gf.Cross(direction, normal)
        self.loft(m, [[Gf.Vec3d(*p)+r*(normal*cos(2*pi*i/n)+across*sin(2*pi*i/n))
                       for i in range(n)] for p in (a, b)])

    def bush(self, m, x, y, z, w, d, h, n=7):
        self.loft(m, [[(x+w*cos(i*2*pi/n+tilt)*s, y+d*sin(i*2*pi/n+tilt)*s, z+h*level)
                       for i in range(n)] for level, s, tilt in ((-.85,.51,0),(-.1,1,.17),(.68,.73,.4),(.98,.24,.55))])

    def border(self, m, pts, z, height, thickness):
        for (x, y), (u, v) in zip(pts, pts[1:]+pts[:1]):
            self.box(m, (x+u)/2, (y+v)/2, z, math.hypot(u-x,v-y)+.012, thickness,
                     height, degrees(atan2(v-y,u-x)))

    def panels(self, x, y, z, w, d, nx, ny):
        self.box("Alloy", x, y, z-.06, w+.09, d+.09, .1)
        self.box("Solar", x, y, z, w, d, .045)
        for i in range(nx):
            for j in range(ny):
                self.box("PVCell", x+w*((i+.5)/nx-.5), y+d*((j+.5)/ny-.5),
                         z+.03, w/nx-.055, d/ny-.055, .024)
        for j in range(1, ny):
            self.box("Alloy", x, y+d*(j/ny-.5), z+.04, w, .027, .018)

    def lounger(self, x, y, z, color="Porcelain"):
        self.box("Walnut", x, y, z+.13, .63, 1.71, .24)
        self.box(color, x, y, z+.29, .67, 1.78, .13)
        self.box("Canvas", x, y+.61, z+.43, .62, .45, .19)
        self.box("Emerald", x, y-.5, z+.365, .68, .26, .019)

    def shade(self, x, y, z, r=1.15, color="Canvas"):
        self.cyl("Timber", x, y, z+.99, .04, 1.98, 8)
        for i in range(12):
            pts = [(x, y, z+2.15)]
            for j in (i, i+1):
                pts.append((x+r*cos(j*pi/6), y+r*sin(j*pi/6), z+1.76))
            self.mesh(color if i % 2 else "Porcelain", pts, [(0,1,2)])
        self.cyl("Bronze", x, y, z+2.15, .045, .14, 8)


def tower_level(lobby=False):
    a = Model()
    # Parallel circular arcs and rounded end bays form the sweeping balcony.
    h = 4.2 if lobby else 3.05
    radius, width, depth = 31, 12.1 if lobby else 10.9, 5.3 if lobby else 4.8

    def arc(t, d):
        return (radius+d)*sin(t), radius+1.45-(radius+d)*cos(t)

    def ribbon(m, inner, outer, z, thick):
        angles = [width/radius*(2*i/30-1) for i in range(31)]
        for t, u in zip(angles, angles[1:]):
            a.slab(m, [arc(t,outer), arc(u,outer), arc(u,inner), arc(t,inner)], z, thick)
        for sign in (-1, 1):
            t = sign*width/radius
            center = arc(t,(inner+outer)/2)
            r = (outer-inner)/2
            pts = [(center[0]+r*cos(i*pi/16-pi/2-t+(pi if sign<0 else 0)),
                    center[1]+r*sin(i*pi/16-pi/2-t+(pi if sign<0 else 0))) for i in range(17)]
            a.slab(m, pts, z, thick)

    ribbon("Limestone", -depth-1, depth+1, .0, .14)
    ribbon("Porcelain", -depth-1.08, depth+1.08, .14, .36)
    ribbon("Champagne", -depth-1.1, depth+1.1, .465, .055)
    ribbon("Glass" if not lobby else "AzureGlass", -depth, depth, .51, h-.51)
    for sign in (-1, 1):
        for i in range(20):
            t, u = (width/radius*(j/10-1) for j in (i,i+1))
            mid = (t+u)/2
            x, y = arc(mid, sign*(depth+.022))
            tint = ("AzureGlass","Glass","Glass","ReefGlass","Glass")[i % 5]
            a.box(tint, x, y, (h+.51)/2, (radius+sign*depth)*(u-t)-.055, .045, h-.55, -degrees(mid))
            x, y = arc(t, sign*(depth+.08))
            a.box("Navy", x, y, (h+.51)/2, .073, .14, h-.51, -degrees(t))
            if i % 4 == 0 or lobby:
                a.box("Bronze" if not lobby else "Champagne", x, y, (h+.51)/2,
                      .118, .46, h-.51, -degrees(t))
            if not lobby:
                x, y = arc(mid, sign*(depth+.94))
                length = (radius+sign*(depth+.94))*(u-t)
                a.box("SkyGlass", x, y, .805, length, .04, .58, -degrees(mid))
                a.box("Porcelain", x, y, 1.13, length+.015, .065, .055, -degrees(mid))
        x, y = arc(sign*width/radius, 0)
        for i in range(-6,7):
            t = i*pi/13-sign*width/radius
            a.box("Champagne" if i % 4 == 0 else "Navy", x+sign*(depth+.04)*cos(t),
                  y+sign*(depth+.04)*sin(t), (h+.5)/2, .13, .11, h-.5, degrees(t))
    if not lobby:
        for u in (-8, 0, 8):
            x, y = arc(u/radius, depth+.51)
            a.box("Porcelain", x, y, .75, 1.36, .53, .44, -degrees(u/radius))
            a.bush("Palm", x, y, 1.04, .73, .33, .34)
    return a


def crown():
    a = Model()
    a.deck("Porcelain", 0, 1.6, .1, 32, 11.4, .36, 5.6)
    a.deck("Champagne", 0, 1.6, .315, 31.8, 11.2, .07, 5.5)
    a.deck("Grass", 0, 1.6, .38, 31.38, 10.95, .07, 5.4)
    a.deck("Limestone", 0, 1.5, .44, 26, 9, .1, 4.3)
    a.deck("AzureGlass", -2, 2, 1.57, 17, 6, 2.2, 2.9)
    a.deck("Porcelain", -2, 2, 2.78, 18.5, 7.7, .28, 3.7)
    a.panels(-2, 2, 3, 13, 6, 10, 4)
    a.deck("Porcelain", 10, 1.4, .58, 6.8, 6.1, .23, 2.7)
    a.deck("Lagoon", 10, 1.4, .71, 6.4, 5.7, .07, 2.6)
    for i in range(11):
        a.bush("Frond" if i%2 else "Palm", -10+i*1.85, -2.88, .75, .8, .49, .54)
    for i in (-1,1):
        a.cyl("Alloy", -5+i*.56, 2, 4.42, .055, 2.8, 7)
        a.cyl("Ruby", -5+i*.56, 2, 5.86, .075, .11, 7)
    return a


def villa(layer="complete"):
    a = Model()
    a.deck("Coquina",0,0,.17,8.03,12.55,.34,.174)
    for i in range(43):
        x=-3.906+i*.186
        a.box(("DeckOak","PaleTeak","DeckOak","WalnutSilk","PaleTeak")[i%5],x,-3.674,.379,.183,5.163,.111)
    # Honed stone coping, glass mosaic front and a recessed catch trough.
    a.deck("PearlStone",-.98,-4.455,.541,5.609,3.726,.319,.122)
    a.box("Tile",-.98,-4.538,.689,5.294,3.476,.071)
    a.box("Lagoon",-.98,-4.54,.723,5.25,3.45,.038)
    a.box("Tile",-.98,-6.32,.467,5.31,.066,.538)
    a.box("Lagoon",-.98,-6.361,.491,5.279,.018,.492)
    a.box("Coquina",-.98,-6.503,.119,5.551,.414,.239)
    a.box("Lagoon",-.98,-6.502,.251,5.346,.301,.026)
    for i in range(4):
        a.box("PoolGrout",-.98,-6.368,.344+i*.101,5.278,.007,.005)
    for x in (-3.677,1.72):
        a.box("PearlStone",x,-4.551,.733,.144,3.729,.098)
    if layer=="base":
        for x in (2.333,3.33):
            for s in (-1,1):
                a.box("DarkOak",x+s*.338,-4.689,.582,.065,1.965,.255)
            a.deck("MarineTeak",x,-4.689,.67,.841,2.065,.119,.066)
            cushion(a,"Sheets",x,-4.717,.814,.821,1.974,.202)
            pillow(a,"Biscuit",x,-3.925,1.064,.72,.401,.181,0,.49)
            a.deck("SeaSilk",x,-5.261,.94,.841,.412,.041,.019)
            for dy in (-.14,.14):
                a.box("SunCloth",x,-5.261+dy,.964,.832,.022,.008)
        a.cyl("DeckOak",2.851,-3.19,.521,.268,.193,20)
        a.cyl("PaleTeak",2.851,-3.19,1.591,.032,2.226,12)
        for k in range(10):
            # Catenary fabric between ribs, a vented crown and a bound hem.
            def shade(u,v):
                t=(u+k)*pi/5
                sag=.079*sin(pi*u)*v
                return (2.851+1.003*v*cos(t),-3.19+1.003*v*sin(t),2.798-.395*v-sag)
            for j in range(5):
                u=j/5
                a.mesh("SunCloth",[shade(u,.05),shade(u+.2,.05),shade(u+.2,1),shade(u,1)],[(0,2,1),(0,3,2)])
                a.rod("Dune",shade(u,1),shade(u+.2,1),.012,5)
            a.rod("DeckOak",shade(0,.07),shade(0,1),.017,6)
        a.cyl("MarineSteel",2.851,-3.19,2.839,.051,.127)
        border_garden(a,-3.986,-3.815,.258,5.109,.392,307)
        # Warm, recessed wood soffit, vertical privacy screen and stone returns.
        for s in (-1,1):
            for i in range(26):
                a.box("DeckOak",s*3.744,-1.249+i*.271,1.672,.127,.074,2.426)
            a.box("PearlStone",s*3.621,-1.62,1.681,.225,.309,2.52)
            a.box("Brass",s*3.476,-1.627,1.681,.038,.324,2.518)
            for j in range(3):
                a.box("PaleTeak",s*(3.299-j*.158),-1.846,1.679,.066,.212,2.474)
        a.box("DeckOak",0,-1.721,2.947,7.197,.417,.087)
        for x in (-2.624,-1.277,1.277,2.624):
            a.cyl("Opal",x,-1.78,2.896,.052,.029,12)
        for i in range(6):
            a.box("Coquina",4.586,-4.97+i*.961,.06,.916,.86,.109)
        # Layered shoreline planting breaks the sharp lawn/sand join.
        rng=random.Random(3091)
        for side in (-1,1):
            for j in range(56):
                cx=side*rng.uniform(5.36,9.25)
                cy=rng.uniform(-6.69,-4.922)+.679*sin(cx)
                for k in range(15):
                    t=k*2.4+cy
                    h=rng.uniform(.063,.478)
                    rad=rng.uniform(.05,.32)
                    a.mesh(rng.choice(("Frond","Palm","LeafMid","LeafLight")),
                      [(cx-.019*sin(t),cy+.019*cos(t),-.053),
                       (cx+.019*sin(t),cy-.019*cos(t),-.053),
                       (cx+rad*.33*cos(t),cy+rad*.33*sin(t),h*.729),
                       (cx+rad*cos(t),cy+rad*sin(t),h)],[(0,1,2),(0,2,3)])
            for i in range(4):
                x=side*5.308
                y=-4.628+2.826*i
                a.cyl("DarkOak",x,y,.311,.057,.584,12)
                a.cyl("Opal",x,y,.569,.077,.079,12)
                a.cyl("Brass",x,y,.638,.091,.053,12)
        return a
    for x in (2.34,3.23):a.lounger(x,-4.64,.44)
    a.shade(2.78,-3,.44,.91,"SunCloth")
    for i in range(2):
        z = .42+i*2.89
        x = -.28*i
        a.deck("Porcelain", x, 2.12, z+1.27, 7.49-i*.6, 7.2, 2.56, .32)
        a.box("AzureGlass" if i else "Glass", x, -1.515, z+1.34, 6.92-i*.6, .15, 2.41)
        a.box("Glass", x+3.72-i*.3, 2.34, z+1.34, .13, 4.94, 2.24)
        a.box("ReefGlass",x,5.765,z+1.37,6.91-i*.6,.13,2.27)
        a.box("DeckOak",x-2.11,5.87,z+1.3,1.42,.14,2.56)
        a.box("SkyGlass",x-3.72+i*.3,2.21,z+1.31,.11,4.11,2.18)
        for j in range(6):
            a.box("Walnut",x-2.674+j*.231,5.98,z+1.31,.074,.14,2.52)
        for j in range(4):
            a.box("Bronze",x-.97+j*1.183,5.862,z+1.34,.092,.115,2.41)
        for j in range(7):
            a.box("Bronze", x+(j-3)*(1.14-i*.1), -1.62, z+1.34, .058, .15, 2.47)
        for j in range(9):
            a.box("DeckOak",-3.327+.138*j,-1.73,z+1.339,.058,.24,2.471)
        for j in range(9):
            a.box("PaleTeak",x+3.916-i*.3,1.908+j*.188,z+1.31,.213,.055,2.326)
        a.deck("PearlStone", x,1.99,z+2.71,7.98-i*.6,8.27,.39,.19)
        a.box("DarkOak",x,-2.153,z+2.573,7.528-i*.6,.056,.123)
        a.box("Brass",x,-2.183,z+2.659,7.528-i*.6,.041,.031)
        a.box("PaleTeak",x,-1.794,z+2.493,7.326-i*.6,.64,.06)
        if i:
            a.box("Crystal",.41,-2.03,z+.45,5.04,.045,.87)
            a.box("MarineSteel",.41,-2.03,z+.91,5.07,.065,.055)
            for j in range(4):
                a.box("MarineSteel",-2.07+1.65*j,-2.03,z+.456,.035,.039,.905)
    for x in (-3, .64):
        for y in (-1.08,4.9):
            a.box("Walnut", x,y,7, .14,.14,1.57)
    for i in range(10):
        a.box("Timber", -3.24+i*.46,1.93,7.82,.18,6.77,.2)
    a.panels(-1.19, 2.08, 8, 4.26, 5.88, 4, 4)
    a.deck("Lawn", 2, 2, 6.28, 1.78, 5.67, .15, .26)
    for j in range(5):
        a.bush("Palm" if j%2 else "Frond", 2, .1+j, 6.66, .75, .62, .55)

    border_garden(a,-3.915,-3.829,.258,5.061,.377,119)
    return a
def plant():
    a = Model()
    a.deck("Limestone", 0, 0, .145, 24.8, 7.91, .29, .63)
    a.deck("Porcelain", 0, 0, 2.11, 22.8, 6.84, 3.72, .45)
    a.deck("Navy", 0, 0, 4.01, 23.5, 7.32, .21, .45)
    a.box("Emerald", 0, -3.46, 3.29, 21.85, .16, .62)
    for i in range(4):
        x = -8.6+3.9*i
        a.cyl("Alloy", x, 0, 4.98, 1.72, 1.76, 24, 1.51)
        a.cyl("Porcelain", x, 0, 5.86, 1.66, .23, 24)
        a.cyl("Graphite", x, 0, 6, 1.46, .06, 24)
        for angle in range(0, 180, 30):
            a.box("Alloy", x, 0, 6.06, 2.74, .165, .055, angle)
        a.cyl("Emerald", x, 0, 6.14, .365, .19)
    for i in range(4):
        a.cyl("Alloy", 5.9+i*1.36,-2.37,1.49,.57,2.38)
    a.panels(7.87, .12, 4.37, 6.84, 5.85, 5, 4)
    for j in range(2):
        m = "Signal" if j else "Alloy"
        a.rod(m, (-9,-3.63,.9+j*.39), (9.8,-3.63,.9+j*.39), .127)
        a.rod(m, (-9,-3.63,.9+j*.39), (-9,-3.63,3.25), .128)
    for x in (-8.3, -4.33, -.36, 3.61):
        a.box("Graphite", x,-3.43,1.76,3.3,.15,2.29)
        for j in range(8):
            a.box("Alloy", x,-3.55,.8+j*.255,3.17,.09,.056)
    return a


def plaza():
    a = Model()
    a.deck("Graphite", 0, 0, .09, 18.6, 7.34, .18, .72)
    for i in range(6):
        x = (i-2.5)*2.94
        a.box("Porcelain", x-1.36,0,.194,.077,5.82,.024)
        a.box("Emerald", x,-.16,.2,2.36,4.99,.034)
        a.deck("Porcelain", x,2.55,1.11,.89,.56,1.84,.12)
        a.box("Navy", x,2.24,1.36,.68,.12,.78)
        a.box("Signal", x,2.16,1.43,.49,.027,.35)
        if i in (0,2,3,5):
            a.deck(("Porcelain","Navy","Porcelain","Emerald","Porcelain","Porcelain")[i],
                   x,-.46,.88,1.94,4.15,.85,.47)
            a.deck("AzureGlass", x,-.11,1.54,1.75,2.58,.62,.57)
            a.deck("Navy", x,-.04,1.88,1.62,1.84,.095,.33)
            for s in (-1,1):
                for j in (-1,1):
                    a.rod("Tire",(x+.77*s,-.41+j*1.26,.56),(x+1.026*s,-.41+j*1.26,.56),.35,12)
        if not i%2:
            a.box("Porcelain", x,.7,2.09,.23,.29,3.82)
    a.panels(0, 1.34, 4.14, 18.3, 3.85, 12, 3)
    return a


# Hull coordinates are in metres. The bow faces -Y, starboard is -X.
# All vessels use the same companionways so boarding one never changes eye height.
BOARDING = "Yacht_05"
BERTH = [-84.018,-46.73,0.]
DECK_Z = [2.65,.24,5.27]
# Lower and flybridge stairs. [side limits, foot on main, landing, target deck]
STAIRS = [[1.23,2.32,-.56,-3.86,1],[-2.42,-1.34,9.026,6.318,2]]
YACHT_DECKS = [
    dict(name="Saloon",start=[.51,6.85],yaw=-3.005,pitch=-.138,
         bounds=[-3.03,3.03,-10.46,9.47],blocks=[
         # Side decks, open stern doors and bridge windscreen.
         [-2.73,-2.21,-6.16,6.257],[2.32,2.73,-6.16,6.33],
         [-2.72,-.93,5.87,6.257],[.93,2.72,5.87,6.33],[-2.72,2.72,-6.16,-5.55],
         [-2.16,2.16,-8.92,-6.67],[-3.5,-2.53,-11,-7.89],[2.53,3.5,-11,-7.89],
         [-3.5,-1.124,-11,-9.39],[1.124,3.5,-11,-9.39],
         [-.458,2.865,8.732,9.86],[-.382,1.987,7.537,8.499],
         [-2.71,-1.237,1.28,5.506],[-1.94,-.319,2.315,4.699],
         [1.34,2.674,1.51,5.417],[-2.57,-1.305,-2.816,1.158],
         [-1.018,.194,-2.32,.482],[1.19,2.67,.033,.986],
         [-2.492,-.536,-5.851,-3.667],[-.41,.411,-5.764,-4.832],
         # Closed edges prevent stepping into the stairwell from the side.
         [.96,1.23,-4.11,-.56],[2.32,2.74,-4.11,-.56],[.96,2.73,-4.22,-3.914],
         [-2.77,-2.42,6.173,9.026],[-1.34,-1.146,6.173,9.026],[-2.71,-1.101,6.101,6.251]]),
    dict(name="Cabins",start=[.343,-5.228],yaw=-2.745,pitch=-.32,
         bounds=[-2.395,2.395,-8.31,7.176],blocks=[
         [-2.87,-.661,-5.117,-4.611],[.665,2.87,-5.117,-4.995],
         [-2.68,-.61,.41,.95],[.61,2.68,.41,.95],
         [-1.156,1.156,-8.67,-5.828],[-2.84,-1.477,-9.,-7.016],[1.477,2.84,-9.,-7.016],
         [-2.9,-1.366,-3.985,-2.014],[-1.956,-1.107,-4.81,-4.087],
         [-.999,-.625,-4.817,-1.902],[-.999,-.625,-.684,.64],
         [-2.83,-1.21,-.656,-.407],[.956,1.23,-3.86,-.271],[2.32,2.83,-3.86,-.271],
         [1.223,2.786,-3.86,-.256],[.97,2.799,-.481,.765],
         [-2.75,-1.657,1.487,3.359],[1.657,2.75,1.487,3.359],
         [-2.31,-.421,4.02,7.5],[.421,2.31,4.02,7.5],[-.426,.426,6.352,7.52]]),
    dict(name="Flybridge",start=[-.43,4.55],yaw=3.127,pitch=-.189,
         bounds=[-2.442,2.442,-4.46,6.345],blocks=[
         [-2.81,-1.13,-.313,3.76],[-1.349,-.174,.39,2.88],
         [1.4,2.84,.017,4.17],[-1.816,1.709,-4.88,-3.07],
         [-1.494,-.33,-2.919,-1.65],[.376,1.499,-2.919,-1.65]])
]

# Both the compact berths and the extended transom use the same interior.
YACHT_DECKS[2]["blocks"][2]=[.923,2.84,.023,4.171]
YACHT_DECKS[1]["blocks"]+=[[1.534,2.72,-6.514,-5.099]]
GRAND_DECKS=[dict(d,blocks=d["blocks"][:]) for d in YACHT_DECKS]
GRAND_DECKS[0].update(bounds=[-3.04,3.04,-10.46,18.82])
GRAND_DECKS[0]["blocks"]+=[
    [-2.513,2.513,9.817,11.046],
    [-2.217,-.534,11.048,12.037],[.534,2.217,11.048,12.037],
    [-1.829,1.829,12.191,17.464],
    [-3.41,-2.81,9.175,10.977],[2.81,3.4,9.175,10.977]]
GRAND_DECKS[2].update(bounds=[-2.442,2.442,-4.46,9.84])
GRAND_DECKS[2]["blocks"]+=[[-2.69,-1.135,6.346,9.193],[-1.296,2.832,6.738,9.91],
                          [-.869,1.986,5.858,6.742]]

def deck_step(level,x,y,prev):
    for lo,hi,entry,end,dest in STAIRS:
        if lo<=x<=hi:
            if level==0 and y<=end<prev:
                return dest
            if level==dest and prev<=end<y:
                return 0
    return level

def deck_height(level,x,y):
    if not level:
        for lo,hi,entry,end,dest in STAIRS:
            if lo<=x<=hi and end-.065<y<entry:
                t=min(1.,(entry-y)/(entry-end))
                return DECK_Z[0]+(DECK_Z[dest]-DECK_Z[0])*t
    if not level and y< -6:return DECK_Z[0]+.46*((-y-6)/6.89)**2
    if not level and y>14.64:return DECK_Z[0]-1.81*min(1.,(y-14.64)/2.7)
    return DECK_Z[level]


def handrail(a,points,r=.038):
    """One swept polished tube. Tangent sections around bends have shared normals."""
    path=[Gf.Vec3d(*p) for p in points]
    curve=[path[0]]
    for v,p,q in zip(path,path[1:],path[2:]):
        run=min(.205,(p-v).GetLength()*.215,(q-p).GetLength()*.215)
        u=p+(v-p).GetNormalized()*run
        w=p+(q-p).GetNormalized()*run
        curve.extend(u*(1-t)**2+p*(2*(1-t)*t)+w*t*t for t in (0,.333,.667,1))
    curve.append(path[-1])
    rings=[]
    for i,p in enumerate(curve):
        tangent=(curve[min(i+1,len(curve)-1)]-curve[max(0,i-1)]).GetNormalized()
        across=Gf.Cross(tangent,Gf.Vec3d(0,0,1)).GetNormalized()
        up=Gf.Cross(tangent,across)
        rings.append([p+across*(r*cos(j*pi/6))+up*(r*.875*sin(j*pi/6)) for j in range(12)])
    a.loft("SatinRail",rings)


def stanchion(a,p,q,deluxe):
    a.rod("SatinRail",p,q,.029 if deluxe else .026,10 if deluxe else 8)
    if deluxe:
        x,y,z=p
        a.cyl("SatinRail",x,y,z+.025,.077,.049,12,.057)
        a.cyl("BootStripe",x,y,z+.055,.042,.015,10)
        a.cyl("SatinRail",q[0],q[1],q[2]-.058,.046,.074,10,.041)


def ensign(a):
    # Raised satin bronze lettering in a dark inset on each aft quarter.
    strokes={
        "S":[[(1,1),(.13,1),(0,.875),(0,.66),(.13,.54),(.87,.46),(1,.34),(1,.125),(.87,0),(0,0)]],
        "I":[[(.5,0),(.5,1)]],
        "G":[[(1,.91),(.86,1),(.2,1),(0,.8),(0,.2),(.2,0),(.94,0),(.94,.47),(.53,.47)]],
        "N":[[(0,0),(0,1),(1,0),(1,1)]],"A":[[(0,0),(.5,1),(1,0)],[(.23,.415),(.77,.415)]],
        "T":[[(0,1),(1,1)],[(.5,1),(.5,0)]],
        "U":[[(0,1),(0,.18),(.18,0),(.82,0),(1,.18),(1,1)]],
        "R":[[(0,0),(0,1),(.82,1),(1,.83),(1,.65),(.82,.5),(0,.5)],[(.46,.5),(1,0)]],
        "E":[[(1,1),(0,1),(0,0),(1,0)],[(0,.5),(.77,.5)]]}
    for s in (-1,1):
        a.box("BootStripe",s*4.102,11.874,1.964,.038,2.973,.521)
        for j,glyph in enumerate("SIGNATURE"):
            for line in strokes[glyph]:
                rail(a,[(s*4.132,11.874+s*((j-4)*.296+(i-.5)*.178),1.821+k*.29)
                         for i,k in line],.013,"BrushedGold",7)
        for z in (1.729,2.199):a.box("BrushedGold",s*4.132,11.874,z,.014,2.969,.018)


def yacht(flagship=False):
    """Open, flared topsides with cut-outs, raked pilothouse and teak swim deck."""
    a=Model()
    shell="PearlHull"
    # Stations include the transom, chine, curved forefoot and vertical stem.
    stations=[(-12.89,.054),(-12.11,.963),(-10.9,1.811),(-9.6,2.411),(-8.1,2.824),
              (-6.2,3.08),(-4.8,3.248),(-2,3.325),(2.8,3.36),(7.6,3.33),(9.27,3.22),(9.85,2.96)]
    def railpoint(i,s,h,offset=0.):
        y,w=stations[i]
        bow=max(-y-6,0)/6.89
        return (s*(w*(1-.123*max(0.,2.45-h)/2.45)+offset),y+bow*max(0,2.6-h)*.368,
                h+bow**2*.46*max(0,h)/2.65)
    def skin(h):
        return [railpoint(i,s,h) for s in (1,-1) for i in (range(12) if s==1 else range(11,-1,-1))]
    a.loft("BootStripe",[skin(-.66),skin(.108)],False)
    a.loft(shell,[skin(.109),skin(.73)],False)
    a.loft(shell,[skin(1.91),skin(2.586)],False)
    a.loft("BootStripe",[skin(2.586),skin(2.619)],False)
    a.loft(shell,[skin(2.619),skin(2.641)],False)
    for s in (-1,1):
        # Keep the handrails continuous at the sheer breaks. A separate finish
        # controls their response to grazing sunlight even on distant vessels.
        for h,r in ((3.077,.029),(3.598,.043)):
            handrail(a,[railpoint(j,s,h,-.069) for j in range(12)],r)
        for j in range(11):
            m="MarineGlass" if j in (2,3,4,7,8) else shell
            q=[railpoint(j,s,.73),railpoint(j+1,s,.73),railpoint(j+1,s,1.91),railpoint(j,s,1.91)]
            a.mesh(m,q,[(0,1,2,3)])
            if m=="MarineGlass":
                for u,v in ((0,1),(2,3)):
                    a.rod("BootStripe",q[u],q[v],.053,5)
                # Rounded corner infills cast a continuous shadow along the
                # navy window reveal. Interpolate on the actual lofted panel.
                if j in (2,4,7,8):
                    for top in (False,True):
                        end=j in (4,8)
                        a0=q[(3-int(end)) if top else int(end)]
                        a1=q[(2+int(end)) if top else 1-int(end)]
                        a2=q[int(end) if top else 3-int(end)]
                        span=(.55 if (j==2 and top or j==8 and not top) else .29)
                        def fillet(t):
                            u=span*(1-t)**2
                            v=.53*t*t
                            return tuple(a0[k]+u*(a1[k]-a0[k])+v*(a2[k]-a0[k])+
                                         (.023*s if k==0 else 0) for k in range(3))
                        a.mesh(shell,[(a0[0]+.023*s,*a0[1:])]+[fillet(i/7) for i in range(8)],[list(range(9))])
                        for i in range(7):a.rod("BootStripe",fillet(i/7),fillet((i+1)/7),.027,5)
            for t in ([0,.5] if j in (6,7,8) else [0]):
                def pt(h):
                    return tuple((1-t)*u+t*v for u,v in zip(railpoint(j,s,h,-.081),railpoint(j+1,s,h,-.054)))
                stanchion(a,pt(2.642),pt(3.598),flagship)
        for y in (-4.07,-3.387,.25,5.23):
            x=next(w+(y-t)*(v-w)/(u-t) for (t,w),(u,v) in zip(stations,stations[1:]) if t<=y<u)
            if y>=0:
                # Opening port set in the fixed hull light. Follow the local
                # flare of the chine so the ring sits on the glass, not in midair.
                def flange(r,stand):
                    pts=[]
                    for i in range(28):
                        v=r*cos(2*pi*i/28);z=1.34+r*sin(2*pi*i/28)
                        wall=(x+(.007 if y<1 else -.006)*v)*(1.-.123*(2.45-z)/2.45)
                        pts.append((s*(wall+stand),y+v,z))
                    return pts
                a.loft("SatinRail",[flange(r,k) for r,k in
                    ((.182,-.044),(.192,-.018),(.19,.026),(.175,.046),
                     (.134,.047),(.126,.026),(.126,-.038),(.182,-.044))],False)
                a.loft("BootStripe",[flange(.125,-.034),flange(.125,.035)],False)
                a.box("SatinRail",s*x*.936,y,1.504,.063,.145,.041)
            else:
                for m,r,o in (("MarineSteel",.181,-.12),("BootStripe",.142,-.067)):
                    a.rod(m,(s*(x+o-.128),y,1.34),(s*(x+o),y,1.34),r,20)
        # Floors flank the lower-deck stair opening.
        a.box("MarineTeak",s*2.908,-.123,2.593,.746,12.415,.114)
        for j in range(5):
            a.box("DeckSeam",s*(2.609+j*.134),.007,2.652,.008,11.96,.003)
        a.box(shell,s*3.182,8.243,2.876,.231,2.65,.54)
        a.rod("MarineSteel",(s*2.85,9.504,3.27),(s*2.85,9.504,3.61),.04)
        # Fairleads and mooring cleats on the aft bulwark.
        a.rod("MarineSteel",(s*3.286,8.152,2.918),(s*3.333,8.152,2.918),.145,12)
        for u in (-.129,.129):
            a.cyl("MarineSteel",s*3.176,8.152+u,3.214,.035,.123)
        a.rod("MarineSteel",(s*3.176,7.925,3.268),(s*3.176,8.379,3.268),.035)
        a.rod("MarineSteel",(s*2.85,9.504,3.61),(s*1.79,9.504,3.61),.03)
    for j in (0,11):
        a.mesh(shell,[railpoint(j,s,h) for h in (.72,1.921) for s in (-1,1)],[(0,1,3,2)])
    # Fore and aft deck planking follows the hull outline.
    # On the Signature version the wide aft terrace takes over at frame 9.
    aft_end=10 if flagship else 12
    for ids in (range(0,6),range(8,aft_end)):
        rows=list(ids)
        for j in rows[:-1]:
            p=[railpoint(k,s,2.65) for k,s in [(j,1),(j+1,1),(j+1,-1),(j,-1)]]
            a.mesh("MarineTeak",p,[(0,1,2,3)])
    a.box("MarineTeak",0,-6.145,2.592,6.125,.11,.116)
    # Cut the access opening on the starboard side of the main deck.
    a.box("MarineTeak",2.558,-2.21,2.591,.222,3.30,.118)
    a.box("MarineTeak",0,9.32,2.572,5.947,.912,.084)
    for s in (-1,1):
        a.deck(shell,s*1.001,-7.769,2.853,1.967,2.357,.364,.186)
        a.deck("Linen",s*1.001,-7.734,3.096,1.89,2.256,.163,.184)
        a.deck("Biscuit",s*1.001,-6.935,3.217,1.816,.47,.16,.109)
        a.rod("MarineSteel",(s*.41,-11.38,2.864),(s*.41,-11.38,3.138),.069)
        a.rod("MarineSteel",(s*.41,-11.61,3.13),(s*.41,-11.15,3.13),.064)
    a.deck("MarineSteel",0,-12.031,3.018,.484,1.62,.136,.174)
    a.rod("MarineSteel",(0,-12.649,3.047),(0,-13.251,2.618),.093)
    if not flagship:
        a.deck(shell,0,10.336,.525,5.85,1.457,.31,.247)
        a.deck("MarineTeak",0,10.33,.697,5.746,1.413,.06,.218)
        for j in range(9):
            a.box("MarineTeak",1.954,10.828-j*.151,.801+j*.212,1.054,.184,.137)
    # Saloon side windows with a solid coaming and aluminium frames.
    for s in (-1,1):
        x=s*2.56
        a.box(shell,x,.051,2.947,.154,12.15,.597)
        a.box("MarineGlass",x,.051,4.074,.052,12.046,1.669)
        for i in range(6):
            a.box("BootStripe",x,-5.906+i*2.388,4.084,.103,.092,1.733)
        a.box("BootStripe",x,.051,4.94,.155,12.223,.152)
        a.box("MarineSteel",x,.051,3.245,.162,12.105,.051)
        a.rod(shell,(s*2.577,-5.946,3.122),(s*2.557,-5.12,5.134),.137,8)
        a.rod(shell,(s*2.527,6.006,2.72),(s*2.527,4.734,5.124),.182,8)
        a.box("MarineGlass",s*1.786,6.031,3.858,1.516,.05,2.417)
        for u in (1.036,2.499):
            a.box("MarineSteel",s*u,6.031,3.858,.053,.091,2.42)
        a.box("MarineSteel",s*1.123,6.118,3.766,.035,.038,.557)
    a.box(shell,0,-5.929,3.064,5.15,.128,.84)
    for j in range(3):
        x=(j-1)*1.701
        a.mesh("MarineGlass",[(x+dx,y,z) for z,y in [(3.467,-5.991),(5.014,-5.191)] for dx in (-.849,.849)],[(0,1,3,2)])
    for x in (-2.54,-.85,.85,2.54):
        a.rod("BootStripe",(x,-6,3.446),(x,-5.195,5.045),.055)
    a.deck(shell,0,-.261,5.094,5.836,11.363,.251,.64)
    a.deck("MarineTeak",0,-.13,5.239,5.54,11.132,.062,.462)
    a.box("MarineTeak",0,5.877,5.235,5.317,.882,.07)
    a.box(shell,0,5.877,5.093,5.523,.90,.22)
    a.deck(shell,.73,6.677,5.092,3.767,2.73,.223,.29)
    for s in (-1,1):
        a.box("MarineGlass",s*2.667,.313,5.712,.042,9.975,.901)
        handrail(a,[(s*2.667,-4.701,6.175),(s*2.667,5.32,6.175)],.043)
        a.rod(shell,(s*2.588,3.87,5.299),(s*2.611,2.244,7.526),.097,12)
        a.rod("MarineSteel",(s*2.455,-2.915,5.358),(s*2.218,-2.559,7.573),.072)
    a.box("MarineGlass",0,-4.701,5.772,5.31,.056,.994)
    handrail(a,[(-2.667,-4.701,6.283),(2.667,-4.701,6.283)],.043)
    if not flagship:
        a.box("MarineGlass",.719,6.223,5.723,3.878,.047,.922)
        a.box("MarineSteel",.719,6.223,6.19,3.927,.063,.054)
    a.deck("MarineTeak",0,-.122,7.547,5.183,7.984,.114,.725)
    a.deck(shell,0,-.125,7.679,5.382,8.167,.177,.844)
    if flagship:
        stern_club(a)
        terrace_detail(a)
        ensign(a)
        signature_hardware(a,railpoint)
    else:
        a.box("BootStripe",0,1.184,7.934,3.05,.614,.263)
        for s in (-1,1):
            a.cyl(shell,s*1.05,1.163,8.252,.363,.547,14,.308)
            a.cyl(shell,s*1.05,1.163,8.558,.311,.086,14,.237)
            a.rod("MarineSteel",(s*1.032,1.222,8.115),(s*1.36,1.669,9.37),.016,5)
        a.rod(shell,(0,1.082,7.899),(0,1.762,9.19),.083)
        a.box("MarineSteel",0,1.554,8.831,1.66,.118,.105)
        a.cyl("Signal",0,1.761,9.211,.061,.111,9)
    return a



# Shared detail pass for the Dubai passage and the OpenUSD island.
# X athwartships, +Y aft, Z above water. The aft extension is reserved for
# the deep berth and offshore vessels. Service pontoons retain the shorter hull.
def marine_bulb(a,m,x,y,z,w,d,h,n=14,rows=8):
    a.loft(m,[[(x+w*math.cos(t)*cos(i*2*pi/n),y+d*math.cos(t)*sin(i*2*pi/n),z+h*sin(t))
               for i in range(n)] for t in [pi*(j/rows-.5)*.991 for j in range(rows+1)]])

def rail(a,points,r=.022,m="MarineSteel",n=7):
    for u,v in zip(points,points[1:]):a.rod(m,u,v,r,n)

def soft_band(a,m,x,y,z,w,d,h,r,bevel=.045):
    b=min(bevel,h*.42,r*.45)
    a.loft(m,[[(u,v,z+dz) for u,v in rounded(x,y,w-2*cut,d-2*cut,r-cut,9)]
              for dz,cut in [(-h/2,b),(-h/2+b*.3,.28*b),(-h/2+b,0),
                             (h/2-b,0),(h/2-b*.3,.28*b),(h/2,b)]])

def lip(a,m,x,y,z,w,d,r,b,h):
    edges=[rounded(x,y,w-2*t,d-2*t,r-t,9) for t in (0,b)]
    a.loft(m,[[(u,v,z+dz) for u,v in edges[j]] for j,dz in
              ((0,-h/2),(0,h/2),(1,h/2),(1,-h/2),(0,-h/2))],False)

def deck_green(a,x,y,z,s=1.):
    a.cyl("Enamel",x,y,z+.224*s,.21*s,.445*s,20,.289*s)
    a.cyl("Espresso",x,y,z+.443*s,.263*s,.012*s,20)
    for j in range(13):
        t=j*2.4; h=.64+.38*sin(j*2.86)**2
        v=(.32+.19*sin(j*.53))*(1.15-.56*h)
        pts=[]
        for k in range(8):
            u=k/7;r=s*(.027+v*(1.5*u+.65*u*u))
            for sign in (-1,0,1):
                d=s*.105*sign*(.023+sin(pi*u)**.77)
                pts.append((x+r*cos(t)-d*sin(t),y+r*sin(t)+d*cos(t),
                            z+s*(.442+h*(1.58*u-.73*u*u))-.26*abs(d)))
        a.mesh(["Olive","OliveLight","Emerald"][j%3],pts,[(i,i+3,i+4,i+1) for i in range(21) if i%3!=2])

def refreshment(a,x,y,z):
    a.cyl("MarineSteel",x,y,z+.014,.208,.024,26)
    a.cyl("BrushedGold",x,y,z+.033,.19,.018,26,.219)
    for j in range(7):
        t=j*2.399
        r=.115 if j<6 else .018
        marine_bulb(a,"Lemon" if j%3 else "Lime",x+r*cos(t),y+r*sin(t),z+.087,.057,.047,.048,16,10)
        marine_bulb(a,"Olive",x+r*cos(t)+.057,y+r*sin(t),z+.086,.005,.006,.006,7,4)
    for i in range(2):
        u,v=x-.36+i*.156,y+.07
        a.cyl("Brass",u,v,z+.004,.059,.007,15)
        a.cyl("Crystal",u,v,z+.081,.043,.157,16,.05)
        a.cyl("Citrus",u,v,z+.056,.041,.085,18)
        circle_band(a,"BrushedGold",u,v,z+.156,.049,.0019,.0031,22)
        circle_band(a,"Crystal",u,v,z+.026,.044,.006,.007,18)

def stitched_stool(a,x,y,z,yaw=0):
    b=Model()
    for h,r,d,m in [(.026,.179,.047,"MarineSteel"),(.348,.043,.618,"MarineSteel"),
                    (.254,.06,.026,"BrushedGold"),(.617,.137,.045,"MarineSteel")]:
        b.cyl(m,0,0,h,r,d,18)
    rail(b,[(.176*cos(i*pi/14),.176*sin(i*pi/14),.24) for i in range(29)],.013)
    for u in (-.174,.174):b.rod("MarineSteel",(0,0,.24),(u,0,.24),.012)
    cushion(b,"Chalk",0,0,.69,.521,.506,.142)
    rows=[]
    for dz,r in [(0,.253),(.03,.27),(.95,.292),(1,.284)]:
        rows.append([(r*sin(t),.03+r*cos(t)*.789,.688+dz*(.162+.324*cos(t)**2))
                     for t in [(i/22-.5)*pi for i in range(23)]])
    for j in range(3):
        b.mesh("Quilt",rows[j]+rows[j+1],[(i,i+23,i+24,i+1) for i in range(22)])
    rail(b,rows[-1],.018,"Chalk",6)
    for k in (-1,1):rail(b,[(k*.257,.03,.69),(k*.284,.03,.852)],.017,"Chalk",6)
    for i in range(-3,4):
        t=.296*i
        for j in range(2 if abs(i)<3 else 1):
            marine_bulb(b,"SatinGold",.29*sin(t),.031+.222*cos(t),.786+j*.134+.043*(i%2),.009,.009,.009,6,4)
    merge_piece(a,b,(x,y,z),yaw)

def plunge(a,x,y,z,w,d,r,height,window=False):
    # Mosaic basin lined on five sides, with the front glazing left clear.
    a.deck("ReefGlass",x,y,z+.038,w,d,.076,r)
    a.deck("PoolLiner",x,y,z+.083,w-.106,d-.091,.021,r-.056)
    for side in (-1,1):
        a.box("PoolLiner",x+side*(w/2-.057),y,z+height*.5,.086,d-.159,height-.032)
        a.box("Polar",x+side*(w/2+.031),y,z+height*.5,.097,d-.11,height)
        for j in range(4):
            yj=y+(.5-j/3)*(d-.81)
            a.rod("IceLED",(x+side*(w/2-.125),yj,z+height*.51),(x+side*(w/2-.089),yj,z+height*.51),.076,12)
    a.box("PoolLiner",x,y-d/2+.046,z+height*.5,w-.154,.092,height)
    if window:
        a.deck("PoolGlass",x,y+d/2-.043,z+height*.5,w-.18,.094,height,.042)
        for side in (-1,1):
            a.box("Polar",x+side*(w/2-.118),y+d/2,z+height*.5,.272,.187,height)
        a.box("Polar",x,y+d/2,z+.059,w,.175,.113)
        for h in (.123,height-.054):a.box("IceLED",x,y+d/2-.06,z+h,w-.37,.037,.024)
        # Metal reveal, laminated lower corners and edge seals of the pool window.
        for side in (-1,1):
            xx=x+side*(w*.5-.267)
            a.box("SatinRail",xx,y+d/2+.044,z+height*.5,.036,.089,height-.089)
            a.box("MarineSteel",xx-side*.027,y+d/2+.027,z+height*.5,.019,.054,height-.123)
        for h in (.126,height-.057):
            a.box("MarineSteel",x,y+d/2+.038,z+h,w-.518,.058,.034)
        for j in range(5):
            a.rod("MarineSteel",(x+(j-2)*.522,y-d/2+.069,z+.97),(x+(j-2)*.522,y-d/2+.108,z+.97),.091,14)
            a.rod("IceLED",(x+(j-2)*.522,y-d/2+.106,z+.97),(x+(j-2)*.522,y-d/2+.115,z+.97),.059,12)
    else:
        a.box("PoolGlass",x,y+d/2-.073,z+height*.5,w-.178,.089,height)
    a.deck("PoolRipple",x,y,z+height-.086,w-.157,d-.153,.042,r*.59)
    lip(a,"MarineSteel",x,y,z+height,w+.239,d+.153,r+.07,.185,.089)
    lip(a,"IceLED",x,y,z+height-.064,w-.099,d-.131,r-.08,.022,.025)
    for h in (.17,.45,.76):
        if h>height-.18:continue
        a.box("PoolLiner",x,y-d/2+.148+h*.38,z+h,w-.219,.29+h*.74,.068)
        a.box("IceLED",x,y-d/2+.288+h*.75,z+h,w-.258,.035,.026)

def radar_arch(a,z):
    for s in (-1,1):
        a.rod("BootStripe",(0,.57,z+1.79),(s*1.087,.683,z+1.969),.078,10)
        for x,y,h,r in [(s*1.157,.712,z+.052,.376),(s*1.067,.653,z+1.998,.318)]:
            a.cyl("MarineSteel",x,y,h+.02,r+.041,.053,24)
            a.loft("Polar",[[(x+r*k*cos(i*pi/14),y+r*k*sin(i*pi/14),h+r*level)
                      for i in range(28)] for level,k in ((.11,.99),(.95,.975),(1.22,.94),(1.5,.78),(1.68,.47),(1.76,.12))])
            a.cyl("Cove",x,y,h-.006,r*.903,.026,24)
        a.rod("MarineSteel",(s*.47,.38,z+.22),(s*.57,.506,z+2.966),.014)
    a.loft("Polar",[[(x,y,z+u) for x,y in rounded(0,.43+u*.19,w,d,.103)]
              for u,w,d in [(0,1.72,1.037),(.54,1.27,.94),(1.917,.521,.53)]])
    for j in range(11):a.deck("BootStripe",0,.976+j*.009,z+.198+j*.089,.85-.039*j,.107,.066,.024)
    for h,w in [(1.968,2.311),(2.764,1.04),(3.276,.612)]:a.box("BootStripe",0,.723,z+h,w,.123,.079)
    a.cyl("BootStripe",0,.723,z+2.864,.061,2.104,11,.021)
    a.cyl("Ruby",0,.723,z+3.964,.083,.105,14)
    for j in range(3):a.cyl("MarineSteel",(j-1)*.419,.723,z+3.104,.012,.69,7)

def signature_hardware(a,railpoint):
    """Details unique to the flagship. Coordinates follow the existing loft stations."""
    steel,navy,silk="MarineSteel","BootStripe","Polar"
    def louvre(s,x,y,z,length,rise):
        outline=[(-.51,-.113),(.307,-.113),(.477,.014),(.523,.156),(-.318,.156),(-.422,.111)]
        def point(u,v,f):return (s*(x+f),y+u*length,z+u*rise+v)
        a.mesh(navy,[point(u,v,0) for u,v in outline],[(0,1,2,3,4,5)])
        rail(a,[point(u,v,.004) for u,v in outline+[outline[0]]],.015,"SatinRail",6)
        for j in range(3):
            v=-.069+j*.071
            a.rod("Pewter",point(-.415+j*.035,v,.012),point(.331+j*.046,v,.012),.012,6)
    for s in (-1,1):
        # Two tapered sheer mouldings and a recessed stainless hawse pipe.
        rail(a,[railpoint(i,s,2.459,.017) for i in range(9)],.025,steel,7)
        rail(a,[railpoint(i,s,.304,.018) for i in range(10)],.031,"SatinRail",6)
        rail(a,[railpoint(i,s,2.683,-.107) for i in range(6)],.046,"MarineTeak",8)
        p=railpoint(1,s,2.03,.015);q=railpoint(2,s,2.03,.015)
        for m,r,d in ((steel,.147,.012),(navy,.109,.046)):
            a.rod(m,(p[0]+s*d,p[1],p[2]),(q[0]+s*d,q[1],q[2]),r,10)
        for j in (3,4,8):
            rail(a,[railpoint(j,s,.757,.009),railpoint(j,s,1.88,.009)],.023,navy,6)
        # Sculpt the shoulder and the swept aft quarter window. The reveal
        # follows the two struts, leaving the side passage clear.
        a.loft(silk,[[(s*x,y,z) for x,z in [(2.597,h-.082),(2.673,h-.056),(2.682,h),
                         (2.661,h+.038),(2.602,h+.046)]]
                     for y,h in [(-5.88,3.172),(-5.21,3.183),(-3.2,3.189),(1.1,3.206),
                                 (3.89,3.238),(4.426,3.295),(4.845,3.39),(5.266,3.532),(5.69,3.713)]])
        a.mesh(navy,[(s*x,y,z) for x,y,z in [(2.836,4.94,4.889),(2.968,5.956,3.822),
                  (3.122,7.16,3.34),(3.21,8.318,3.03),(3.143,7.38,3.611),(2.924,6.053,4.796)]],
                  [(0,1,2,3),(0,3,4,5)])
        rail(a,[(s*x,y,z) for x,y,z in [(2.855,4.951,4.899),(2.993,5.96,3.817),
                  (3.151,7.165,3.342),(3.226,8.306,3.055)]],.032,steel)
        for k in range(5):
            y=-4.711+k*2.388
            a.box("SatinRail",s*2.589,y,4.068,.016,.035,1.679)
            a.box(navy,s*2.593,y,4.715,.017,2.366,.046)
        for z,y,h in ((3.319,.041,.031),(4.806,.041,.034)):
            a.box(navy,s*2.604,y,z,.039,11.038,h)
        # Machined running lights, vents, cap rails and hatch hardware.
        louvre(s,2.642,-4.162,2.925,2.282,.064)
        louvre(s,4.139,12.603,1.806,2.727,.132)
        a.deck(navy,s*3.037,-4.008,5.117,.09,.445,.152,.04)
        a.deck("Ruby" if s>0 else "Emerald",s*3.081,-4.053,5.128,.043,.281,.082,.02)
        a.box("SatinRail",s*3.041,.491,5.034,.032,10.112,.031)
        for k in range(4):
            a.box(steel,s*2.691,-3.626+k*2.447,5.693,.026,.043,.887)
        for k in range(2):
            x=s*(1.058+k*.741)
            a.cyl(steel,x,-9.429,2.798,.067,.044,12)
            a.cyl(navy,x,-9.429,2.825,.041,.012,10)
        # Tailored double welts and a narrow indigo sun-pad sash.
        for x,y,z,w,d in ((s*1.001,-7.734,3.151,1.89,2.256),(s*1.318,4.61,8.27,1.495,2.171),
                          (s*3.494,12.257,3.048,.807,2.01)):
            lip(a,"Biscuit",x,y,z,w+.009,d+.009,.166,.019,.014)
        a.deck("Indigo",s*1.001,-8.35,3.188,1.897,.363,.021,.042)
        for k in (-1,1):
            a.box("Chalk",s*1.001,-8.35+.147*k,3.202,1.89,.019,.009)
            a.box("Chalk",s*3.494,12.873+.118*k,3.15,.793,.012,.008)
        # Radiused covers and stern pop-up cleats with their backing plates.
        a.deck(steel,s*3.582,17.771,1.402,.259,.691,.046,.104)
        a.deck("MarineTeak",s*2.312,18.163,.858,1.112,.836,.022,.105)
        lip(a,"DeckSeam",s*2.312,18.163,.871,1.113,.835,.104,.019,.006)
        a.deck(steel,s*2.312,18.368,.881,.166,.064,.012,.028)
        for off in (-.334,.334):a.box("SatinRail",s*2.312+off,17.789,.881,.13,.064,.013)
        for x in (1.35,2.751):
            a.rod(steel,(x*s,19.194,.456),(x*s,19.282,.456),.103,15)
            a.rod("IceLED",(x*s,19.279,.456),(x*s,19.298,.456),.067,12)
        for k in (0,1):
            x=s*(.617+k*.733)
            a.rod(navy,(x,-2.39,8.045),(x,-2.39,10.05),.024)
        # Slender antenna stays and paired scanner bases.
        a.rod("SatinRail",(s*1.873,.46,10.352),(s*1.873,.46,10.611),.061,10)
        a.rod(navy,(s*1.873,.46,10.598),(s*2.049,.617,12.383),.018,7)
        a.rod(navy,(s*.815,.429,10.654),(s*1.095,.659,12.226),.035,6)
        for x,y,z,r in ((1.157,.712,10.645,.376),(1.067,.653,12.551,.318)):
            circle_band(a,"SatinRail",s*x,y,z,r+.003,.014,.019,22)
    # Bow windlass, drum, brake, leads and interlocking oval cable links.
    a.deck(steel,0,-10.925,2.951,.627,.79,.125,.149)
    for z,r,h,m in ((3.038,.209,.094,navy),(3.083,.232,.042,steel),(3.169,.15,.143,steel),
                   (3.241,.186,.034,steel),(3.276,.081,.047,navy)):
        a.cyl(m,0,-10.846,z,r,h,24)
    for k in range(12):
        v=-11.139-.123*k
        rail(a,[(.047*sin(t) if k%2 else 0,v+.089*cos(t),3.108+.046*(k%2==0)*sin(t)+.01*k)
                for t in (pi*i/4 for i in range(9))],.013,"SatinRail",5)
    for i in (-1,0,1):
        # Wiper arms rest on the sloping plane of the three windshields.
        x=i*1.701
        a.rod("SatinRail",(x-.282,-6.032,3.482),(x+.114,-5.878,3.781),.012,6)
        a.rod(navy,(x-.471,-5.966,3.607),(x+.706,-5.783,3.961),.013,6)
        a.rod("SatinRail",(x+.114,-5.881,3.773),(x+.114,-5.86,3.782),.029,8)
        a.rod(navy,(x-.279,-6.093,3.482),(x-.279,-5.989,3.482),.047,9)
    a.deck(navy,0,2.122,10.426,.563,.388,.177,.113)
    a.cyl(steel,0,2.111,10.632,.087,.274,12)
    a.deck(silk,0,2.111,10.793,2.482,.259,.146,.103,8)
    a.deck("SatinRail",0,2.111,10.847,2.489,.264,.043,.106,8)


def cabin_craft(lower,main,upper):
    """Close-range joinery, reading lamps, place settings and helm hardware."""
    for s in (-1,1):
        # Padded headboards with welt stitching and articulated reading lamps.
        x=1.336*s
        lower.deck("Biscuit",x,7.166,1.117,1.322,.108,1.603,.052)
        for j in range(6):
            u=x+(j-2.5)*.212
            lower.deck("Chalk",u,7.093,1.126,.204,.087,1.583,.039,steps=3)
        for u,v,z,sgn in ((s*.882,-8.115,1.531,1),(s*1.837,7.019,1.458,-1)):
            lower.rod("SatinGold",(u,v-sgn*.113,z),(u,v+sgn*.038,z),.069,12)
            lower.rod("BrushedGold",(u,v,z),(u-s*.101,v+sgn*.135,z-.047),.019)
            lower.cyl("SatinGold",u-s*.1,v+sgn*.135,z-.083,.061,.116,12,.047)
            lower.cyl("Opal",u-s*.1,v+sgn*.135,z-.144,.048,.012,12)
        lower.cyl("BrushedGold",x,-7.629,.689,.127,.053,17,.097)
        for h,r in ((1.006,.153),(1.274,.123)):circle_band(lower,"Brass",x,-7.629,h,r,.009,.013,18)
        for j in range(2):
            u=x+.112*s
            lower.deck(("Indigo","Biscuit")[j],u,-7.411,.684+j*.045,.224,.186,.042,.012,11*j)
            lower.box("Sheets",u,-7.401,.687+j*.045,.216,.188,.028,11*j)
        # Lined windows and recessed timber blind pelmets in the guest cabin.
        lower.box("DarkOak",s*2.453,5.008,1.682,.053,3.936,.211)
        for j in range(4):lower.box("SilkOak",s*2.393,5.008,1.592+j*.046,.107,3.884,.022)
        lower.box("SatinRail",s*2.44,5.008,.604,.093,3.932,.036)
        lower.box("LampEdge",s*2.452,5.008,.574,.042,3.861,.016)
        for y in (3.191,4.989,6.881):lower.box("BootStripe",s*2.47,y,1.043,.032,.039,1.164)
        for j in range(2):
            lower.box("SatinGold",s*1.878,1.967+j*.728,1.04,.041,.016,1.666)
        for j in range(3):
            lower.box("SatinGold",x,4.651,.156+j*.108,.193,.021,.018)
        main.box("SatinGold",s*1.122,6.152,3.768-DECK_Z[0],.068,.045,.604)
    # Wall-mounted shower rail, brass fittings and folded hand towels.
    for h in (.743,1.936):
        lower.rod("Brass",(-1.517,.627,h),(-1.517,.505,h),.044)
    lower.rod("Brass",(-1.517,.508,.714),(-1.517,.508,1.97),.019)
    lower.rod("Brass",(-1.527,.492,1.314),(-1.527,.354,1.66),.031)
    lower.rod("Brass",(-1.527,.362,1.644),(-1.527,.286,1.612),.075,12)
    rail(lower,[(-1.517-.311*t,.473+.033*sin(pi*t),1.309-.338*t-.827*sin(pi*t))
                for t in [j/20 for j in range(21)]],.012,"Brass")
    lower.rod("Brass",(-1.831,.432,.972),(-1.831,.681,.972),.075,12)
    for j in range(3):lower.deck("Sheets",-2.083,-3.72,.968+j*.078,.389,.282,.076,.045)
    lower.rod("Brass",(-1.007,-2.993,1.164),(-1.007,-3.915,1.164),.024)
    for y in (-2.993,-3.915):lower.rod("Brass",(-1.007,y,1.164),(-.849,y,1.164),.024)
    lower.deck("Wool",-1.049,-3.445,.858,.088,.531,.699,.033)
    for h in (.566,.612):lower.box("Biscuit",-1.096,-3.445,h,.012,.53,.011)
    # Twin chart consoles: brushed bezels, compass binnacle and a stitched bolster.
    for a,x,y in ((main,-.964,-5.302),(upper,0,-3.716)):
        for i in (-1,0,1):
            u=x+i*.608
            for s in (-1,1):
                a.box("SatinRail",u,y+.132,1.237+s*.169,.529,.042,.016)
                a.box("SatinRail",u+s*.26,y+.132,1.237,.013,.042,.324)
                a.cyl("PanelLED",u+.128*s,y+.368,1.093,.021,.026,9)
        a.cyl("Graphite",x-.777,y-.17,1.29,.144,.078,18)
        a.cyl("Indigo",x-.777,y-.17,1.334,.124,.035,18)
        marine_bulb(a,"Crystal",x-.777,y-.17,1.344,.127,.127,.098)
        for k in range(16):
            t=k*pi/8
            a.box("Chalk",x-.777+.094*cos(t),y-.17+.094*sin(t),1.355,.032,.005,.006,22.5*k)
        a.rod("SatinGold",(x,y+.693,1.064),(x,y+.73,1.064),.054,18)
        for i in range(2):marine_bulb(a,"Leather",x+.695+.09*i,y+.204,1.297,.041,.073,.049)
    for a,x,y in ((main,-1.114,-4.011),(upper,-.886,-2.235),(upper,.886,-2.235)):
        lip(a,"DarkOak",x,y,.581,.764,.823,.093,.014,.012)
        for j in range(4):a.box("Quilt",x+(j-1.5)*.135,y+.431,1.04,.032,.015,.571)
        a.rod("SatinRail",(x-.277,y-.273,.232),(x+.277,y-.273,.232),.024)
        for s in (-1,1):a.rod("SatinRail",(x+s*.242,y-.264,.23),(x+s*.242,y,.461),.021)
    for x in (.342,1.222):
        circle_band(main,"BrushedGold",x,7.96,.782,.143,.006,.009,24)
        main.deck("Sheets",x,7.961,.786,.119,.201,.018,.016,17)
        for s in (-1,1):
            u=x+s*.196
            main.box("MarineSteel",u,7.922,.761,.016,.164,.009)
            main.box("BrushedGold",u,7.816,.764,.024,.112,.014)
            if s>0:main.box("MarineSteel",u,8.036,.763,.027,.134,.01)
            else:
                for k in (-1,0,1):main.box("MarineSteel",u+k*.013,8.045,.764,.006,.103,.006)
    # Ice bucket, bottled drinks, napkins and wood-grain galley detailing.
    main.deck("WalnutSilk",-2.039,-.634,1.016,.694,.576,.041,.074)
    main.cyl("MarineSteel",-2.136,-.68,1.166,.117,.265,21,.151)
    circle_band(main,"BrushedGold",-2.136,-.68,1.297,.16,.015,.017,24)
    for j in range(2):
        x=-2.136+(j-.5)*.114
        main.cyl("ReefGlass",x,-.68,1.332,.053,.177,12,.035)
        main.cyl("BrushedGold",x,-.68,1.471,.024,.124,9)
        stemware(main,-1.846,-.694+j*.183,1.041)
    lip(main,"Brass",-.409,-.956,.927,.882,2.447,.136,.015,.018)
    for j in range(22):main.box("SilkOak",-.014,-1.979+j*.097,.456,.036,.036,.678)
    for j in range(4):
        u=1.571+j*.247
        main.box("Brass",u,.201,.546,.013,.056,.874)
    upper.deck("WalnutSilk",-.764,1.634,.727,.568,.791,.039,.081)
    upper.deck("Sheets",-.751,1.684,.766,.255,.44,.044,.032,-12)
    upper.deck("Indigo",-.751,1.687,.794,.261,.459,.014,.014,-12)
    upper.deck("SatinGold",-.737,1.696,.804,.093,.032,.007,.011,-12)
    for j in range(5):
        y=.414+j*.807
        upper.box("MarineSteel",1.754,y,.487,.025,.012,.683)
        upper.cyl("BrushedGold",2.172,y+.241,1.144,.09,.016,15)
        upper.cyl("Crystal",2.172,y+.241,1.208,.063,.128,15,.056)


def cabin_finish(lower,main,upper):
    # A pale wool sole, padded wall panels and a sculpted ceiling insert.
    lower.deck("Wool",0,-6.524,.016,4.213,3.179,.025,.259)
    lower.deck("Wool",0,3.897,.014,4.563,5.988,.022,.212)
    for i in range(-2,3):
        x=.635*i
        lower.deck("SilkOak",x,-8.328,1.162,.622,.091,2.18,.04)
        lower.deck("Chalk",x,-8.204,.993,.621,.143,.772,.064)
        lower.box("Cove",x-.3,-8.275,1.246,.011,.012,1.951)
    for x in (-1.308,1.308):
        lower.deck("SilkOak",x,-7.612,.327,.622,.644,.613,.077)
        lower.deck("Basalt",x,-7.612,.646,.645,.662,.033,.081)
        for z in (.185,.437):
            lower.deck("Chalk",x,-7.285,z,.552,.029,.221,.012)
            lower.cyl("BrushedGold",x,-7.256,z,.017,.039,9)
    for y,w,d in [(-6.646,3.194,2.694),(4.712,3.339,3.457)]:
        lower.deck("Polar",0,y,2.206,w,d,.056,.725,steps=10)
        lip(lower,"Cove",0,y,2.213,w+.105,d+.105,.77,.035,.014)
        lip(lower,"MarineSteel",0,y,2.177,w-.086,d-.086,.68,.024,.014)
        for s in (-1,1):
            for j in (-1,0,1):
                u=s*1.106;v=y+j*.934
                lower.deck("BootStripe",u,v,2.17,.103,.215,.028,.05)
                for t in (-1,1):lower.cyl("Opal",u,v+t*.049,2.149,.035,.018,14)
    for sign in (-1,1):
        for j in range(6):
            lower.rod("DarkOak",(sign*1.935,-7.114,1.57+j*.038),(sign*2.465,-5.092,1.57+j*.038),.015,6)
        lower.rod("MarineSteel",(sign*1.944,-7.114,1.162),(sign*2.445,-5.083,1.162),.026,9)
        for x,y in ((1.935,-7.114),(2.462,-5.092)):
            lower.box("DarkOak",sign*x,y,1.324,.087,.117,1.655)
            lower.box("BrushedGold",sign*(x-.048),y,1.338,.016,.043,1.628)
        for z,h,m in ((.534,.147,"DarkOak"),(1.936,.348,"SilkOak"),(1.768,.019,"BrushedGold")):
            lower.box(m,sign*2.206,-6.116,z,.11,2.13,h,-14.69*sign)
        for u in (.115,.886):
            lower.box("Biscuit",sign*(1.935+.53*u),-7.114+2.022*u,1.669,.035,.022,.224)
        for y in (-7.949,-5.25,2.949,6.757):drape(lower,sign*(1.757 if y<-7 else 2.311),y,2.231,.304)
        for i in range(2):
            pillow(lower,"Quilt",sign*(.308+i*.346),-7.723,.993,.443,.447,.166,180,.31)
        for j in range(2):lower.box("BrushedGold",sign*1.963,-5.023,1.17+j*.137,.147,.026,.074)
        for j in range(3):
            lower.box("SilkOak",sign*1.326,4.686,.16+j*.108,1.212,.053,.094)
        lower.box("SilkOak",sign*1.332,5.812,.213,1.314,2.285,.354)
    # Dressed bed, piping, linen throw and a small rounded dressing table.
    pillow(lower,"Indigo",0,-7.586,.989,.439,.386,.183,180,.272)
    lower.deck("SilkOak",0,-7.238,.228,1.982,2.303,.387,.126)
    lip(lower,"BootStripe",0,-7.238,.421,2.004,2.31,.119,.032,.029)
    for x in (-.655,0,.655):lower.box("SilkOak",x,-6.079,.239,.647,.039,.304)
    for x in (-.655,0,.655):lower.box("SatinGold",x,-6.049,.326,.129,.012,.018)
    lower.deck("SilkOak",1.994,-5.72,.344,.558,1.095,.681,.224)
    lower.deck("Basalt",1.977,-5.72,.726,.615,1.17,.064,.26)
    lower.deck("Indigo",1.969,-5.761,.78,.201,.273,.036,.016,8)
    lower.deck("Sheets",1.975,-5.753,.787,.193,.268,.012,.016,8)
    lip(lower,"SatinGold",1.977,-5.72,.749,.622,1.184,.269,.021,.037)
    lower.box("DarkOak",1.971,-5.714,.769,.18,.304,.033,12)
    # Continuously lit stair risers and etched salon ceiling.
    for y,d in [(3.578,3.556),(-2.275,4.498)]:
        lip(main,"BrushedGold",0,y,2.202,4.051,d,.564,.029,.037)
        lip(main,"Cove",0,y,2.191,4.007,d-.064,.538,.024,.026)
    refreshment(main,-.946,4.083,.391)
    # Backlit glass bar and quilted stainless swivel stools on the flybridge.
    soft_band(upper,"Polar",2.139,2.064,.467,.736,4.223,.886,.218)
    soft_band(upper,"MarineSteel",2.049,2.064,1.024,.931,4.319,.137,.252)
    soft_band(upper,"IceGlass",2.049,2.064,1.112,.939,4.313,.052,.243,.018)
    for h in (.09,.851):upper.box("Cove",1.762,2.064,h,.035,3.862,.021)
    for j in range(5):
        v=.435+j*.807
        stitched_stool(upper,1.28,v,0,90)
        stemware(upper,1.868,v+.052,1.144)
        for k in range(7):upper.cyl("IceLED",1.803+k*.072,v-.156+.15*sin(k*4),1.142,.012,.007,6)
    for k in range(6):
        u=2.304;v=.586+k*.193
        upper.cyl("ReefGlass" if k%2 else "Amber",u,v,1.241,.05,.192,12,.04)
        upper.cyl("MarineSteel",u,v,1.37,.018,.088,9)
    lip(upper,"Cove",0,.414,2.159,3.715,4.926,.793,.024,.026)
    for k in range(4):
        upper.cyl("BrushedGold",1.218,.395+k*.882,2.158,.065,.028,14)
        upper.cyl("Opal",1.218,.395+k*.882,2.137,.045,.021,13)


def terrace_detail(a):
    """Inset wing glazing, canted bulwarks, undercuts and softly radiused cap rails."""
    for side in (-1,1):
        # Curved topside of the beach club fairing into the side of the forward hull.
        def fender(y):
            t=max(0.,min(1.,(y-5.7)/4.8))
            return side*(3.26+.872*t*t*(3-2*t))
        ys=[5.7+.254*j for j in range(20)]+[13.739,14.631]
        sections=[]
        for j,y in enumerate(ys):
            u=fender(y)
            h=2.591 if j<21 else 2.53
            sections.append([(u-side*dx,y,z) for dx,z in
               ((.97,.088),(.254,.107),(.107,.367),(.074,.743),(.032,1.342),
                (.005,2.109),(0,2.323),(.008,2.395),(.041,2.47),(.106,2.545),
                (.227,h),(.972,h))])
        a.loft("Polar",sections)
        for z,r,m,off in [(.122,.112,"BootStripe",.213),(.285,.033,"MarineSteel",.132),
                            (1.353,.051,"BootStripe",.015),(2.421,.021,"MarineSteel",.006)]:
            rail(a,[(fender(y)-off*side,y,z) for y in ys],r,m,8)
        # Sweeping exterior pillars bracket the two open-air lounges.
        def fin(points,width):
            a.loft("Polar",[[(x,y,h) for x,y in rounded(side*xx,v,width,d,width*.42,6)]
                            for h,xx,v,d in points])
        fin([(2.63,3.068,7.342,3.78),(2.822,3.084,7.353,3.324),(3.018,3.075,7.116,2.55),
             (3.508,2.937,6.49,1.53),(4.175,2.83,5.783,1.172),(4.592,2.792,5.556,1.36),
             (4.783,2.787,5.612,1.778),(4.988,2.794,5.946,2.869)],.195)
        fin([(5.142,2.595,3.908,2.817),(5.43,2.58,3.797,2.127),(6.146,2.518,3.056,1.271),
             (7.035,2.51,2.137,.923),(7.313,2.517,2.053,1.371),(7.581,2.502,2.142,2.339)],.165)
        for h,y,dx,d in [(5.055,6.987,2.81,6.118),(7.666,3.219,2.744,6.634)]:
            soft_band(a,"Polar",side*dx,y,h,.407,d,.314,.192,.086)
            a.box("MarineSteel",side*(dx+.204),y,h+.018,.019,d-.365,.034)
            a.box("StepLED",side*(dx-.143),y,h-.156,.04,d-.417,.031)
        for y in (6.45,8.332,9.842):
            a.cyl("MarineSteel",side*2.479,y,4.964,.129,.069,12)
            a.cyl("Opal",side*2.479,y,4.918,.085,.034,12)
        # Coved rails pick up the step lights at the waterline.
        a.box("StepLED",side*2.297,18.388,.922,1.464,.026,.028)
        a.box("Cove",side*3.387,17.656,1.342,.034,1.419,.026)
        for y in (10.578,12.451,13.741):
            a.cyl("MarineSteel",side*3.837,y,2.693,.085,.098,11)
        for x in (.494,1.526,2.191):
            a.cyl("Opal",side*x,9.788,4.996,.051,.024,12)
            a.cyl("Opal",side*x,6.213,7.481,.051,.024,12)
        # Cockpit ledges and the padded rear-facing enclosure on the upper sun deck.
        for y in (3.398,5.891):
            a.rod("MarineSteel",(side*2.361,y,7.813),(side*2.361,y,8.703),.021,8)
        pillow(a,"Indigo",side*1.085,3.873,8.595,.541,.392,.138,180,.39)
        deck_green(a,side*2.129,6.014,7.838,.631)
    for z,y,w,d in [(4.939,9.89,5.734,.344),(7.48,6.466,5.232,.364),(10.034,4.206,4.432,.414)]:
        soft_band(a,"LightWash",0,y,z,w,d,.067,.157,.021)
        a.box("StepLED",0,y+.069,z-.036,w-.316,.057,.023)
    # Polished two-level pedestal bar. All radii share the same elliptical datum.
    def edge(t,k):
        return (.575+k*1.682*sin(t),7.584-k*.692*cos(t))
    def arc(m,inside,outside,z,d):
        rings=[]
        for i in range(53):
            t=1.541*(2*i/52-1)
            rings.append([(*edge(t,k),z+v) for k,v in
                         [(inside,0),(outside,0),(outside,d),(inside,d)]])
        a.loft(m,rings)
    arc("PoolLiner",.729,1.046,5.314,.863)
    arc("IceLED",1.025,1.068,5.363,.033)
    arc("MarineSteel",.779,1.052,5.286,.069)
    arc("MarineSteel",.562,1.193,6.115,.069)
    arc("IceGlass",.561,1.185,6.184,.047)
    arc("IceLED",1.078,1.119,6.104,.023)
    for i in (-1,0,1):
        x,y=edge(.592*i,.955)
        stitched_stool(a,.565+.95*i,6.222+.118*abs(i),5.27,180+16*i)
        stemware(a,x,y,6.231)
        a.cyl("BrushedGold",x-.123,y,6.238,.067,.014,17)
        a.cyl("Crystal",x-.123,y,6.308,.046,.147,12,.055)
        a.cyl("Citrus",x-.123,y,6.284,.041,.089,18)
        circle_band(a,"MarineSteel",x-.123,y,6.381,.055,.002,.003,20)
        a.cyl("Lemon",x-.155,y,6.382,.039,.009,24)
        a.cyl("Citrus",x-.155,y,6.387,.033,.002,24)
    # Recessed strip outlining the open sky above the spa.
    for i in (-1,1):
        a.rod("MarineSteel",(i*2.356,8.242,5.29),(i*2.31,7.329,7.491),.055,12)
    soft_band(a,"Polar",0,6.905,7.656,5.27,2.152,.224,.949,.088)
    lip(a,"Cove",0,6.895,7.531,4.81,1.716,.841,.04,.019)
    for i in range(8):
        a.cyl("Opal",(i-3.5)*.496,7.381,7.526,.049,.026,11)


def stern_club(a):
    # Loft the tapered chines into broad fold-out terraces and a rounded swim step.
    def outline(z,k):
        return [(x*(.92+.08*k),y,z) for x,y in rounded(0,13.13,7.82,12.27,1.26,11)]
    a.loft("BootStripe",[outline(-.78,0),outline(.25,.61)])
    a.loft("Polar",[outline(.249,.61),outline(.396,.96),outline(.721,1)])
    soft_band(a,"MarineTeak",0,13.837,.779,7.671,10.576,.122,1.154)
    lip(a,"MarineSteel",0,13.13,.692,7.886,12.335,1.272,.08,.082)
    for s in (-1,1):
        m=s*3.531
        soft_band(a,"Polar",m,11.767,1.704,1.126,7.182,1.654,.478,.14)
        soft_band(a,"Polar",s*3.864,12.392,2.506,1.29,5.467,.217,.614)
        soft_band(a,"MarineTeak",s*3.839,12.399,2.638,1.254,5.373,.067,.617,.018)
        soft_band(a,"Polar",s*3.562,16.482,1.068,.537,3.798,.63,.248)
        soft_band(a,"MarineSteel",s*3.571,16.776,1.272,.552,3.205,.102,.272)
        for y in (17.625,17.894):a.cyl("MarineSteel",s*3.593,y,1.466,.045,.182)
        a.rod("MarineSteel",(s*3.593,17.467,1.56),(s*3.593,18.054,1.56),.041)
        for j in range(2):
            a.box("IceLED",s*3.555,18.372,1.072+j*.078,.312,.023,.036)
        for y in (10.138,12.092,14.321):
            stanchion(a,(s*4.014,y,2.668),(s*4.014,y,3.569),True)
        handrail(a,[(s*3.203,9.062,3.569),(s*4.013,10.14,3.569),
                (s*4.013,14.333,3.569),(s*3.478,15.13,3.369),(s*3.478,17.498,1.794)],.042)
        a.box("Crystal",s*3.992,12.222,3.089,.026,4.247,.83)
        # Return the sloping rail to the transom and support its foot on deck.
        stanchion(a,(s*3.478,15.159,1.382),(s*3.478,15.159,3.346),True)
        stanchion(a,(s*3.478,17.488,1.391),(s*3.478,17.488,1.795),True)
        a.mesh("Crystal",[(s*3.473,y,z) for y,z in ((15.185,1.574),(17.457,1.574),(17.457,1.729),(15.185,3.274))],[(0,1,2,3)])
        # Low teak chaises and adjustable headrests looking over the water.
        u=s*3.494
        for v in (11.427,12.933):a.box("MarineSteel",u,v,2.763,.622,.092,.239)
        a.deck("WalnutSilk",u,12.211,2.861,.803,2.067,.097,.099)
        cushion(a,"Chalk",u,12.257,3.012,.806,2.017,.223)
        pillow(a,"Quilt",u,11.546,3.333,.722,.584,.17,180,.648)
        a.deck("Indigo",u,12.873,3.136,.808,.309,.021,.036)
        deck_green(a,s*3.481,10.446,2.652,.865)
        # Steps are 181 mm high, with a recessed amber nosing.
        for j in range(10):
            z=.84+(10-j)*.181
            y=14.775+.27*j
            a.box("Polar",s*2.506,y-.008,(z+.62)*.5,1.644,.254,z-.74)
            a.box("MarineTeak",s*2.506,y,z-.030,1.648,.27,.060)
            a.deck("StepLED",s*2.506,y+.132,z-.079,1.612,.028,.026,.012)
            a.box("LightWash",s*2.506,y+.121,z-.136,1.621,.016,.082)
        a.box("Cove",s*3.285,17.625,.906,.025,.567,.032)
        a.box("MarineSteel",s*.735,19.132,.738,.076,.313,.232)
        a.rod("MarineSteel",(s*.719,19.156,.722),(s*.719,20.261,-.348),.054)
    for j in range(6):
        a.box("MarineTeak",0,19.293+j*.186,.676-.183*j,1.411,.224,.047)
    # Raised pool with a transparent transom and visible underwater lamps.
    soft_band(a,"Polar",0,11.036,1.641,7.024,4.566,1.864,.644)
    a.deck("Polar",0,8.121,2.488,6.648,1.464,.121,.152)
    a.deck("MarineTeak",0,10.154,2.594,6.983,5.108,.112,.198)
    for s in (-1,1):a.deck("MarineTeak",s*2.592,13.674,2.585,1.92,1.932,.13,.043)
    plunge(a,0,14.838,1.188,3.237,4.958,.293,1.588,True)
    a.deck("Polar",0,14.862,1.001,3.461,5.095,.392,.255)
    a.box("Cove",0,17.394,.974,3.03,.032,.046)
    for j in range(11):
        x=(j-5)*.652
        y=17.521+(.91 if abs(x)<2.92 else .613)
        a.box("DeckSeam",x,y,.843,.009,1.73 if abs(x)<2.92 else 1.088,.004)
    for s in (-1,1):
        # Inlaid fender, sculpted cheek and chrome rubbing strip.
        for h,m,r in [(1.452,"BootStripe",.067),(1.556,"MarineSteel",.025),(2.478,"MarineSteel",.042)]:
            rail(a,[(s*3.272,7.3,h),(s*4.087,9.007,h),(s*4.087,14.275,h),(s*3.746,15.28,h-.5)],r,m)
        rail(a,[(s*2.758,5.352,4.888),(s*3.036,7.785,3.254),(s*3.464,9.112,2.961)],.167,"Polar",12)
        a.rod("MarineSteel",(s*2.636,9.864,2.676),(s*2.659,9.612,5.122),.081,12)
    # Aft conversation area, paired pearl sofas, throw pillows, two low gloss tables.
    sal=Model()
    for sign in (-1,1):
        sofa(sal,sign*1.233,10.393,180,2.288,"Chalk")
        pillow(sal,"Indigo",sign*1.659,10.504,.749,.444,.447,.161,180+sign*17,.312)
        pillow(sal,"Quilt",sign*.603,10.491,.725,.405,.427,.142,180-sign*14,.374)
        sal.deck("WalnutSilk",sign*1.339,11.532,.421,1.342,.698,.096,.328)
        sal.deck("Basalt",sign*1.339,11.532,.47,1.359,.703,.021,.303)
        sal.cyl("MarineSteel",sign*1.339,11.532,.212,.144,.424)
        refreshment(sal,sign*1.339,11.532,.486)
    merge_piece(a,sal,(0,0,2.65))
    # Upper terrace spans the saloon roof, leaving the port stairwell completely open.
    for x,y,w,d in [(.79,8.23,4.097,4.021),(-1.997,9.679,1.558,1.098)]:
        a.deck("Polar",x,y,5.123,w,d,.23,.134)
        start=6.318 if x>0 else y-d/2+.012
        end=y+d/2-.012
        a.deck("MarineTeak",x,(start+end)/2,5.24,w-.04,end-start,.06,.108)
    for s in (-1,1):
        x=2.724*s
        a.box("Crystal",x,7.712,5.699,.027,4.821,.82)
        handrail(a,[(x,5.26,6.161),(x,9.978,6.161),(s*2.479,10.197,6.161),(0,10.197,6.161)],.044)
        for y in (5.3,7.515,9.938):stanchion(a,(x,y,5.277),(x,y,6.161),True)
        a.box("StepLED",s*1.682,10.169,5.023,1.783,.053,.03)
        a.rod("MarineSteel",(s*2.424,5.416,5.201),(s*2.098,4.728,7.724),.085,13)
        a.rod("MarineSteel",(s*2.061,5.692,7.81),(s*1.86,4.514,10.109),.075,13)
        for j in range(5):
            a.cyl("Opal",s*1.891,1.077+j*1.097,7.488,.054,.021,13)
    a.box("Crystal",0,10.184,5.736,4.984,.026,.845)
    # Half-round swim-up bar on the upper terrace.
    plunge(a,.579,8.357,5.278,3.286,2.912,.922,.773)
    for k in (-1,1):
        u=.579+k*1.315
        rail(a,[(u,8.948+.487*cos(i*pi/18),6.044+.467*sin(i*pi/18)) for i in range(19)],.023)
        deck_green(a,.54+k*1.704,9.693,5.297,.617)
    # Graduated white yacht decks with bullnose edges, recessed overheads and a hardtop.
    for z,y,w,d,r in [(5.068,1.958,6.107,15.745,.94),(7.662,1.381,5.666,11.062,1.069),(10.194,.764,4.908,7.919,1.24)]:
        if z<6:
            # The upper stair opening cuts through the port edge.
            for s in (-1,1):
                a.deck("Polar",s*2.814,.256,z,.431,11.498,.327,.201)
                a.box("Cove",s*2.803,.312,z-.176,.041,11.111,.036)
            soft_band(a,"Polar",0,10.096,5.106,5.822,.446,.24,.215)
            continue
        soft_band(a,"Polar",0,y,z,w,d,.262,r,.104)
        lip(a,"MarineSteel",0,y,z+.061,w+.025,d+.025,r,.033,.038)
        lip(a,"StepLED",0,y,z-.145,w-.33,d-.33,r-.17,.041,.033)
        soft_band(a,"MarineTeak",0,y,z-.136,w-.441,d-.441,.049,r-.216,.017)
        lip(a,"Cove",0,y,z-.164,w-1.172,d-1.192,r-.59,.035,.026)
    soft_band(a,"MarineTeak",0,1.335,7.807,5.317,10.584,.064,.948)
    lip(a,"Polar",0,1.315,7.884,5.396,10.821,1.034,.099,.241)
    lip(a,"Crystal",0,1.315,8.331,5.251,10.716,1.006,.019,.744)
    lip(a,"SatinRail",0,1.315,8.728,5.303,10.773,1.029,.076,.068)
    for s in (-1,1):
        u=s*2.381
        for v in (-2.601,.165,2.793,5.669):stanchion(a,(s*2.606,v,8.005),(s*2.606,v,8.728),True)
        a.loft("Polar",[[(x,y,h) for x,y in rounded(s*xx,v,.357,w,.168)]
                       for h,xx,v,w in [(7.826,2.46,-1.61,2.885),(8.639,2.336,-1.74,2.214),
                                         (9.932,2.052,-.687,1.76),(10.172,1.984,-.602,1.923)]])
        a.rod("MarineSteel",(s*2.269,2.019,7.853),(s*1.972,2.066,10.065),.059,10)
        a.box("MarineGlass",s*2.439,-.747,8.902,.056,3.06,1.867)
        a.deck("Polar",s*1.318,4.61,8.015,1.556,2.206,.318,.308)
        cushion(a,"Chalk",s*1.318,4.61,8.243,1.493,2.173,.142)
        cushion(a,"Quilt",s*1.318,3.898,8.369,1.398,.414,.204)
        a.rod("MarineSteel",(s*2.606,3.044,5.234),(s*2.564,1.224,7.566),.071,11)
        for y in (-1.512,1.411,3.071):a.cyl("Halo",s*1.461,y,10.016,.043,.021,10)
    a.box("MarineGlass",0,-2.329,8.993,4.676,.089,2.155)
    a.deck("PVCell",0,-1.546,10.354,3.049,2.15,.044,.255)
    for j in range(8):a.box("MarineSteel",-1.314+j*.375,-1.543,10.381,.009,1.982,.004)
    radar_arch(a,10.352)
    # Stern ensign with modelled folds.
    a.rod("MarineSteel",(-2.229,9.848,5.964),(-2.319,10.788,7.419),.025,9)
    for j,m in enumerate(("Emerald","Sheets","Wine")):
        p=[]
        for i in range(7):
            t=(j+i/6)/3
            for k in (0,1):p.append((-2.325+1.042*t,10.778+.143*sin(11*t)-.25*k,7.41-.601*k-.281*t+.061*sin(t*9+k)))
        a.mesh(m,p,[(i,i+1,i+3,i+2) for i in range(0,12,2)])


def sky_terraces():
    """Crescent hotel with offset suites, planted terraces and an elevated pool."""
    a=Model()
    a.deck("QuayStone",0,0,.375,174,60,3.91,17)
    a.deck("HarbourSand",0,0,2.245,173.84,59.81,.404,17)
    a.deck("LagoonShade",0,3,7.05,143,29,9.535,5.6)
    for z in (2.692,6.358,11.916):a.deck("PearlStone",0,3,z,146,31,.679,5.731)
    for j in range(-15,16):
        a.box("HarbourPearl",4.372*j,-12.49,7.159,.494,.64,8.944)
    # Daylight passes through the central void and across the sky bridge.
    for side in (-1,1):
        for pier in range(3):
            x=side*(19.32+20.721*pier)
            y=2+1.313*pier**2
            n=(8,7,5)[pier]-(1 if side==1 and pier==1 else 0)
            a.box("LagoonShade",x,y,11.92+n*5.712,13.12,19.111,n*11.5)
            for j in range(n):
                v=x+side*((-1)**j*(1.96+.217*pier))
                yy=y+1.62*sin(pier*13+j*2+side)
                w=19.86+.779*cos(j*2.1)
                base=12.165+11.424*j
                a.box("LagoonPane",v,yy,base+5.694,w-1.367,22.773,11.341)
                for k in range(3):
                    h=base+3.808*k
                    a.box("PearlStone",v,yy,h,w,25.781,.497)
                    a.box("Balcony",v,yy-12.584,h+.728,w-.394,.168,.993)
                    a.box("Brass",v,yy-12.799,h+1.228,w-.354,.134,.077)
                for s in (-1,1):a.box("HarbourPearl",v+s*(w-.538)/2,yy,base+5.679,.538,25.689,11.357)
                for k in range(-2,3):a.box("HarbourSteel",v+k*3.427,yy-11.641,base+5.622,.186,.541,11.211)
                if j%2:
                    a.box("CoastPine",v,yy-12.155,base+.681,w*.572,.961,1.149)
                if j==n-1:
                    a.box("Porcelain",v,yy,base+11.528,w+.737,26.108,.722)
                    a.box("CoastPine",v,yy,base+12.093,w-.844,23.12,.842)
                    for k in (-1,1):
                        a.box("Timber",v+k*5.461,yy,base+13.776,.368,15.24,3.794)
                    a.box("PearlStone",v,yy,base+15.706,13.775,16.162,.574)
    for k in range(2):
        z=59.082+4.052*k
        a.deck("PearlStone",0,1,z,28.48,25.813,.632,2.31)
        a.box("LagoonPane",0,1,z+2.086,26.453,23.228,3.651)
        for j in range(-5,6):a.box("Brass",2.083*j,-10.822,z+2,.132,.352,3.982)
    a.deck("Porcelain",0,1,67.234,28.68,26.52,1.248,2.413)
    a.deck("Lagoon",0,-4,67.969,25.83,15,.391,2.288)
    for s in (-1,1):
        a.box("CoastPine",s*46.5,-20,3.06,41.781,7.679,1.437)
        a.box("Porcelain",s*25.29,-21,2.623,13.115,10.855,.353)
    return a


def marina_twist():
    """A quarter turn of screened aluminium fins around a continuous glazed shaft."""
    a=Model()
    levels,pitch=72,3.05
    def station(x,y,k):
        t=pi*.5*k/levels
        return (x*cos(t)-y*sin(t),y*cos(t)+x*sin(t),13.3+k*pitch)
    def plate(k,b):
        w,d,c=13.42+b,10.8+b,2.184
        return [station(x,y,k) for x,y in ((-w+c,-d),(w-c,-d),(w,-d+c),(w,d-c),
                                             (w-c,d),(-w+c,d),(-w,d-c),(-w,-d+c))]
    a.loft("LagoonPane",[plate(j,-.42) for j in range(levels+1)])
    for i in range(levels):
        a.loft("HarbourPearl" if (i+1)%18 else "Porcelain",[plate(i,.47),plate(i+.112,.48)])
        a.loft("Balcony",[plate(i+.114,.32),plate(i+.368,.32)],False)
    # Vary the fin depth across the four elevations. The thin perforated
    # screens are ribbons following the tangent, not rotated floor boxes.
    for side in range(4):
        half=10.99 if side%2==0 else 8.22
        count=12 if side%2==0 else 9
        for j in range(count+1):
            u=half*(2*j/count-1)
            b=.59 if j in (0,count) else (.368 if j%3==0 else .181)
            def blade(dx,dy,k):
                x,y=u+dx,-(10.8 if side%2==0 else 13.42)-dy
                for v in range(side):x,y=-y,x
                return station(x,y,k)
            a.loft("HarbourPearl" if j%3==0 else "HarbourSteel",
                   [[blade(dx,dy,k) for dx,dy in ((-b,.694),(b,.694),(b,.368),(-b,-.394))]
                    for k in range(0,levels+1,3)])
    roof=13.3+pitch*levels
    a.loft("HarbourPearl",[plate(levels,.72),plate(levels+.384,.72)])
    a.deck("HarbourShade",0,0,roof+2.92,18.1,20.1,3.55,1.93)
    for j in range(5):a.box("HarbourSteel",0,0,roof+1.5+j*.714,18.52,20.42,.202)
    for m,z,w,d,h in [("QuayStone",1.69,31,35,4.51),("LagoonShade",8.574,29,32,9.34),
                        ("Porcelain",4.07,32.6,36,.49),("HarbourPearl",12.96,32.2,35.4,.916)]:
        a.deck(m,0,0,z,w,d,h,4.282)
    for s in (-1,1):
        for i in range(-4,5):
            a.box("Porcelain",i*2.66,s*16.17,8.39,.33,1.13,8.76)
    # Cantilevered belvedere. Span is clear of the fairway and tender fingers.
    for m,z,r,h in [("QuayStone",1.1,14,5.86),("PearlStone",4.062,14.46,.69),
                    ("HarbourShade",1.04,14.12,.47)]:
        a.cyl(m,0,-39,z,r,h,44)
    for j in range(25):
        t=pi*(1+j/24)
        a.rod("MarineSteel",(14*cos(t),-39+14*sin(t),4.27),(14*cos(t),-39+14*sin(t),5.43),.074,5)
    rail(a,[(14*cos(pi*i/24),-39+14*sin(pi*i/24),5.44) for i in range(24,49)],.09,"MarineSteel",6)
    for j in (-1,1):
        a.cyl("Porcelain",j*6.5,-45,4.76,1.14,.893,12,1.61)
        a.cyl("CoastPine",j*6.5,-45,5.382,1.595,.563,12,1.41)
    return a


def promenade(a):
    """Two-storey waterfront galleries with shaded terraces and floating docks."""
    a.box("HarbourShade",0,-47.62,.757,199.91,.46,.669)
    a.box("Porcelain",0,-47.61,3.572,199.92,.531,.301)
    a.box("PearlStone",0,-31.29,4.081,177.19,18,.24)
    for j in range(-3,4):
        u=24.6*j
        a.box("LagoonShade",u,-24,8.609,23.79,14.95,8.825)
        for k in range(-3,4):
            x=u+k*3.198
            a.box("HarbourSteel",x,-31.57,8.521,.176,.295,8.718)
            if (k+2*j)%4==0:
                a.box("NightSuite",x+1.516,-31.589,6.285,2.45,.107,3.477)
            if k in (-3,0,3):
                a.box("QuayStone",x,-32.366,8.489,.668,2.212,8.74)
            else:
                a.box("LightWash",x,-31.816,8.109,2.86,.207,.096)
        for z in (8.616,13.128):
            a.box("PearlStone",u,-25.941,z,24.332,17.82,.481)
            a.box("HarbourSteel",u,-34.878,z+.103,24.14,.124,.14)
        a.box("Balcony",u,-34.606,9.389,23.846,.078,1.167)
        a.box("MarineSteel",u,-34.61,9.985,23.9,.116,.1)
        a.box("CoastPine",u,-32.995,13.611,21.12,1.348,.669)
        for s in (-1,1):
            x=u+5.34*s
            cover=("SunCloth","ReefGlass","HarbourShade","Biscuit")[(j+2*s)%4]
            a.loft(cover,[[(x+dx,y,z) for y,z in ((-33.29,8.32),(-37.33,7.565),(-37.33,7.331),(-33.29,8.14))]
                          for dx in (-4.18,4.18)])
            a.box(cover,x,-37.33,7.304,8.36,.088,.366)
            for t in (-1,1):
                a.cyl("Timber",x+t*3.978,-37.07,5.953,.093,3.524,6)
                a.cyl("Timber",x+t*1.876,-36.81,4.658,.103,.94,6)
                a.cyl("Porcelain",x+t*1.876,-36.81,5.123,.695,.091,9)
                a.box("Biscuit",x+t*1.876,-37.715,4.472,1.46,.54,.462)
                a.box("Timber",x+t*1.876,-38.012,4.77,1.53,.145,.777)
            a.box("QuayStone",x+s*4.68,-36.609,4.545,1.44,5.003,.817)
            a.box("CoastPine",x+s*4.68,-36.608,5.263,1.313,4.94,.671)
    for j in range(25):
        x=j*8.064-96.64
        a.box("HarbourShade",x,-47.907,2.185,.444,.481,2.14)
        a.box("QuayStone",x,-47.729,2.211,.892,.582,.302)
    for j in range(14):
        x=j*13.28-95.46
        for s in (-1,1):a.box("HarbourShade",x+s*.986,-42.441,4.548,.131,.483,.42)


def palm_palace():
    """Crescent resort facing the water. The keyhole is an open structural vault."""
    a=Model();rng=random.Random(428)
    coral="CoralStucco";edge="RoseStone";glass="LagoonPane";dark="Spandrel"
    def panel(m,x,y,z,w,h):
        a.mesh(m,[(x-w/2,y,z-h/2),(x+w/2,y,z-h/2),(x+w/2,y,z+h/2),(x-w/2,y,z+h/2)],[(0,1,2,3)])
    def crown(x,y,z,w):
        a.box(edge,x,y,z,w*1.064,w*1.021,.705)
        a.box(coral,x,y,z+w*.198,w*.68,w*.66,w*.411)
        for s in (-1,1):
            panel(dark,x,y+s*w*.331,z+w*.213,w*.247,w*.265)
            a.box(edge,x,y+s*w*.32,z+w*.367,w*.78,.52,.46)
        a.cyl("Patina",x,y,z+.409*w,.457*w,.052*w,8)
        a.loft("Patina",[[(x+w*r*cos(i*pi/4+pi/8),y+w*r*sin(i*pi/4+pi/8),z+w*h) for i in range(8)]
                  for r,h in [(.475,.418),(.399,.46),(.265,.5),(.154,.567),(.066,.726),(.006,.901)]])
        a.cyl("Brass",x,y,z+.913*w,w*.018,w*.124,7)
        for s in (-1,1):
            for t in (-1,1):
                a.cyl("RoseStone",x+s*w*.319,y+t*w*.318,z+.214*w,.046*w,.436*w,6,.029*w)
                a.cyl("Patina",x+s*w*.319,y+t*w*.318,z+.509*w,.057*w,.179*w,7,.004*w)
    def lancet(x,y,z,w,h):
        p=[(x+w*u,y,z+h*v) for u,v in [(-.5,0),(.5,0),(.5,.63),(.31,.842),(0,1),(-.31,.842),(-.5,.63)]]
        a.mesh(dark,p,[tuple(range(7))])
        panel(glass,x,y-.045,z+h*.292,w*.72,h*.566)
        # Recessed pointed fanlights with a projecting archivolt and paired lights.
        a.mesh(edge,[(x+dx*w,y-.102,z+v*h) for dx,v in
                ((-.5,.58),(-.43,.58),(-.34,.855),(-.281,.806),(0,1.004),(0,.931),
                 (.34,.855),(.281,.806),(.5,.58),(.43,.58))],
                [(i,i+1,i+3,i+2) for i in range(0,8,2)])
        panel(edge,x,y-.112,z+h*.294,w*.033,h*.575)
        panel(edge,x,y-.106,z+h*.59,w*.965,h*.047)
        panel("Brass",x,y-.119,z+h*.762,w*.058,h*.23)
    def block(x,y,w,h,n,pier=False,deep=24):
        a.box(coral,x,y,h/2,w,deep,h)
        front=y-deep/2; pitch=w/n;rows=int((h-10)/3.534)
        for z,width,t in [(6.31,.42,.76),(h-.64,1.19,.879),(h+.117,1.96,.423)]:
            a.box(edge,x,y,z,w+width,deep+width,t)
        for k in range(n):
            u=x-w*.5+(k+.5)*pitch
            panel(dark,u,front-.092,(h+4)/2,pitch*.756,h-9.72)
            for j in range(rows):
                z=7.11+j*3.532
                panel(rng.choice([glass,glass,"LagoonPane","LagoonShade","SeaCurtain","NightSuite"]),u,front-.212,z+1.618,pitch*.597,2.392)
                panel("Balcony",u,front-.813,z+.643,pitch*.734,.684)
                panel(edge,u+.203*pitch,front-.394,z+1.629,.063,2.432)
                panel(dark,u,front-.869,z+.264,pitch*.767,.079)
                if (k+j*7)%9==1:
                    a.box("CoastPine",u-.109*pitch,front-.922,z+.561,pitch*.291,.381,.463)
                if (k+j)%3:
                    panel("SeaCurtain" if (k+j)%4 else "NightSuite",u-.211*pitch,front-.317,z+1.613,pitch*.098,2.281)
                if (k*11+j*3)%13==0:panel("LightWash",u,front-.461,z+2.882,pitch*.278,.107)
            lancet(u,front-.181,h-5.166,pitch*.748,4.29)
            if not pier:lancet(u,front-.18,1.21,pitch*.751,4.815)
        for i in range(n+1):
            u=x-w/2+i*pitch
            a.box(edge if i in (0,n) else coral,u,front-.467,(h+1)*.5,.325 if i not in(0,n) else .687,1.074,h-1.23)
        for j in range(rows):
            z=7.04+j*3.532
            a.box(coral,x,front-.502,z,w,1.183,.418)
            a.box(edge,x,front-.988,z+.224,w,.249,.086)
            panel("Brass",x,front-.956,z+1.012,w-.127,.111)
            if not j%4:a.box(edge,x,y,z-.184,w+.517,deep+.64,.321)
        for s in (-1,1):
            u=x+s*(w/2+.05)
            for j in range(int(deep/4)):
                a.box(glass,u,y-deep/2+2+j*4,(h-1)*.5,.135,2.916,h-7.855)
            for j in range(rows):
                a.box(coral,u,y,7.07+j*3.532,.846,deep,.6)
        if pier:
            for k in (-1,1):a.box(edge,x+k*(w/2-.73),front-.875,h*.515,.664,1.13,h*.975)
            a.box(coral,x,front-.81,h-6.049,w-.752,.913,11.713)
            for t in (-1,1):
                for jj in range(6):
                    panel(edge,x+t*w*.354,front-1.37,h-9.03+jj*1.138,.362,.858)
            lancet(x,front-1.29,h-10.989,w*.484,9.865)
            crown(x,y-1,h+.65,w)
    for s in (-1,1):
        # Fan the lower wings towards the shore. Tower positions follow the parapet.
        for x,y,w,h,n,post,depth in [
             (29,0,15,90,3,1,33),(57,1,41,75,10,0,25),
             (81,0,9,78,2,1,29),(92,-.7,14,71,3,0,23),
             (104,-2,10,81,2,1,33),(116,-5,14,61,3,0,23),
             (127,-10,9,69,2,1,26),(138,-15,14,58,3,0,25),
             (150,-18,11,63,2,1,31),(164,-19,18,47,4,0,23),
             (179,-22,13,53,3,1,27)]:
            block(s*x,y,w,h,n,post,depth)
        for j in range(3):
            u=s*(152+j*29)
            a.box(coral,u,-37,5.412,31,19,10.414)
            a.box(edge,u,-37,10.538,32,19.721,.748)
            for k in range(-2,3):lancet(u+k*5.91,-46.584,1.855,4.54,7.61)
        crown(s*127,-22,69.18,5.7)
        a.box(coral,s*21.5,0,31,2.55,23,62)
    # Continuous inner surface and two recessed mouldings of the pointed ogee.
    profile=[(16.27,0),(16.27,21.12),(14.871,22.806),(16.459,24.941)]
    for i in range(29):
        t=i/28
        profile.append((16.459*(1-t)**3+3*24.2*t*(1-t)**2+3*18.7*t*t*(1-t),24.941*(1-t)**3+3*37*t*(1-t)**2+3*50.1*t*t*(1-t)+60.206*t**3))
    for s in (-1,1):
        for (x,z),(xx,zz) in zip(profile,profile[1:]):
            if abs(z-zz)<.00001:continue
            for Y in (-11.604,11.604):
                a.mesh(coral,[(s*x,Y,z),(s*21.94,Y,z),(s*21.94,Y,zz),(s*xx,Y,zz)],[(0,1,2,3)])
            a.mesh("Vault",[(s*x,-11.6,z),(s*x,11.6,z),(s*xx,11.6,zz),(s*xx,-11.6,zz)],[(0,1,2,3)])
        for off,m,r in [(0,edge,.519),(1.1,"Vault",.245),(1.821,edge,.205)]:
            rail(a,[(s*(x+off),-11.76,z) for x,z in profile],r,m,7)
    a.box(coral,0,0,66.574,45.663,23.311,12.75)
    a.box(edge,0,0,61.953,46.115,24,.923)
    a.box(edge,0,0,73.173,46.37,24.249,1.274)
    a.box(dark,0,-11.776,68.842,43,.656,5.716)
    for j in range(-6,7):
        a.box(coral,j*3.326,-12.264,68.764,.587,1,5.92)
        a.box(edge,j*3.326,-12.94,66.015,.49,1.983,1.631)
    for j in range(-5,6):lancet(j*3.326+1.663,-13.018,66.437,2.51,4.935)
    for s in (-1,1):
        for j in range(8):
            x=s*(8.38+j*1.765)
            z=61.278-j*1.626
            a.mesh(edge,[(x,-11.828,z+.55),(x+.49,-11.828,z),(x,-11.828,z-.55),
                         (x-.49,-11.828,z)],[(0,1,2,3)])
        rail(a,[(s*(x+.544),-11.924,z) for x,z in profile],.077,"LightWash",5)
    a.cyl(coral,0,0,75.231,10.6,3.365,22)
    def dome(x,y,z,r):
        a.cyl(edge,x,y,z,r*1.062,r*.092,36)
        a.loft("Patina",[[(x+r*f*cos(i*pi/22),y+r*f*sin(i*pi/22),z+r*h) for i in range(44)]
                              for f,h in [(1,.016),(.884,.147),(.642,.242),(.433,.302),(.235,.369),(.044,.449)]])
        for j in range(16):
            t=j*pi/8
            rail(a,[(x+r*f*cos(t),y+r*f*sin(t),z+r*h) for f,h in [(1,.03),(.86,.177),(.52,.29),(.073,.456)]],r*.009,"Brass",5)
        a.cyl("Brass",x,y,z+.497*r,.019*r,.283*r,8,.005*r)
    dome(0,0,76.995,11.11)
    a.cyl(coral,0,-18.5,7.584,23.136,15.016,36)
    a.cyl(glass,0,-18.5,7.283,23.211,10.211,36)
    for j in range(20):
        t=pi*(1+j/19)
        a.cyl(edge,23.167*cos(t),-18.5+23.167*sin(t),7.505,.615,14.54,8)
    dome(0,-18.5,15.15,23.15)
    for side in (-1,1):
        for j in range(3):
            x=(42+j*31)*side;y=-27-.78*j*j
            a.box(coral,x,y,5.98,32,18,11.717);a.box(edge,x,y,11.741,32.37,18.719,.773)
            for k in range(6):lancet(x-13.15+k*5.25,y-9.202,1.32,4,8.727)
            if j!=1:dome(x,y,12.311,8.316)
    # Low colonnade, curved approach and reflecting basins around the rotunda.
    for j in range(19):
        t=pi*(1+(j+.5)/19)
        a.box("RoseStone",23.98*cos(t),-18.5+23.98*sin(t),13.783,1.93,4.26,.816,t*180/pi)
        a.box("LightWash",23.33*cos(t),-18.5+23.33*sin(t),12.275,.32,2.28,.279,t*180/pi)
    for s in (-1,1):
        for j in range(8):
            x=s*(124+j*10.85)
            a.box("Timber",x,-65.5,4.92,7.334,6.108,.382)
            a.box("SunCloth",x,-65.5,5.234,7.12,5.993,.229)
            for dx in (-3.3,3.3):
                a.box("Timber",x+dx,-65.5,3.15,.292,5.84,3.529)
                a.box("SunCloth",x+dx*.813,-65.5,2.63,.261,5.454,2.798)
    # Sloping wet sand, pool, boardwalk, palm garden and individual chaises.
    a.deck("Sand",0,15,-1.441,479,223,3.995,39,steps=18)
    a.deck("Lawn",0,0,.74,428,143,1.213,21)
    a.deck("Limestone",0,-54,1.471,168,34,.274,16)
    for k in (-1,1):
        a.deck("Lagoon",k*30,-53.491,1.64,75.866,26,.12,12)
        a.deck("Limestone",k*101,-76.241,.639,6.125,39,.18,.863)
    for j in range(50):
        x=(j-24.5)*7.38
        for k in range(2):
            if abs(x)<11 and k==0:continue
            y=-89+8*k+1.17*sin(j*.343)
            a.cyl("Timber",x,y,1.896,.064,2.714,6)
            a.cyl("SunCloth" if (k+j)%4 else "ReefGlass",x,y,3.11,2.019,.72,10,.11)
            for s in (-1,1):a.box("Porcelain",x+1.234*s,y-1.36,.856,.866,2.242,.319)
    return a


def sail_hotel():
    """Jumeirah offshore hotel, scaled to the compressed coast. Z up, lagoon to -Y."""
    a=Model()
    # Stepped breakwater, porte-cochere and a curving approach from shore.
    for z,r,h,m,rt in ((.62,78,4.7,"QuayStone",73),(3.41,73,1.12,"Porcelain",72),
                        (4.16,70,.63,"CoastPine",70),(4.53,63,.29,"HarbourSand",63)):
        a.cyl(m,0,0,z,r,h,64,rt)
    for i in range(52):
        angle=2*pi*i/52
        a.deck("HarbourPearl",74*cos(angle),74*sin(angle),1.135,3.3,8.56,2.28,.86,i*360/52)
    for i in range(12):
        x=9*(1-cos(i*.25))
        a.box("QuayStone",x,65+i*9,3.89,11,9.65,1.2,-14*sin(i*.25))
        if i%2==0:a.cyl("HarbourPearl",x,65+i*9,1.5,1.6,4,10)
    for x,y,w,d,h in ((0,0,105,73,10),(8,0,89,76,14),(-12,-29,58,33,8)):
        a.deck("LagoonShade",x,y,4.6+h/2,w,d,h,13)
        for k in (0,.5,1):a.deck("Porcelain",x,y,4.64+h*k,w+3.7,d+3.7,1.41,14)
    # Smooth taper of the blue curtain wall. Separate continuous white bows project
    # in front of the glazing and join the spine just below the beacon.
    def span(t):
        back=26+4*t
        width=73*(1-t**1.56)+5
        return back-width,back,27*(1-.71*t**2)
    def panel(u,t,s):
        l,r,w=span(t)
        return (l+(r-l)*u,s*w*(.705+.295*sin(pi*u)),12+t*173)
    for s in (-1,1):
        wall=[[panel(j/8,i/48,s) for j in range(9)] for i in range(49)]
        a.mesh("SailBlue",[p for row in wall for p in row],
               [(k,k+1,k+10,k+9) if s<0 else (k,k+9,k+10,k+1)
                for i in range(48) for j in range(8) for k in [i*9+j]])
        for row in wall[1:46]:
            a.loft("HarbourPearl",[[p,(p[0],p[1]+s*.47,p[2]),(p[0],p[1]+s*.47,p[2]+.36),(p[0],p[1],p[2]+.36)] for p in row])
        for j in range(1,16):
            rail(a,[(x,y+s*.19,z) for x,y,z in (panel(j/16,k/16,s) for k in range(17))],.113,"HarbourSteel",5)
        for u in (.14,.86):
            rail(a,[panel(u,i/24,s) for i in range(25)],.63,"HarbourSteel",6)
        def exo(u,t,offset=0):
            x,y,z=panel(u,t,s)
            return (x,s*(span(t)[2]+5.8+offset),z)
        for v,r in ((0,2.73),(1,2.48),(.056,.93)):
            rail(a,[exo(v,i/32) for i in range(33)],r,"Polar",10)
        # Suspended diagonal spars and ties at each sky lobby.
        for j,(t,b) in enumerate(zip((.027,.237,.457,.663,.82),(.237,.457,.663,.82,.945))):
            rail(a,[exo(j%2,t),exo(1-j%2,b)],1.63,"Polar",9)
            for u in (0,1):rail(a,[panel(u,t,s),exo(u,t,1)],1.78,"Porcelain",8)
            rail(a,[exo(0,t),exo(1,t)],.53,"Porcelain",6)
            rail(a,[exo(0,t,-.612),exo(1,t,-.612)],.15,"LightWash",5)
            for k in range(1,4):
                f=t+(b-t)*k/4
                u=k*.25 if j%2==0 else 1-.25*k
                rail(a,[panel(u,f,s),exo(u,f)],.372,"HarbourPearl",6)
                rail(a,[exo(u,f,-.15),exo(u,t)],.129,"HarbourSteel",5)
        rail(a,[exo(1,.93),(32,s*8,196),(34,s*1.6,209)],2.16,"Polar",10)
    # Tensioned fabric wrapping the open atrium, curved in two directions.
    for side in (0,1):
        def endwall(j,i):
            t=i/48
            x,y,z=panel(side,t,1)
            k=j/12*2-1
            return (x+(-1 if not side else 1)*(1-k*k)*(6.7 if not side else 2.2)*(1-.78*t),k*y,z)
        end=[[endwall(j,i) for j in range(13)] for i in range(49)]
        a.mesh("SailSilk" if side==0 else "SailBlue",[p for row in end for p in row],
               [(k,k+13,k+14,k+1) if not side else (k,k+1,k+14,k+13)
                for i in range(48) for j in range(12) for k in [i*13+j]])
        for row in end[2::3]:rail(a,row,.29,"HarbourPearl",5)
        for j in range(2,12,2):
            rail(a,[(x+(.16 if side else -.16),y,z) for x,y,z in [row[j] for row in end[::2]]],
                 .18,"HarbourSteel" if side else "HarbourPearl",5)
        for s in (-1,1):
            rail(a,[panel(side,i/24,s) for i in range(25)],1.2,"Porcelain",8)
    # Cantilevered restaurant at the seaward bow, helipad and its supporting Y.
    for x in (-13,2):a.rod("Polar",(x,0,129),(-32,0,149),2.5,10)
    for m,z,w,d,h in [("HarbourPearl",149,36,51,1.8),("SailBlue",152.28,36,50,5),
                      ("Polar",155.33,39,54,1.38)]:
        a.deck(m,-30,0,z,w,d,h,10)
    # Glazed sky restaurant, bridge, clamshell soffit and radial metal transoms.
    a.loft("HarbourPearl",[[(x,y,z) for x,y in rounded(-29,0,w,d,r,8)]
                            for z,w,d,r in ((144.06,13,19,6),(146.635,27,38,11),(148.36,36,51,10))])
    for m,z,w,d,h in [("Polar",149.1,25,13,1.52),("SailBlue",152.14,25,12,4.86),
                      ("HarbourPearl",155.09,25,13.22,1.02)]:
        a.box(m,-.816,0,z,w,d,h)
    for x,y in rounded(-30,0,36.37,50.37,10,8):
        a.rod("HarbourSteel",(x,y,149.68),(x,y,154.83),.183,6)
    for s in (-1,1):
        for k in range(8):
            a.box("HarbourSteel",-12+3*k,s*6.09,152.13,.171,.26,4.88)
        a.rod("Polar",(27,11*s,137),(53,s*5,155),2.02,10)
        a.rod("Polar",(26,10*s,145),(45,s*9,155),1.14,10)
        a.rod("HarbourSteel",(30,4*s,174),(53,s*13,156.25),.217,6)
        a.rod("Polar",(27,4*s,156),(46,4*s,156),.817,9)
        for k in range(12):
            x=-47+k*6.736
            a.box("Porcelain",x,s*36.53,9.53,.565,1.16,9.7)
    a.box("Patina",37,0,157,18,7.55,.813)
    a.cyl("Polar",54,0,156,14.74,2.92,44,17)
    a.cyl("Patina",54,0,157.62,16.47,.44,44)
    for dx in (-3,3):a.box("Porcelain",54+dx,0,157.942,1.31,10,.18)
    a.box("Porcelain",54,0,157.93,5,1.25,.15)
    rail(a,[(54+12*cos(i*pi/20),12*sin(i*pi/20),157.978) for i in range(41)],.316,"Porcelain",6)
    a.cyl("Porcelain",30,0,183,6.1,24,14,3.6)
    a.cyl("Polar",33,0,205,1.832,43,10,.363)
    a.cyl("StepLED",33,0,226.62,.462,.68,9)
    return a


def corniche():
    """Ribbed mid-rise, rounded residential balconies, blue glazing and a shaded retail arcade."""
    a=Model()
    for i,(x,w,h,depth,offset) in enumerate([(-72,32,96,28,0),(-31,33,148,32,6),(16,46,112,37,0),(61,30,181,31,8)]):
        wall=["QuayStone","Porcelain","PearlStone","HarbourPearl"][i]
        a.deck("LagoonPane",x,offset,h/2,w,depth,h,5,steps=5)
        for j in range(int(h/3.581)):
            z=j*3.581+1.42
            # Sinuous balconies and setback smoke-glass balustrades.
            bump=1.36*sin(.389*j+i*2.74)
            width=w+3.8+1.084*cos(.393*j)
            if i%2:
                a.deck(wall,x+bump,offset,z,width,depth+4.441,.352,6.23,steps=3)
                a.deck("Balcony",x+bump,offset,z+.667,width-.56,depth+3.892,.806,6.16,steps=3)
            else:
                a.box(wall,x,offset,z,width-1.208,depth+2.199,.367)
                a.box("HarbourShade",x,offset-depth*.5-.738,z+.806,w,.142,.749)
        for s in (-1,1):
            a.deck(wall,x+s*(w*.5-2.45),offset,h*.487,3.15,depth+2.525,h*.978,.781)
            a.deck("HarbourSteel",x+s*(w*.5-2.43),offset-depth*.5-1.372,h*.5,1.24,.498,h,.143)
        for j in range(10):
            u=x+w*(j-4.5)*.078
            a.box("HarbourSteel",u,offset,h*.5,.221,depth+.44,h)
            for k in range(2,int(h/3.581)-1):
                if (j*139+k*31+i)%7 not in (0,1):continue
                z=1.42+k*3.581
                v=offset-depth*.5-.238
                m="NightSuite" if (j+k*5+i)%4==1 else "SeaCurtain"
                a.mesh(m,[(u+dx,v,z+y) for dx,y in ((.185,1.06),(.078*w-.27,1.06),(.078*w-.27,3.199),(.185,3.199))],[(0,1,2,3)])
        a.deck(wall,x,offset,h,w+1.948,depth+2.18,.932,3.88)
        a.deck("LagoonShade",x,offset,h+3.141,w*.72,depth*.733,6.214,3.136)
        a.box(wall,x,offset,h+6.297,w*.741,depth*.754,.665)
        a.box(wall,x,offset,h+7.63,w*.328,depth*.355,2.67)
        for s in (-1,1):
            for j in range(4):
                a.box("HarbourSteel",x,offset+s*depth*.373,h+1.055+j*1.18,w*.634,.308,.3)
            if i%2:
                a.rod(wall,(x+s*w*.304,offset,h+5.768),(x+s*w*.229,offset,h+14+4*i),.501)
                a.box(wall,x+s*w*.24,offset,h+9,1.24,depth*.548,6.23)
            if i==1:
                a.rod("HarbourSteel",(x+s*w*.229,offset,h+6.47),(x,offset,h+22),.341)
        if i==3:
            a.cyl("HarbourSteel",x,offset,h+12,8.223,8.78,22,6.17)
            a.cyl("Porcelain",x,offset,h+20,6.322,8.78,22,1.15)
            a.cyl("HarbourSteel",x,offset,h+29,.817,15.8,10,.241)
        if i==2:
            for k in range(-2,3):
                a.box("HarbourPearl",x+6.8*k,offset-19.98,h*.49,.516,1.57,h)
    promenade(a)
    a.box("QuayStone",0,-4,1.733,200,87,4.299)
    a.box("Lawn",0,-34,3.966,199.951,14.545,.247)
    a.box("PearlStone",0,-45,4.124,199.984,7.286,.482)
    for j in range(80):
        x=j*2.5-98.736
        a.rod("MarineSteel",(x,-47.426,4.331),(x,-47.819,5.377),.047,6)
    for j in range(4):a.box("MarineSteel",0,-47.521-.099*j,4.563+.278*j,200,.049,.061)
    for j in range(15):
        x=j*13.28-93
        a.cyl("HarbourShade",x,-41.288,6.012,.087,4.117,8)
        a.cyl("Opal",x,-41.286,8.171,.308,.414,8,.22)
        a.box("Timber",x-2.46,-42.437,4.81,2.6,.542,.261)
        a.box("Timber",x-2.46,-42.133,5.016,2.621,.182,.695)
    return a

def swimmer(dolphin):
    """Swimming in local +X. Horizontal flukes for the pod, vertical lunate tails for fish."""
    a=Model()
    def fin(m,p):
        # Lens-shaped fin with a crisp trailing edge.
        c=[sum(v[i] for v in p)/len(p) for i in range(3)]
        side=2 if abs(c[1])>.1 else 1
        a.mesh(m,p+[tuple(v+(.032 if i==side else 0) for i,v in enumerate(c)),
                    tuple(v-(.032 if i==side else 0) for i,v in enumerate(c))],
               [(i,(i+1)%len(p),len(p)) for i in range(len(p))]+
               [((i+1)%len(p),i,len(p)+1) for i in range(len(p))])
    if dolphin:
        frames=[(-1.54,.039,-.058),(-1.29,.071,-.062),(-.91,.127,-.049),(-.62,.181,-.005),
                (-.24,.257,.031),(.19,.293,.048),(.529,.272,.061),(.669,.247,.058),(.731,.237,.047),
                (.839,.194,.028),(.899,.153,.009),(.946,.101,-.023),(.986,.069,-.044),(1.036,.057,-.048),(1.187,.042,-.037),(1.23,.013,-.036)]
    else:
        frames=[(-.442,.017,.003),(-.357,.043,.006),(-.257,.086,.009),(-.128,.126,.016),
                (.058,.149,.024),(.192,.137,.017),(.268,.115,.016),(.364,.066,-.011),(.425,.012,-.024)]
    for mat,start,end in [("Cetacean" if dolphin else "BlueBack",0,10),("Pewter",10,15),("PearlBelly",15,24)]:
        n=end-start+1
        a.mesh(mat,[(x,r*sin(t*pi/24)*s*(.864 if dolphin else .539),z+r*sin(pi/2-t*pi/24)) for s in (-1,1)
                    for x,r,z in frames for t in range(start,end+1)],
               [([i,i+n,i+n+1,i+1] if s else [i+1,i+n+1,i+n,i]) for s in (0,1)
                 for j in range(len(frames)-1) for k in range(n-1) for i in [s*len(frames)*n+j*n+k]])
    if dolphin:
        fin("Cetacean",[(.023,0,.282),(-.128,0,.422),(-.237,0,.503),(-.339,0,.546),(-.465,0,.58),(-.43,0,.547),
                        (-.402,0,.479),(-.398,0,.414),(-.41,0,.35),(-.471,0,.285),(-.568,0,.184)])
        for s in (-1,1):
            fin("Cetacean",[(.546,s*.171,.03),(.475,s*.298,-.011),(.159,s*.576,-.234),
                          (-.051,s*.65,-.312),(.086,s*.411,-.103),(.212,s*.205,-.049)])
            fin("Cetacean",[(-1.185,0,-.055),(-1.268,s*.223,-.066),(-1.381,s*.37,-.074),(-1.493,s*.439,-.084),
                          (-1.653,s*.509,-.101),(-1.595,s*.442,-.091),(-1.549,s*.367,-.082),(-1.528,s*.277,-.078),(-1.544,s*.16,-.068),(-1.609,s*.041,-.062)])
            marine_bulb(a,"BootStripe",.72,s*.201,.029,.038,.015,.026)
            marine_bulb(a,"Glint",.736,s*.214,.034,.007,.004,.006,8,4)
            rail(a,[(.799,s*.167,-.055),(.921,s*.097,-.079),(1.061,s*.049,-.068),(1.202,s*.028,-.042)],.006,"BootStripe",5)
        marine_bulb(a,"BootStripe",.432,0,.33,.034,.045,.007,10,5)
    else:
        for sign in (-1,1):
            fin("FinGold",[(-.365,0,0),(-.49,0,.134*sign),(-.642,0,.201*sign),(-.511,0,.038*sign),(-.491,0,0)])
            fin("FinGold",[(.137,0,.144*sign),(-.131,0,.203*sign),(-.252,0,.091*sign)])
            s=sign
            fin("Pewter",[(.195,.069*s,.011),(.125,.133*s,-.023),(-.091,.188*s,-.096),(.058,.09*s,-.036)])
            for m,r,y in [("FinGold",.034,.053),("BootStripe",.025,.059),("Glint",.009,.071)]:
                marine_bulb(a,m,.278,s*y,.034,r,r*.4,r,10,5)
            rail(a,[(.236,.044*s,.108),(.201,.074*s,.043),(.214,.071*s,-.05),(.256,.026*s,-.081)],.005,"BlueBack",5)
            rail(a,[(-.34,s*.025,.012),(-.135,s*.065,.042),(.062,s*.079,.043),(.198,s*.074,.039)],.006,"FinGold",5)
    return a

def marine_scene(stage,models,library):
    # Real, independently animated meshes in each USD export. Swimming direction is local -Y.
    main="/World/"+MARINA+"/Offshore_Yacht_01"
    # Local lights inherit the boat transform throughout the cruise.
    for vessel in [main,"/World/"+MARINA+"/"+BOARDING]:
        for i,(x,y,z,w,d,flux,c) in enumerate([
                (0,9.314,4.917,3.85,1.179,291,(1,.584,.296)),
                (.55,6.619,7.406,3.38,.782,333,(1,.743,.462)),
                (0,3.184,9.953,3.13,.77,306,(1,.53,.264)),
                (0,14.365,2.637,1.41,2.46,141,(.154,.686,1.))]):
            lamp=UsdLux.RectLight.Define(stage,vessel+f"/DeckLighting/Indirect_{i+1}")
            lamp.AddTranslateOp().Set(Gf.Vec3d(x,y,z))
            lamp.CreateWidthAttr(w);lamp.CreateHeightAttr(d);lamp.CreateIntensityAttr(flux)
            lamp.CreateColorAttr(Gf.Vec3f(*c));lamp.CreateSpecularAttr(.144)
            UsdLux.ShadowAPI.Apply(lamp.GetPrim()).CreateShadowEnableAttr(True)
    origin=main+"/BowWave"
    for tag,count in (("Bottlenose",3),("Trevally",8)):
        for j in range(count):
            path=origin+"/"+tag+"_"+str(j+1)
            xform=UsdGeom.Xform.Define(stage,path)
            tr=xform.AddTranslateOp();rot=xform.AddRotateXYZOp()
            mesh=UsdGeom.Xform.Define(stage,path+"/Body").GetPrim()
            if j:
                mesh.GetReferences().AddInternalReference(origin+"/"+tag+"_1/Body")
                mesh.SetInstanceable(True)
            else:author_meshes(stage,path+"/Body",models[tag],library)
            fish=tag=="Trevally"
            for f in range(0,1801,4 if not fish else 8):
                t=f/30
                phase=(t*(.35 if fish else .226)-(.114 if fish else .227)*j+.158)%1
                u=phase*(3.052 if fish else 2.272)
                h=(-.376+(.871 if fish else 1.584)*4*u*(1-u)) if u<1 else -.376-.314*sin((phase-(1/(3.052 if fish else 2.272)))*pi)
                x=(5.332+.489*(j%4) if fish else 6.284+1.311*j)+.269*sin(t*pi*.8+j)
                y=(-13.31-j*.412 if fish else -8.151-j*3.431)-sin(2*pi*phase-1.461)*2.27
                tr.Set(Gf.Vec3d(x,y,h),f)
                rot.Set(Gf.Vec3f(0,(u-.5)*108 if u<1 else 0,-90+5.641*sin(t*2*pi+j)),f)
    for name,xyz,aim,lens in [("SternPoolCam",(7.44,39.18,9.311),(0,8.08,4.841),26),
                             ("SeaTerraceCam",(-2.707,13.24,4.221),(0,10.23,3.329),17),
                             ("PoolBarCam",(-.885,3.96,6.93),(.78,7.803,6.024),16),
                             ("BowLifeCam",(13.761,-10.11,2.128),(6.586,-12.115,.623),21)]:
        cam=UsdGeom.Camera.Define(stage,main+"/"+name)
        cam.CreateClippingRangeAttr(Gf.Vec2f(.043,4900))
        cam.CreateHorizontalApertureAttr(36);cam.CreateVerticalApertureAttr(22.5)
        cam.CreateFocalLengthAttr(lens)
        cam.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(Gf.Vec3d(*xyz),Gf.Vec3d(*aim),Gf.Vec3d(0,0,1)).GetInverse())


def patrol_vehicle():
    a = Model()
    a.deck("Graphite", 0,0,.35,2.81,1.3,.21,.2)
    a.deck("Porcelain", 0,0,.55,3.04,1.41,.33,.26)
    a.deck("Emerald", 0,0,.66,3.06,1.417,.091,.22)
    for s in (-1,1):
        a.deck("Porcelain", s*1.26,0,.84,.53,1.41,.43,.15)
        for t in (-1,1):
            a.rod("Tire", (s*.974,t*.56,.3),(s*.974,t*.764,.3),.30,20)
            a.rod("Alloy",(s*.974,t*.764,.3),(s*.974,t*.79,.3),.163,16)
            a.rod("Navy", (s*.974,t*.79,.3),(s*.974,t*.8,.3),.091,12)
            a.rod("Navy",(s*1.24,t*.587,.97),(s*.92,t*.587,1.88),.04)
            a.box("Ruby" if s<0 else "WarmLamp", s*1.526,t*.421,.855,.027,.33,.103)
        a.box("Signal", 0,s*.717,.641,1.26,.022,.04)
        a.box("Teak", s*.48,0,.83,.51,1.16,.14)
        a.box("Walnut", s*.48-.245,0,1.095,.12,1.16,.55)
    a.deck("Porcelain", 0,0,1.91,2.54,1.55,.132,.18)
    a.panels(0,0,2,2.09,1.18,5,3)
    a.cyl("Navy", .83,0,2.129,.2,.147)
    a.cyl("Signal", .83,0,2.222,.167,.068)
    a.cyl("Porcelain", .83,0,2.29,.176,.068)
    return a


def palm(seed):
    """Feather palms, with tapered curved pinnae lifted off the central rachis."""
    rng=random.Random(seed)
    a=Model()
    h,lean=rng.uniform(4.35,6.71),rng.uniform(.42,1.21)
    rings=[]
    for i in range(26):
        u=i/25
        r=.138-.048*u+.062*math.exp(-u*14)+.017*math.sin(2.64*i)
        rings.append([(lean*u*u+r*cos(j*pi/5),.185*sin(u*pi)+r*sin(j*pi/5),h*u) for j in range(10)])
    a.loft("PalmBark",rings)
    for j in range(18):
        angle=j*2.4+rng.uniform(-.184,.184)
        dx,dy=cos(angle),sin(angle)
        size=rng.uniform(2.93,3.69)*(1-j*.033)
        rise=rng.uniform(2.05,2.79)+j*.038
        fall=rng.uniform(3.66,4.29)-j*.158
        sway=rng.uniform(-.51,.51)
        def p(t,b=0.,z=0.):
            w=b+sway*t*t
            return lean+size*t*dx-dy*w,size*t*dy+dx*w,h+t*(rise-fall*t)+z
        mat=("Shade","Leaves","Palm","LeafMid","Frond")[min(4,j//4)]
        for k in range(8):
            t=k/8
            w=.061-.037*t
            a.mesh(mat,[p(t,-w),p(t,w),p(t+.125,w*.811),p(t+.125,-w*.811)],[(0,3,2,1)])
        for side in (-1,1):
            for k in range(23):
                t=.07+k*.039+rng.uniform(-.009,.009)
                length=.584*math.pow(sin(pi*t),.674)*rng.uniform(.719,1.147)
                bend=rng.uniform(.27,.817)
                w=side*length
                step=length*.306
                m=rng.choice((mat,mat,mat,mat,"LeafLight" if j>11 else "LeafMid"))
                a.mesh(m,[p(t),p(t+.027),p(t+step*.43+.027,w*.538,-.066),
                          p(t+step,w,-bend*length),p(t+step*.43,w*.534,-.054)],
                          [(0,1,2,4),(4,2,3)])
    for j in range(7):
        a.bush("PalmBark",lean+.171*cos(j*2.4),.171*sin(j*2.4),h-.128,.112,.102,.153,6)
    return a


def border_garden(a,x,y,z,length,width,seed):
    # Dense understory and individually curved bird-of-paradise leaves.
    rand=random.Random(seed)
    a.deck("Coquina",x,y,z+.186,width,length,.372,.131)
    a.deck("DarkOak",x,y,z+.378,width-.096,length-.085,.024,.09)
    for i in range(int(length*3.33)):
        u=x+width*rand.uniform(-.332,.332)
        v=y+(i+.47)*.299-length*.5
        h=rand.uniform(.268,.657)
        a.bush("Shade" if i%4 else "Leaves",u,v,z+.517,width*.292,.331,.236)
        for j in range(16):
            t=j*2.4+rand.random()
            extent=width*rand.uniform(.137,.483)
            H=h*rand.uniform(.668,1.226)+j*.018
            def p(f,b=0.,dz=0.):
                return (u+extent*f*cos(t)-b*sin(t),v+extent*f*sin(t)+b*cos(t),z+.399+H*(1.598*f-.632*f*f)+dz)
            w=rand.uniform(.027,.095)
            a.mesh(rand.choice(("LeafMid","Leaves","Palm","Frond","Palm","LeafLight")),
                   [p(0),p(.55,-w),p(.68,0,.086),p(1.18,0,-.091),p(.55,w)],
                   [(0,1,2),(2,1,3),(0,2,4),(2,3,4)])
        if rand.random()<.31:
            for j in range(6):
                a.bush("OrchidBlush" if j%2 else "Flower",u+.135*sin(j*2.4),v+.096*cos(j*2.4),z+.52+h+.057*cos(j),.064,.068,.059,5)


def harbour():
    """Separate, non-financial city context. Modelled quay, hotels and office clusters."""
    a=Model()
    rand=random.Random(371)
    for i in range(81):
        az=-64+1.74*i
        distance=1885+85*cos(.155*i)+46*sin(.266*i)
        x,y=rotate(0,distance+224,-az)
        a.box("QuayStone",x,y,1,79,453,6,-az)
        x,y=rotate(0,distance,-az)
        a.box("CoastPine",x,y,6,73,18,8,-az)
        for j in range(3):
            x,y=rotate(rand.uniform(-7,7),distance+42+j*113,-az)
            cluster=max(math.exp(-((az-t)/w)**2) for t,w in ((-46,7),(-13,9),(15,6),(39,8),(62,4)))
            h=(rand.uniform(16,37) if not j else rand.uniform(18,42)+rand.uniform(52,223)*cluster*rand.uniform(.428,1.163))
            w,d=rand.uniform(24,47),rand.uniform(28,59)
            angle=-az+rand.uniform(-19,19)
            if i%8==3 and j==1:h*=1.25
            mat=rand.choice(("HarbourSteel","HarbourBlue","HarbourPearl","HarbourSand","HarbourBlue"))
            if j==0:mat="QuayStone" if i%3 else "HarbourPearl"
            def slab(mat,u,v,z,width,depth,height):
                dx,dy=rotate(u,v,angle)
                a.box(mat,x+dx,y+dy,z,width,depth,height,angle)
            levels=1 if h<68 else rand.choice((2,3,4))
            for k in range(levels):
                z=h*k/levels
                width=w*(1-.121*k)
                depth=d*(1-.111*k)
                if i%5==2 and j:
                    a.cyl(mat,x,y,z+h/(2*levels),width*.529,h/levels,12,width*.458)
                    a.cyl("HarbourPearl",x,y,z+h/levels,width*.47,2.44,12)
                else:
                    slab(mat,0,0,z+h/(2*levels),width,depth,h/levels)
                    slab("HarbourPearl",0,0,z+h/levels,width+.73,depth+.79,1.46)
                    if h>57:
                        for s in (-1,1):
                            slab("HarbourPearl",s*width*.438,-depth*.488,z+h/(2*levels),1.68,2.6,h/levels)
                        # Horizontal sunshades on the seaward elevation.
                        for row in range(1,int(h/(levels*5.6))):
                            zz=z+row*5.6
                            a.mesh("HarbourShade" if (row+i)%4 else "HarbourPearl",
                                [(x+u,y+v,zz+f) for f in (0,1.05) for u,v in
                                 [rotate(s*width*.496,-depth*.5-.36,angle) for s in (-1,1)]],[(0,1,3,2)])
            slab("HarbourPearl",0,0,h+2.57,w*.418,d*.397,6)
            if h>123:
                a.cyl("HarbourSteel",x,y,h+13,1.17,26,5,.272)
                if i%4==1:a.cyl("HarbourPearl",x,y,h+21,4.81,42,8,.493)
    return a

def coast(angle, inset=0):
    """Elliptical arc in plan. Inset is measured inland from the lagoon."""
    t=radians(angle)
    return ((170+inset)*sin(t), -64+(159+inset)*cos(t))


def strip(a, material, lo, hi, z, first=-TIP, last=TIP, n=164):
    # Join adjacent cross sections. Reversing the inside and outside arcs
    # avoids triangulating a concave shoreline with a fan.
    pts=[]
    for i in range(n+1):
        t=first+i*(last-first)/n
        for k in (lo,hi):
            edge=k
            if material=="Grass" and k==9:
                edge+=.732*sin(.802*t)+.34*sin(2.08*t)+.16*sin(3.37*t)
            pts.append((*coast(t,edge),z))
    a.mesh(material,pts,[(i,i+2,i+3,i+1) for i in range(0,n*2,2)])


def strand(a):
    # The arc and the curved beaches share their end vertices. The high
    # dry beach falls over a damp, scalloped apron to a submerged toe.
    strip(a,"Sand",6,124,1.015,n=452)
    def cross(point,n,flip):
        rows=[]
        for i in range(n+1):
            x,y=point(i,0)
            q=.39*sin(.21*x+.09*y)+.35*sin(.134*y-.07*x)+.126*sin(.57*x+.47*y)
            rows.append([(*point(i,d),z) for d,z in (
                (-1.2+.51*q,-.26),(.53+.51*q,.038),(1.6+.81*q,.185),
                (2.74+.62*q,.418),(4.42+.39*q,.813),(6,1.015))])
        for i,m in enumerate(("WetSand","WetSand","TidalSand","Sand","Sand")):
            pts=[pt for row in rows for pt in row[i:i+2]]
            quads=[(j,j+1,j+3,j+2) for j in range(0,2*n,2)]
            a.mesh(m,pts,[q[::-1] if flip else q for q in quads])
    for s in (-1,1):
        cross(lambda i,d:coast(-TIP+2*TIP*i/452,65+s*(65-d)),452,s<0)
        cx,cy=coast(s*TIP,65)
        def cap(i,d):
            angle=radians(s*(TIP+180*i/112))
            return cx+(65-d)*sin(angle),cy+(65-d)*cos(angle)
        cross(cap,112,s<0)
        a.mesh("Sand",[(cx,cy,1.015)]+[(*cap(i,6),1.015) for i in range(113)],
               [(0,i+1,i) if s==1 else (0,i,i+1) for i in range(1,113)])



def island():
    a=Model()
    # The two 65 m end caps touch y=-225. The northern beach reaches
    # y=225 and the east and west beaches reach x=+/-300.
    for s in (-1,1):
        x,y=coast(s*TIP,65)
        for mat,r,z in (("Grass",51,1.018),("Lawn",39,1.024),
                        ("Limestone",34,1.03),("Grass",31,1.034)):
            a.cyl(mat,x,y,(z-.28)/2,r,z+.28,72)
    strand(a)
    # Soft pale coves and a continuous chain of swimming lagoons around the outer shore.
    for mat,lo,hi,z in (("Grass",9,116,1.021),("Lawn",23,109,1.024),
                         ("Limestone",26,40,1.029),("Teak",27,39,1.038),
                         ("Canvas",27.7,28,1.043),("Canvas",38,38.3,1.043),
                         ("Lawn",41,49,1.031),("Limestone",54,67,1.029),
                         ("Graphite",56,65,1.037),("Porcelain",56.48,56.7,1.043),
                         ("Porcelain",64.27,64.5,1.043),("Grass",68,106,1.026),
                         ("Limestone",107,111,1.039),("Sand",112,125,1.028)):
        strip(a,mat,lo,hi,z,n=895 if lo==9 else 164)
    for i in range(-76,77):
        strip(a,"Canvas",60.39,60.58,1.048,i*1.49-.31,i*1.49+.31,1)
    for start,end in ((-112,-35),(35,112)):
        strip(a,"Teak",77,104,1.039,start,end)
        strip(a,"Porcelain",78.5,101.8,1.057,start,end)
        strip(a,"Tile",79.5,101,1.068,start,end)
        strip(a,"Lagoon",80,100.5,1.078,start,end)
        for angle in range(start+6,end-1,11):
            x,y=coast(angle,90)
            a.box("Timber",x,y,1.2,4.15,29,.32,-angle)
            for off in (-1.99,1.99):
                a.box("Canvas",x+off*cos(radians(angle)),y-off*sin(radians(angle)),1.423,.12,28,.19,-angle)
    # A pair of waterfront promenades swing around the two beach clubs.
    for s in (-1,1):
        cx,cy=coast(s*TIP,65)
        for r,w,mat,z in ((31,3,"Limestone",1.049),(28,1,"Grass",1.052)):
            points=[(cx+r*cos(t*pi/36),cy+r*sin(t*pi/36)) for t in range(72)]
            a.border(mat,points,z,.015,w)
    # Connecting footways cross the gardens without interrupting either driving lane.
    for s in (-1,1):
        for t in (39,50,61,72,83,94,105,113):
            x,y=coast(t*s,60)
            a.box("Limestone",x,y,1.042,3.2,105,.02,-t*s)
        for t in range(4,34,7):
            x,y=coast(t*s,96)
            a.box("Sand",x,y,1.036,3.6,38,.015,-t*s)
    return a


def quay():
    a=Model()
    a.deck("Rock",0,79,.351,202,67,1.352,9.8)
    a.deck("Limestone",0,79,1.025,201.6,66.7,.04,9.6)
    a.deck("Timber",0,51.7,.537,201,11.6,1.074,2.3)
    a.deck("Teak",0,51.7,1.091,200.5,11.55,.038,2.3)
    for y in (46.54,47.35,56.05,56.86):
        a.box("Porcelain",0,y,1.117,196,.135,.012)
    for x in range(-98,99):
        a.box("Timber",x,51.7,1.112,.023,10.2,.004)
        if x%7==0:
            a.cyl("Graphite",x,46.42,1.624,.115,1.033,8)
            a.cyl("WarmLamp",x,46.42,2.19,.115,.145,8)
    for s in (-1,1):
        a.deck("Lawn",s*55,91,1.05,79,35,.01,9)
        a.deck("Limestone",s*57,91,1.061,72,29,.019,9)
        a.deck("Lawn",s*35,79,1.083,18,13,.02,5)
        for j in range(6):
            a.cyl("Limestone",s*38,79,1.105+j*.077,5-j*.71,.08,36)
        a.cyl("Lagoon",s*38,79,1.544,1.371,.046,28)
        a.box("Champagne",s*5.1,69,1.065,.13,24,.04)
        for i in range(6):
            a.deck("Grass",s*11,60+i*4.6,1.141,9.4,3.5,.19,1.32)
    return a


def grove():
    """A mixed screen of sea almond and low understory, instanced along paths."""
    a=Model()
    rng=random.Random(97)
    for i in range(6):
        x,y=3.6*(i-2.5),rng.uniform(-.94,.94)
        h=rng.uniform(2.4,5.75)
        a.cyl("Walnut",x,y,h*.5,.184,h,7,.097)
        for j in range(7):
            t=j*2.399+i
            u,v=x+1.45*cos(t),y+1.26*sin(t)
            if j%2:
                a.rod("Walnut",(x,y,.57*h),(u,v,h),.078,5)
            scale=.92+.42*rng.random()
            # A ragged crown with gaps, finer sunlit tips and a shaded core.
            a.bush("Shade" if j<3 else "Leaves",u,v,h*.76+j*.221,1.314*scale,1.083*scale,.758*scale,7)
            for k in range(54):
                f=2.4*k+j
                b=math.acos(rng.uniform(-1,1))
                dx,dy,dz=cos(f)*sin(b),sin(f)*sin(b),cos(b)
                r=rng.uniform(.79,1.083)*scale
                px,py,pz=u+dx*r*1.54,v+dy*r*1.284,h*.76+j*.221+dz*r*.867
                m=rng.choice(("Palm","LeafMid","Frond","LeafLight") if dz>.06 else ("Shade","Leaves","Palm"))
                a.mesh(m,[(px-.354*dy,py+.354*dx,pz-.072),(px+.37*dx,py+.37*dy,pz+.192),
                          (px+.334*dy,py-.334*dx,pz-.052),(px-.225*dx,py-.225*dy,pz-.172)],[(0,1,2),(2,3,0)])
        for j in range(3):
            a.bush(("Shade","Palm","LeafMid")[j],x+j-1,y+1.75*cos(j*2),.53,1.72,1.22,.83,6)
    return a


def retail():
    a=Model()
    a.deck("Porcelain",0,0,2.78,14.9,8.26,5.56,.52)
    a.box("AzureGlass",0,-4.147,2.383,14.12,.21,4.31)
    a.deck("Teak",0,-5.37,.077,14.78,3.86,.154,.36)
    a.deck("Lawn",0,0,5.617,14.46,7.91,.21,.44)
    a.deck("Champagne",0,-.81,4.68,15.37,10.66,.23,.33)
    a.deck("Porcelain",0,-.81,4.93,15.5,10.86,.44,.33)
    for k in range(-4,5):
        a.box("Bronze",k*1.7,-4.29,2.26,.103,.14,4.44)
    for k in range(-2,3):
        a.box("Canvas" if k%2 else "Emerald",k*2.8,-5.29,3.75,2.8,2.24,.13)
        a.box("Canvas" if k%2 else "Emerald",k*2.8,-6.4,3.65,2.8,.05,.27)
    for x in (-5.5,5.5):
        a.cyl("Walnut",x,-5.87,.604,.11,.865)
        a.cyl("Porcelain",x,-5.87,1.03,.704,.07)
        a.bush("Palm",x,-2.12,6.1,1.6,1.38,.93)
    return a


def solar_rack():
    a=Model()
    for x in (-7,0,7):
        a.box("Graphite",x,0,1.09,.252,3.14,2.18)
    a.panels(0,0,2.12,18,5.64,10,4)
    return a


def storage():
    a=Model()
    for x in (-7,-2.33,2.33,7):
        a.deck("Porcelain",x,0,1.73,4.16,6.54,3.46,.27)
        a.deck("Navy",x,0,3.49,4.23,6.53,.18,.24)
        for j in range(5):
            a.box("Alloy",x,-3.29,1.034+j*.34,3.11,.13,.113)
        a.box("Signal",x,-3.33,2.88,2.53,.143,.16)
    return a


def fishing_deck():
    a=Model()
    a.deck("Timber",0,0,.808,14.3,17.11,.351,.91)
    a.deck("Teak",0,0,1.009,14.26,17,.069,.87)
    for x in (-6.38,6.38):
        for y in (-7.6,0,7.6):
            a.cyl("Walnut",x,y,.36,.266,1.83,8)
            a.cyl("Champagne",x,y,1.303,.265,.13,8)
    for i in range(18):
        a.box("Timber",0,-7.64+i*.875,1.046,14.16,.037,.006)
    # A side cabana opens right onto the private infinity pool.
    for x in (4.57,6.78):
        for y in (-5.2,1.4):
            a.box("Walnut",x,y,2.53,.14,.14,3.)
    for i in range(15):
        a.box("Canvas",5.63,-5.4+i*.51,4.08,2.94,.217,.135)
    a.lounger(5.66,-3.5,1.06)
    a.lounger(5.66,-1.3,1.06)
    return a


def walkway(width,length):
    a=Model()
    a.box("Walnut",0,0,.71,width,length,.51)
    a.box("Teak",0,0,1.017,width+.09,length,.104)
    for j in range(int(length)):
        a.box("Timber",0,j-length/2+.5,1.071,width,.03,.005)
    for s in (-1,1):
        for j in range(1,int(length),8):
            a.cyl("Navy",s*width*.47,j-length/2,.729,.129,2.01,8)
            a.cyl("WarmLamp",s*width*.47,j-length/2,1.81,.118,.163,8)
    return a


def scaled(model,x,y=None,z=None):
    y,z=y or x,z or x
    for verts,_ in model.data.values():
        for i in range(0,len(verts),3):
            verts[i]*=x
            verts[i+1]*=y
            verts[i+2]*=z
    return model


def guard():
    a=scaled(patrol_vehicle(),.81,.91,1.)
    a.data["Navy"],a.data["Porcelain"]=a.data["Porcelain"],a.data["Navy"]
    a.cyl("AzureGlass",0,0,2.467,.245,.366)
    a.cyl("Signal",0,0,2.66,.189,.045)
    return a


def wake_yacht():
    a=Model()
    for side in (-1,1):
        for i in range(3):
            pts=[]
            for j in range(21):
                k=j/20
                x=side*(3.8+9*k+1.08*i+.337*sin(j*.76))
                pts.extend([(x,14+24*k,.042),(x+side*(.53+.21*sin(j)),14+24*k,.056)])
            a.mesh("Foam",pts,[(k,k+1,k+3,k+2) for k in range(0,40,2)])
    return a


def daybed():
    a=Model()
    a.deck("Timber",0,0,.159,2.64,2.34,.303,.048)
    cushion(a,"Parchment",0,-.032,.422,2.55,2.22,.275)
    for side in (-1,1):
        for back in (-1,1):
            a.box("Walnut",side*1.37,back*1.19,1.243,.115,.115,2.486)
            a.box("Champagne",side*1.37,back*1.19,.131,.121,.121,.238)
        a.box("Teak",1.37*side,0,2.387,.13,2.56,.15)
        drape(a,1.264*side,-.818,2.371,.576,90,True)
        drape(a,1.264*side,.856,2.371,.615,90,True)
        a.box("Timber",0,1.193*side,2.436,2.89,.121,.169)
        pillow(a,"Ivory",side*.606,.823,.819,.953,.53,.211,0,.316)
        pillow(a,"SeaSilk",side*.829,.569,.71,.49,.374,.172,side*14,.215)
    for j in range(20):
        a.box("Teak",-1.30+j*.137,0,2.507,.112,2.477,.046)
    coverlet(a,0,-.632,.58,.347,2.479,"Dune",True,-90)
    return a


def tide_club():
    a=Model()
    a.deck("Walnut",0,0,-.273,34.16,15.16,.53,.38)
    a.deck("Teak",0,0,-.012,34,15,.093,.34)
    a.box("Teak",0,12,-.05,3.03,9.23,.133)
    for i in range(59):
        a.box("Timber",0,7.51+.153*i,.018,3.036,.006,.005)
    for i in range(34):
        for side in (-1,1):
            a.box("Timber",side*(14.141+.083*i),0,.036,.006,14.887,.004)
    for x in (-1.42,1.42):
        a.box("Timber",x,11.74,.68,.082,8.62,.108)
        for j in range(5):
            a.cyl("Walnut",x,7.67+1.98*j,.06,.067,1.35)
    for side in (-1,1):
        for j in range(13):
            a.cyl("Walnut",j*2.67-16,side*7,-.61,.122,1.5,8)
    a.deck("Porcelain",0,0,.049,27.94,6.96,.119,1.96)
    a.deck("Tile",0,0,.11,27.55,6.65,.016,1.86)
    a.deck("Lagoon",0,0,.127,27.46,6.54,.018,1.81)
    for side in (-1,1):
        for i in range(8):
            x=(i-3.5)*3.48
            y=side*(3.52 if i not in (0,7) else 4.04)
            a.deck("Timber",x,y,.179,2.033,1.953,.114,.08)
            for u in (-.482,.482):
                a.deck("Porcelain",x+u,y,.308,.907,1.901,.186,.089)
                a.deck("Canvas",x+u,y+.696*side,.449,.81,.437,.131,.093)
            a.box("Teak",x+1.216,y,.486,.434,.699,.078)
            a.box("Walnut",x+1.216,y,.263,.072,.61,.414)
        for i in range(8):
            x=4.19*(i-3.5)
            a.deck("Walnut",x,side*7.562,.092,3.28,.136,.11,.025)
            if side<0:
                for j in range(19):
                    xx=x-1.53+.17*j
                    a.rod("Canvas",(xx,-7.534,.055),(xx,-9.488,.082),.014,4)
                for j in range(13):
                    a.box("Canvas",x,-7.552-.161*j,.072,3.058,.021,.018)
                for u in (-1.566,1.566):
                    a.box("Walnut",x+u,-8.52,.057,.103,2.036,.138)
                a.box("Walnut",x,-9.513,.057,3.223,.134,.138)
        for i in range(9):
            x=4.17*(i-4)
            a.cyl("Porcelain",x,side*6.096,.298,.48,.53,14,.55)
            a.bush("LeafMid",x,side*6.096,.59,.543,.545,.225)
    return a



def pool_club():
    a = Model()
    a.deck("Teak", 0,0,.08,30.86,8.4,.149,3.77)
    a.deck("Porcelain", -2,0,.178,21.45,7.5,.22,3.7)
    a.deck("Tile", -2,0,.3,20.84,6.9,.138,3.43)
    a.deck("Lagoon", -2,0,.384,20.59,6.72,.081,3.34)
    for i in range(6):
        a.lounger(-9+i*2.61,2.37,.4)
    for i in range(3):
        a.shade(-7.8+i*5.22,2.32,.39,1.22)
    for x in (9.55,11,12.45):
        a.lounger(x,-1,.17)
        a.shade(x, .1,.14,.781)
    return a


# Coordinates below are local to the finished floor. Shared with the browser.
ROOMS = {
    "Atrium": dict(parent="/World/Hotel_Tower/Storey_01_Lobby", xyz=[*HOTEL_XY,1.565],
                   entrance=-4.35, door=1.65, bounds=[-13.83,13.83,-4.03,5.22],
                   height=6.642,start=[-3.75,.53],yaw=pi/2,pitch=.144,
                   blocks=[[-.3,8.56,3.654,5.9],[.86,5.56,1.235,3.28],[.86,5.56,-2.04,-.16],
                           [2.42,4.43,-.38,1.55],[7.17,9.17,-.51,1.56],[9.6,10.55,-.36,1.49],
                           [-13.83,-5.41,1.84,4.32],[-12,-6.27,-2.27,.78],
                           [-3.74,-2.91,-4.3,-3.29],[-6.5,-5.12,3.26,5.7],[.71,6.51,-4.23,-2.49],
                           [-2.39,-1.49,-4.26,-3.37],[8.64,9.49,-4.26,-3.34],[12.42,13.22,-4.26,-3.34],[9.92,13.84,4.39,5.82]]),
    "Retreat": dict(parent="/World/Beachfront_Villas/Villa_03", xyz=[*FLAG_XY,1.497],
                    entrance=-1.52, door=1.26, height=2.49, bounds=[-3.24,4.89,-2.551,5.22],
                    start=[1.83,1.78], yaw=-2.334, pitch=-.222,
                    blocks=[[-3.62,.13,1.93,2.55],[2.05,3.65,1.93,2.55],
                            [-3.7,-2.19,-1.18,1.85],[-2.12,-1.04,-.94,1.29],
                            [2.88,3.7,-1.28,.858],[1.89,3.48,-1.31,-.23],
                            [3.24,5.2,-6,.94],[3.24,5.2,1.73,5.65],
                            [-4,-1.018,-1.74,-1.146],[1.018,4,-1.74,-1.146],
                            [-4,2.031,-6.4,-2.411],[1.734,3.74,-5.79,-2.682],
                            [-2.06,.51,2.92,5.76],[-2.86,-1.74,4.32,5.67],
                            [.44,1.38,4.32,5.67],[2.56,3.55,2.41,5.73]])
}

MATS.update({
    "ClearPane": ("a0dbe0",.06,.04,0), "Calacatta": ("f3e8d5",.22,.08,0),
    "Vein": ("c3b598",.42,.09,0), "Malachite": ("125548",.19,.15,0),
    "SatinGold": ("e7bf73",.26,.69,0), "Leather": ("b06e48",.57,.08,0),
    "Velvet": ("146055",.78,0,0), "Ivory": ("fff1d9",.89,0,0),
    "Bolster": ("d49c65",.77,0,0), "Oak": ("9c6545",.54,0,0),
    "DarkOak": ("533727",.58,.03,0), "Linen": ("dbc9ab",.88,0,0),
    "SeaSilk": ("72a597",.73,0,0), "Brass": ("b07d3c",.3,.54,0),
    "Opal": ("ffe0ae",.19,.01,1.15), "Cove": ("ffbd66",.26,.1,1.55),
    "PanelLED": ("5af7cd",.19,.07,.8), "Pearl": ("fffbef",.26,.06,0),
    "BotGlass": ("102232",.1,.27,0), "BotSignal": ("41ffd3",.12,.06,1.4),
    "Weave": ("c9af8c",.98,0,0), "Umber": ("725440",.53,.05,0),
})


def circle_band(a, m, x, y, z, r, w=.025, h=.018, n=56):
    pts = [(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n)) for i in range(n)]
    a.border(m,pts,z,h,w)


def seam(a,points,m="Welt",thick=.0043):
    """A rounded piping cord following the upholstered perimeter."""
    rings=[]
    for j,p in enumerate(points):
        prev,nxt=points[j-1],points[(j+1)%len(points)]
        angle=atan2(nxt[1]-prev[1],nxt[0]-prev[0])-pi*.5
        rings.append([(p[0]+thick*cos(q*pi*.5)*cos(angle),p[1]+thick*cos(q*pi*.5)*sin(angle),
                       p[2]+thick*sin(q*pi*.5)) for q in range(4)])
    a.loft(m,rings+[rings[0]],False)


def cushion(a, m, x, y, z, w, d, h, yaw=0):
    # Variable-radius padding with a rolled, stitched edge.
    m={"Pearl":"Sheets","Ivory":"Parchment","Linen":"Biscuit"}.get(m,m)
    ring=[]
    for t,r in ((-.5,.775),(-.472,.882),(-.413,.963),(-.29,.99),(-.04,1.),(.228,.996),
                (.368,.977),(.434,.932),(.481,.844),(.496,.741),(.5,.543)):
        row=[]
        for j,(u,v) in enumerate(rounded(x,y,w*r,d*r,min(w,d)*r*.215,4,yaw)):
            flex=sin(3.74*j+4.8*x+5.89*y)*.0048*min(1,h/.21)
            row.append((u+flex*.45,v-flex*.68,z+h*t+flex*(t+.51)))
        ring.append(row)
    a.loft(m,ring)
    if min(w,d)>.32 and h>.095:
        seam(a,ring[6],m,.0041)


def pillow(a,m,x,y,z,w,h,depth,yaw=0,lean=.198):
    # An inflated fabric envelope, stitched around its outer edge. Small radial
    # gathers at the corners die away as the face billows towards the viewer.
    nx,nz=16,13
    verts,faces=[],[]
    def point(i,j,side):
        u=2*i/nx-1
        v=2*j/nz-1
        q=max(0.,(1-u*u)*(1-v*v))
        t=sin(u*33.+v*3.6+sin(y*7.)*2)+.6*sin(u*62.-v*3.+x)
        r=sin(v*23.+u*2.6+x*7)+.6*sin(v*48.+u*2.)
        pinches=(v**8*t+u**8*r)*.014
        ux=u*w*.5*(.93+.07*v*v)
        vz=v*h*.5*(.938+.062*u*u)+.012*sin(u*4.6+y*7.5)*v**4
        f=side*(.012+depth*.5*q**.366+pinches*q**.18)+vz*lean
        dx,dy=rotate(ux,f,yaw)
        return x+dx,y+dy,z+vz
    ring=(nx+1)*(nz+1)
    for s in (-1,1):
        for j in range(nz+1):
            for i in range(nx+1):
                k=len(verts)
                verts.append(point(i,j,s))
                if j and i:
                    indices=(k-nx-2,k-nx-1,k,k-1)
                    faces.append(indices if s==-1 else indices[::-1])
    perimeter=list(range(nx+1))+[j*(nx+1)+nx for j in range(1,nz+1)]
    perimeter+=list(range(ring-2,ring-2-nx,-1))+[j*(nx+1) for j in range(nz-1,0,-1)]
    for i,j in zip(perimeter,perimeter[1:]+perimeter[:1]):
        faces.append((i,i+ring,j+ring,j))
    a.mesh(m,verts,faces)


def coverlet(a,x,y,z,length,width,material,throw=False,angle=0,trim="Wine",density=1):
    # Drape the linen in one piece over the top, sides and foot of the bed.
    # The same mesh is visible from the balcony as from the bedroom.
    nx,ny=31*density,41*density
    vertices,faces=[],[]
    def roll(u,r):
        over=max(0,abs(u)-r)
        if not over:return u,0
        a=min(pi/2,over/.088)
        return math.copysign(r+.088*sin(a),u),.088*(1-cos(a))+max(0,over-.088*pi*.5)
    for i in range(nx+1):
        r=i/nx
        u=-length*.5+r*(length+(.251 if not throw else 0))
        for j in range(ny+1):
            v=(j/ny-.5)*(width+.59)
            xx,d1=roll(u,length*.5-.052) if not throw and u>0 else (u,0)
            yy,d2=roll(v,width*.5-.059)
            phase=sin(9*u+1.86*sin(v*7.64))+.51*sin(17*v+2.2*cos(u*5.79))+.37*sin(28*u-4*v)
            ripple=sin(36*u+2.05*sin(4.78*v))*.018+sin(51*u+v*.7)*.006
            yy+=min(1.,d2*7.2)*(ripple+.012*math.copysign(1.,v))
            xx+=min(1.,d1*9.)*(.014*sin(19*v)+.008*sin(38*v))
            zz=z-math.hypot(d1,d2)+.009*phase+.009*sin(6.4*u+v*2.4)+.034*math.exp(-((r-.096)/.07)**2)
            dx,dy=rotate(xx,yy,angle)
            k=len(vertices)
            vertices.append((x+dx,y+dy,zz))
            if i and j:faces.append((k-ny-2,k-1,k,k-ny-1))
    if material=="Plaid":
        # Yarn colours share the same draped surface at seams.
        weave=["PlaidMist","PlaidOat","PlaidIvory","PlaidOat","PlaidStone","PlaidMist"]
        groups={}
        for i,face in enumerate(faces):
            u,v=divmod(i,ny)
            u,v=u//density,v//density
            colour=(0,3,1,4)[2*((u//9)%2)+(v//4)%2]
            if u%9==2 or v%8==0:colour=2
            if v%8==2 and u%9!=2:colour=5
            groups.setdefault(weave[colour],[]).append(face)
        for mat,group in groups.items():
            ids=sorted({i for row in group for i in row});indices={k:v for v,k in enumerate(ids)}
            a.mesh(mat,[vertices[i] for i in ids],[[indices[i] for i in row] for row in group])
    else:a.mesh(material,vertices,faces)
    if not throw:
        # A matching border follows the creases down both sides.
        for t in range(nx-8*density,nx-4*density):
            band=trim if t<nx-5*density else "Sheets"
            strip=[]
            for row in (t,t+1):
                for j in range(ny+1):
                    px,py,pz=vertices[row*(ny+1)+j]
                    strip.append((px,py+.004*(2*j/ny-1),pz+.004))
            a.mesh(band,strip,[(k,k+ny+1,k+ny+2,k+1)for k in range(ny)])


def sofa(a, x, y, yaw, length=2.8, m="Ivory"):
    def local(u,v):
        dx,dy=rotate(u,v,yaw)
        return x+dx,y+dy
    m="Parchment" if m=="Ivory" else m
    a.deck("DarkOak",x,y,.105,length-.123,.812,.097,.081,yaw)
    a.deck("Brass",x,y,.147,length-.149,.824,.017,.076,yaw)
    cushion(a,m,x,y,.258,length,.95,.248,yaw)
    cushion(a,m,*local(0,.386),.588,length-.04,.224,.628,yaw)
    count=3 if length>2 else 1
    for j in range(count):
        u=(length-.35)*((j+.5)/count-.5)
        cushion(a,m,*local(u,-.08),.453,(length-.34)/count-.009,.764,.214,yaw)
        pillow(a,m,*local(u,.191),.755,(length-.382)/count+.021,.555,.211,yaw,.248)
    for s in (-1,1):
        cushion(a,m,*local(s*(length-.197)/2,-.05),.52,.198,.886,.436,yaw)
        if count>1:
            pillow(a,"Dune" if s==1 else "Biscuit",*local(s*(length-.854)/2,-.036),
                   .737,.456,.489,.159,yaw-s*21,.344)
    if count==1:
        pillow(a,"Biscuit",*local(0,.018),.699,.483,.414,.152,yaw-11,.296)


def floral(a,x,y,z,scale=1.):
    # Small cut orchids in a fluted champagne glass bud vase.
    s=scale
    a.loft("Brass",[[(x+s*r*cos(j*pi/12),y+s*r*sin(j*pi/12),z+s*h)for j in range(24)]
                   for h,r in ((0,.088),(.018,.094),(.086,.089),(.15,.061),(.17,.052),(.184,.056))])
    for i in range(10):
        ang=i*2.4
        px,py=x+.126*s*cos(ang),y+.126*s*sin(ang)
        pz=z+s*(.354+.066*sin(i*3.2)+.035*cos(i*.84))
        a.rod("Stem",(x,y,z+.094*s),(px,py,pz),.0033*s,4)
        lx,ly=.147*s*cos(ang+1.8),.147*s*sin(ang+1.8)
        a.mesh("Stem",[(x,y,z+.14*s),(x+lx*.72-ly*.19,y+ly*.72+lx*.19,z+.24*s),
                 (x+lx,y+ly,z+.29*s),(x+lx*.68+ly*.23,y+ly*.68-lx*.23,z+.211*s)],
                 [(0,1,2),(0,2,3)])
        for k in range(5):
            t=ang+k*2*pi/5
            ring=[]
            for u,v,q in ((0,0,0),(.6,-.31,.22),(1,-.18,.57),(1.05,.22,.62),(.59,.32,.18),(.57,0,.58)):
                dx,dy=rotate(.053*s*u,.053*s*v,degrees(t))
                ring.append((px+dx,py+dy,pz+.053*s*q-.67*dx*cos(ang)-.65*dy*sin(ang)))
            a.mesh(("OrchidBlush","OrchidRose","Milk","OrchidRose","Magenta")[i%5],ring,
                   [(j,(j+1)%5,5) for j in range(5)])
        a.bush("LampShell",px,py,pz+.011*s,.009*s,.009*s,.012*s,5)


def table(a,x,y,r=.62):
    a.cyl("Brass",x,y,.21,r*.57,.36,24,r*.43)
    a.cyl("DarkOak",x,y,.052,r*.68,.045,24)
    a.cyl("SatinGold",x,y,.403,r,.061,32)
    a.cyl("Calacatta",x,y,.445,r-.014,.042,32)
    floral(a,x-.1,y+.092,.467,.84)
    for j,mat in enumerate(("Emerald","Linen","Leather")):
        a.box(mat,x+.146,y-.137,.48+j*.031,.19,.138,.03,8+j*6)


def planter(a,x,y,s=1):
    for z,r,d,top,mat in ((.063,.342,.126,.342,"Brass"),(.382,.327,.537,.451,"Calacatta"),
                          (.644,.462,.051,.46,"SatinGold"),(.668,.406,.012,.407,"DarkOak")):
        a.cyl(mat,x,y,z*s,r*s,d*s,20,top*s)
    for j in range(16):
        a0=j*2.4
        vx,vy=cos(a0),sin(a0)
        width=s*(.095+.046*sin(j*.8))
        length=s*(1.04-j*.035)
        tall=s*(1.1+j*.088)
        def pt(t,u=0):
            r=t*length
            return x+vx*r-vy*u,y+vy*r+vx*u,.65*s+tall*(1.6*t-.76*t*t)-abs(u)*.44
        a.rod("Leaves",pt(0),pt(.38),s*.017,5)
        leaves=[]
        faces=[]
        for k in range(6):
            t=.28+k*.144
            w=width*sin((t-.28)/.72*pi)+.001
            leaves += [pt(t,-w),pt(t),pt(t,w)]
            if k:
                b=3*(k-1)
                faces.extend([(b,b+3,b+4,b+1),(b+1,b+4,b+5,b+2)])
        a.mesh(("Leaves","Palm","Frond","Shade")[j%4],leaves,faces)


def marble_floor(a,w,d,mid,tile):
    a.box("Calacatta",0,mid,-.035,w,d,.07)
    for axis in (0,1):
        n=int((w if axis==0 else d)/tile/2)
        for k in range(-n,n+1):
            a.box("Vein", k*tile if not axis else 0, mid+(k*tile if axis else 0),
                  .0008, w if axis else .008,.008 if axis else d,.001)


def pendant(a,x,y,top,base,r=.12):
    a.cyl("Brass",x,y,(top+base)/2,.011,top-base,6)
    a.cyl("SatinGold",x,y,base+r*.85,r*.44,r*.65,10)
    a.bush("Opal",x,y,base,r,r,r*1.16,10)


def sliding_leaf(width,height):
    a=Model()
    a.box("ClearPane",0,0,height/2,width,.024,height)
    for s in (-1,1):
        a.box("Brass",s*width*.5,0,height/2,.044,.072,height)
        a.box("SatinGold",0,0,height/2+s*(height/2-.046),width,.074,.082)
    a.box("SatinGold",0,-.019,1.025,width,.018,.016)
    return a


def entrance(a,room,half):
    r=ROOMS[room]
    y,h,gap=r["entrance"],r["height"],r["door"]
    panels=6 if room=="Atrium" else 1
    size=(half-gap)/panels
    for s in (-1,1):
        for k in range(panels):
            x=s*(gap+size*(k+.5))
            a.box("ClearPane" if room=="Atrium" else "SmartGlass",x,y,h/2,size,.03,h)
            a.box("Brass",x+s*size*.5,y,h/2,.057,.107,h)
        a.box("SatinGold",s*gap,y,h/2,.085,.13,h)
        a.box("Brass",0,y,h/2+s*(h*.5-.045),2*half,.128,.085)
    a.box("Brass",0,y-.055,h-.074,2*gap+.15,.152,.139)
    a.box("Cove",0,y-.138,h-.071,2*gap,.02,.022)


def gold_sign(a,x,y,z,scale=.58):
    # Extruded strokes keep the wordmark readable without external fonts.
    strokes={
        "A":[[(0,0),(.37,1),(.74,0)],[(.15,.4),(.59,.4)]],
        "Q":[[(.37,0),(.12,.1),(0,.36),(0,.65),(.12,.89),(.37,1),(.62,.89),(.74,.65),(.74,.36),(.62,.1),(.37,0)],[(.46,.26),(.82,-.11)]],
        "U":[[(0,1),(0,.28),(.08,.1),(.36,0),(.62,.1),(.71,.28),(.71,1)]],
        "F":[[(0,0),(0,1),(.66,1)],[(0,.54),(.53,.54)]],
        "I":[[(.27,0),(.27,1)]],
        "N":[[(0,0),(0,1),(.72,0),(.72,1)]]}
    for k,c in enumerate("AQUAFIN"):
        for line in strokes[c]:
            points=[(x+(k-3.35+u)*scale,y,z+t*scale) for u,t in line]
            for p,q in zip(points,points[1:]):
                a.rod("SatinGold",p,q,.018,8)
    for j in range(2):
        pts=[(x+.065*(i-13),y,z+scale+.23+j*.108+.066*sin(i*.24)) for i in range(27)]
        for p,q in zip(pts,pts[1:]):
            a.rod("SatinGold",p,q,.018,6)


def lobby_shell():
    a=Model()
    a.deck("Limestone",0,1.02,.19,32.48,12.41,.38,3.34)
    a.deck("Champagne",0,1.02,.396,32.25,12.23,.039,3.31)
    for i in range(3):
        a.box("Calacatta",0,-5.39-i*.36,.194-i*.07,4.92,.38,.384-i*.14)
        a.box("Cove",0,-5.582-i*.36,.299-i*.14,4.76,.019,.029)
    # The porte-cochere shades the sliding doors without blocking the drive.
    a.deck("Porcelain",0,-5.15,3.98,8.24,3.46,.23,.53)
    a.deck("SatinGold",0,-5.15,3.83,8.25,3.44,.079,.51)
    for s in (-1,1):
        a.cyl("Brass",s*3.52,-6.24,2.08,.118,3.46,16)
    return a


# Detail library for the arrival hall, ocean lounge, guest floor and spa.
MATS.update({
    "Biscuit": ("e2d0bc",.81,0,0), "Dune": ("aa8f78",.85,0,0),
    "Cognac": ("cb7744",.58,.01,0), "Seafoam": ("517f79",.77,0,0),
    "Blackwood": ("352d2a",.39,.21,0), "Espresso": ("201e1b",.29,.19,0),
    "WalnutSilk": ("93684a",.46,.06,0), "Parquet": ("b58e6c",.57,.01,0),
    "Deco": ("6b4633",.55,.07,0), "Suede": ("c7ab90",.94,0,0),
    "BronzedMirror": ("b5ab8e",.078,.87,0), "Mirror": ("b5cbcd",.044,.93,0),
    "Alabaster": ("ffe1ab",.32,.02,.8), "Amber": ("ffbb6a",.21,.08,.82),
    "Towel": ("fffdfa",.93,0,0), "BathStone": ("f2f3f3",.24,.05,0),
    "Wine": ("9b4735",.85,0,0), "Orchid": ("b0306f",.78,0,0),
    "SeaBed": ("1c6e89",.91,0,.22), "DeepBlue": ("008ac5",.68,0,.861),
    "Reef": ("368d92",.78,.03,.24), "SilverFish": ("97cbcf",.24,.2,.22),
    "RayBlue": ("42718a",.511,.04,.283), "RayWhite": ("d8eaeb",.45,0,.32),
    "Fin": ("dfc257",.35,.02,.46), "GoldVein": ("bda16d",.51,.18,0),
    "SmartGlass": ("9ecfcf",.07,.02,0), "SmartDigit": ("5af7cd",.17,.06,.8),
    "Enamel": ("fbf7ef",.162,.09,0), "Curtain": ("c6b098",.89,0,0),
    "Olive": ("5d773b",.81,0,0), "OliveLight": ("98a854",.78,0,0),
})
ROOMS.update({
    "Yacht":dict(parent="/World/"+MARINA+"/"+BOARDING,xyz=BERTH,offset=0.,
                 decks=GRAND_DECKS,compact=YACHT_DECKS,stairs=STAIRS,levels=DECK_Z,**YACHT_DECKS[0]),
    "Ocean":dict(parent="/World/Hotel_Tower/Storey_11",xyz=[*HOTEL_XY,32.875],offset=.18,
        start=[-7.25,5.60],yaw=-3.016,pitch=-.246, bounds=[-11.37,-.09,-2.56,6.42],
        blocks=[[-7.46,-3.48,-.85,.69],[-6.18,-4.47,1.01,2.73],[-4.41,-2.93,1.14,3.57],
                [-7.29,-5.91,.79,2.86],[-7.08,-3.67,3.14,4.62],[-10.92,-7.79,1.21,5.62],
                [-2.35,-.04,-2.45,-.69],[-11.83,-10.83,-.66,1.02]]),
    "Guest":dict(parent="/World/Beachfront_Villas/Villa_03",xyz=[FLAG_XY[0],FLAG_XY[1]+3.48,4.425],offset=3.373,
        start=[2.573,2.157],yaw=-2.209,pitch=-.176,bounds=[-3.214,4.89,-2.94,5.135],
        bath=dict(start=[1.31,4.53],yaw=-1.647,pitch=-.232),
        blocks=[[-3.64,-.472,-1.12,.393],[-3.64,-.472,.948,2.46],[-3.46,-2.73,.31,.96],
                [1.538,3.34,-.785,.909],[-3.66,.59,2.755,3.31],[1.49,3.61,2.755,3.31],
                [-3.7,-1.82,3.25,5.68],[-2.2,.22,3.02,4.042],[2.094,3.61,3.16,5.67],
                [-1.12,-.135,4.681,5.5],[-3.71,.218,-1.706,-1.101],[1.624,3.6,-1.706,-1.225],
                [-3.51,-.091,-3.14,-1.675],
                [3.24,5.2,-5.15,-2.54],[3.24,5.2,-1.75,5.56]]),
    "Spa":dict(parent="/World/Hotel_Tower/Aquarium_Spa",xyz=[*HOTEL_XY,-4.2],offset=0.,
        start=[.612,1.819],yaw=3.057,pitch=-.159,bounds=[-4.43,2.76,-1.78,3.61],
        blocks=[[-1.469,2.882,-1.98,.389],[-2.67,-1.42,-2.52,1.05],[-5.07,-3.21,-1.99,.61],
                [-5,-2.785,2.23,4.06],[-2.374,.049,2.904,4.09],[-.45,3,2.585,4.3]])
})

def sight_line(room,a,b):
    # Conservative visibility test for a point inside the padded floor plan.
    for x1,x2,y1,y2 in room["blocks"]:
        lo,hi=0.,1.
        for p,q,u,v in ((a[0],b[0],x1,x2),(a[1],b[1],y1,y2)):
            if p==q:
                if not u<p<v:
                    hi=-1
                    break
            else:
                i,j=(u-p)/(q-p),(v-p)/(q-p)
                lo,hi=max(lo,min(i,j)),min(hi,max(i,j))
        if hi-lo>1e-7:
            return False
    return True


def walk_graph(cfg,landing):
    """Precompute shortest clear paths to the lift on both floors."""
    import heapq
    x0,x1,y0,y1=cfg["bounds"]
    nodes=[landing]
    for l,h,b,t in cfg["blocks"]:
        for x in (l-.032,h+.032):
            for y in (b-.032,t+.032):
                if x0<x<x1 and y0<y<y1 and sight_line(cfg,(x,y),(x,y)):
                    nodes.append([round(x,4),round(y,4)])
    best={0:0}
    pending=[(0,0,-1)]
    links=[]
    while pending:
        cost,i,parent=heapq.heappop(pending)
        if cost!=best[i]:
            continue
        idx=len(links)
        links.append([*nodes[i],parent,round(cost,5)])
        for j,b in enumerate(nodes):
            total=cost+math.dist(nodes[i],b)
            if total<best.get(j,1e6) and sight_line(cfg,nodes[i],b):
                best[j]=total
                heapq.heappush(pending,(total,j,idx))
    return links


for _key,_y in (("Guest",-2.15),("Retreat",1.33)):
    ROOMS[_key]["liftPath"]=walk_graph(ROOMS[_key],[3.11,_y])


def ride_plan(name,x,y,yaw,pitch):
    # Local x, y, yaw, pitch, cabin height, ground and upper doors, seconds.
    cfg=ROOMS[name]
    up=name=="Retreat"
    base=0 if up else 2.928
    y0=1.33 if up else -2.15
    paths=cfg["liftPath"]
    if x<=3.48:
        options=[(math.dist((x,y),node[:2])+node[3],i) for i,node in enumerate(paths)
                 if sight_line(cfg,(x,y),node)]
        if not options:
            return []
        i=min(options)[1]
    else:
        i=-1
    frames=[[x,y,yaw,pitch,base,int(up),int(not up),0]]
    def add(u,v,angle,tilt,z,l,h,dt):
        heading=frames[-1][2]
        frames.append([u,v,heading+(angle-heading+pi)%(2*pi)-pi,tilt,z,l,h,dt])
    while i>=0:
        u,v,i,_=paths[i]
        angle=atan2(u-x,v-y)
        d=math.hypot(x-u,y-v)
        if d>.06:
            add(u,v,angle,-.095,base,int(up),int(not up),max(.3,d/2.4))
        x,y=u,v
    add(4.421,y0,pi/2,-.085,base,int(up),int(not up),.858)
    add(4.421,y0,-pi/2,-.05,base,int(up),int(not up),.931)
    add(4.421,y0,-pi/2,-.05,base,0,0,.49)
    add(4.421,y0,-pi/2,-.05,2.928-base,0,0,1.92)
    add(4.421,y0,-pi/2,-.05,2.928-base,int(not up),int(up),.51)
    add(2.59,y0,-1.522,.035,2.928-base,int(not up),int(up),.89)
    add(2.49,y0+.069,-.976 if up else -1.842,-.125,
        2.928-base,int(not up),int(up),.491)
    return frames




def arch(a,x,y,base,width,height,material="Brass",edge=.073,depth=.078,fill=None):
    """A segmental arch on a wall facing the hall's longitudinal axis."""
    r=width*.5
    foot=base+height-r
    for s in (-1,1):
        a.box(material,x,y+s*r,(base+foot)/2,depth,edge,foot-base)
    pts=[(x,y+r*cos(i*pi/24),foot+r*sin(i*pi/24)) for i in range(25)]
    for p,q in zip(pts,pts[1:]):
        a.rod(material,p,q,edge*.54,6)
    if fill:
        a.mesh(fill,[(x,y-r,base),(x,y+r,base)]+pts,[list(range(27))])


def relief(a,x,y,z,w,h,mat,outline,thickness=.038):
    """Rounded wall niches in the north wall."""
    r=w/2
    top=z+h-r
    points=[(x-r,y,z),(x+r,y,z)]+[(x+r*cos(k*pi/20),y,top+r*sin(k*pi/20)) for k in range(21)]
    a.mesh(mat,points,[list(range(len(points)))])
    for p,q in zip(points,points[1:]+points[:1]):
        a.rod(outline,p,q,thickness,6)


def urn(a,x,y,z,h=.46,m="Ivory"):
    a.loft(m,[[(x+cos(i*pi/8)*r*h,y+sin(i*pi/8)*r*h,z+t*h)
               for i in range(16)] for t,r in ((0,.16),(.09,.21),(.41,.275),(.65,.23),(.81,.11),(.97,.107),(1,.13))])
    a.cyl("DarkOak",x,y,z+h,.092*h,.006,10)


def armchair(a,x,y,angle,m,s=1.):
    a.cyl("Espresso",x,y,.092,.476*s,.142,24)
    a.cyl(m,x,y,.308,.524*s,.352,32,.546*s)
    a.cyl(m,x,y,.491,.48*s,.084,28,.46*s)
    # Swept, padded back with a rolled perimeter and a thin contrasting welt.
    rings=[]
    for j in range(37):
        t=radians(angle-12+j*204/36)
        ht=.174+.397*(sin(j*pi/36)**.71)
        ring=[]
        for r,h in ((.395,0),(.543,0),(.568,.6),(.554,.917),(.513,1),(.461,1),(.41,.917),(.39,.61)):
            ring.append((x+r*s*cos(t),y+r*s*sin(t),.418+ht*h))
        rings.append(ring)
    a.loft(m,rings)
    for p,q in zip(rings,rings[1:]):
        a.rod(m,p[4],q[4],.009,5)


def olive(a,x,y):
    rng=random.Random(612)
    a.cyl("Calacatta",x,y,.57,.512,1.13,28,.737)
    a.cyl("Brass",x,y,.084,.545,.048,28)
    a.cyl("Umber",x,y,1.143,.697,.024,24)
    a.rod("DarkOak",(x,y,1.09),(x-.165,y+.068,2.58),.114,10)
    for j in range(26):
        t=2.4*j
        rad=rng.uniform(.89,1.6)*(1-j*.022)
        z=2.34+j*.102
        b=(x+cos(t)*rad,y+sin(t)*rad,z)
        c=(x+cos(t)*rad*.46,y+sin(t)*rad*.46,z-.55)
        a.rod("DarkOak",(x-.12,y+.036,min(2.37,z-.73)),c,.043,5)
        a.rod("Walnut",c,b,.024,5)
        for i in range(7):
            p=(b[0]+rng.uniform(-.36,.36),b[1]+rng.uniform(-.38,.38),z+rng.uniform(-.16,.52))
            a.rod("DarkOak",b,p,.011,4)
            # Branchlets are visible through individual olive leaves.
            for k in range(47):
                u,v=rng.random()*2*pi,rng.uniform(-1,1)
                nx,ny=cos(u),sin(u)
                r=.24*sqrt(max(.001,1-v*v))
                qx,qy,qz=p[0]+r*nx,p[1]+r*ny,p[2]+.236*v
                a.mesh(rng.choice(["Olive","OliveLight","Sage","PalmShadow","Leaves"]),
                     [(qx,qy,qz),(qx+.069*nx-.034*ny,qy+.069*ny+.034*nx,qz+.067),
                      (qx+.161*nx,qy+.161*ny,qz+.121*v+.047),
                      (qx+.069*nx+.034*ny,qy+.069*ny-.034*nx,qz-.008),
                      (qx+.086*nx,qy+.086*ny,qz+.047+.047*v)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)])


def lobby():
    a=Model()
    marble_floor(a,29.12,10.39,.783,1.34)
    # Transom at door height, clear double-height facade over it.
    entrance(a,"Atrium",14.47)
    a.box("ClearPane",0,-4.35,4.994,3.346,.032,3.25)
    a.box("Brass",0,-4.35,3.391,3.43,.152,.113)
    a.box("Stucco",0,5.84,3.341,29.14,.241,6.682)
    for s in (-1,1):
        # Tall garden windows frame the tree at the end of the main axis.
        end="ClearPane" if s==1 else "Ivory"
        a.box(end,s*14.51,.73,3.31,.18,10.27,6.62)
        if s==1:
            for k in range(9):
                a.box("Brass",14.34,-4.222+1.264*k,3.29,.134,.062,6.58)
            for z in (.086,2.786,4.5,6.44):
                a.box("Brass",14.34,.729,z,.134,10.22,.074)
            for yy in (-3.885,5.359):
                drape(a,14.183,yy,6.491,.913,90)
        a.box("Brass",s*3.388,-4.111,3.29,.16,.23,6.58)
    # A mezzanine around a double-height lobby opening.
    a.box("Calacatta",-9.53,.63,3.765,10.142,10.47,.232)
    a.box("ClearPane",-4.514,.63,4.403,.079,10.04,1.076)
    a.box("SatinGold",-4.514,.63,4.994,.104,10.04,.083)
    a.box("Stucco",0,.72,6.647,31.46,11.55,.073)
    for s in (-1,1):
        y=.57+s*4.269
        a.box("Stucco",0,y,6.225,29.2,1.637,.768)
        a.box("Cove",0,y-s*.827,6.493,29.22,.042,.056)
        a.box("Espresso",0,y-s*.291,5.83,28.93,.043,.021)
        for j in range(25):
            a.cyl("Opal",-13+j*1.097,y+s*.221,5.838,.084,.037,10)
    for j in range(25):
        a.box("Parquet",3.93+j*.224,.57,6.178,.144,6.951,.186)
    a.box("Cove",9.52,.57,6.223,.058,6.88,.059)
    # Bronze arch mullions and lanterns beside each bay.
    for j in range(4):
        x=-3.842 if j==0 else 3.421+3.761*(j-1)
        relief(a,x,-3.934,0,3.19,5.339,"ClearPane","Blackwood",.099)
        a.box("Ivory",x+1.878,-3.945,2.903,.568,.418,5.806)
        for d in (-1,1):
            u=x+1.878+.103*d
            a.cyl("Bronze",u,-3.651,2.18,.021,1.458,8)
            a.cyl("Amber",u,-3.641,2.39,.084,.601,12)
            a.cyl("Brass",u,-3.641,2.054,.093,.087,12)
    a.box("Ivory",9.859,.564,5.546,.483,9.382,1.372)
    for s in (-1,1):
        arch(a,10.04,.57+s*1.801,.009,3.36,4.396,"Blackwood",.092,.137,"ClearPane")
        a.box("Ivory",9.85,.573+s*3.834,2.46,.48,.71,4.92)
        planter(a,12.132,.48+2.42*s,1.44)
    a.box("Cove",9.57,.57,4.933,.078,7.46,.073)
    for s in (-1,1):
        for t in (-1,1):
            u=.57+1.801*s+1.374*t
            a.box("Brass",10.04,u,1.537,.077,.047,3.058)
            a.box("Brass",10.04,u-.173*t,1.069,.072,.048,.568)
        a.box("Blackwood",10.04,.57+1.801*s,2.682,.086,3.356,.057)
    # Upper-level glazing band and mullions read as the second storey outside.
    for y in (-4.42,5.978):
        a.box("Porcelain",0,y,3.7,29.249,.158,.246)
        a.box("SatinGold",0,y,3.847,29.288,.171,.043)
    return a


def reception():
    a=Model()
    a.box("WalnutSilk",4.027,5.512,2.964,12.112,.365,5.928)
    a.box("Cove",4.027,5.278,5.648,12.112,.067,.078)
    for j in range(5):
        x=-.469+2.19*j
        for k in range(3):
            z=1.358+k*1.383
            relief(a,x,5.278,z,.945,1.077,"Deco","Oak",.026)
            a.box("Brass",x,5.153,z,.971,.257,.056)
            a.box("Cove",x,5.047,z+.034,.856,.032,.033)
            urn(a,x-.12,5.17,z+.034,.54+.12*sin(j+k),"Blackwood" if (j+k)%2 else "Linen")
            urn(a,x+.173,5.159,z+.034,.297,"Ivory")
    for j in range(3):
        x=.971+2.57*j
        a.deck("Basalt",x,4.499,.573,2.47,1.086,1.142,.331)
        a.deck("Brass",x,4.5,.123,2.494,1.102,.068,.353)
        a.deck("SatinGold",x,4.5,1.134,2.508,1.13,.081,.334)
        a.deck("Calacatta",x,4.5,1.206,2.528,1.146,.074,.353)
        for side in (-1,1):
            relief(a,x+side*.51,3.948,.174,.623,.741,"Espresso","Brass",.011)
        a.cyl("Brass",x-.799,4.448,1.456,.046,.431,12)
        a.bush("Alabaster",x-.799,4.448,1.763,.149,.146,.248,12)
        floral(a,x+.725,4.367,1.247,.8)
    a.box("Malachite",-3.65,5.383,1.898,3.23,.232,3.796)
    gold_sign(a,-3.6,5.229,1.855,.411)
    for s in (-1,1):
        planter(a,-5.84 if s<0 else 8.28,4.42,1.1)
    return a


def lounge():
    a=Model()
    olive(a,8.182,.57)
    a.box("Biscuit",3.461,.57,.016,5.871,5.302,.03)
    for j,(x,y,w,d,m) in enumerate(((1.57,2.,1.93,1.33,"Dune"),(4.056,-.38,3.042,1.617,"Linen"),
                        (1.568,1.11,1.93,.472,"Leather"),(5.14,2.11,2.317,1.627,"Dune"),
                        (2.01,-.982,1.021,.93,"Suede"),(4.697,.766,1.492,.352,"Umber"))):
        a.box(m,x,y,.034+j*.001,w,d,.002)
    for s in (-1,1):
        armchair(a,2.68,.55+s*1.534,0 if s>0 else 180,"Cognac",1.16)
        a.cyl("Cognac",3.521,.55+s*1.54,.292,.474,.449,24)
        pillow(a,"Wine",2.822,.57+s*1.828,.756,.441,.416,.171,10*s+(180 if s<0 else 0),.298)
        x,y=1.825,.55+s*1.881
        a.deck("Espresso",x,y,.641,1.536,.664,.091,.298,11*s)
        for j in (-1,1):
            a.cyl("Blackwood",x+.537*j,y,.322,.057,.627)
        urn(a,x,y,.692,.469,"Blackwood")
        floral(a,x+.34,y,.692,.977)
    for x in (1.563,4.421,6.517):
        armchair(a,x,-3.013,180,"Seafoam")
    a.cyl("Espresso",3.096,-3.137,.358,.163,.626)
    a.cyl("Blackwood",3.096,-3.137,.703,.518,.094,24)
    urn(a,3.1,-3.132,.751,.334)
    a.cyl("Deco",3.593,.568,.35,.36,.562,24)
    a.cyl("Basalt",3.593,.568,.633,.848,.093,56)
    urn(a,3.493,.569,.684,.52,"Umber")
    floral(a,3.511,.57,1.06,1.265)
    sofa(a,-9.39,3.326,0,4.156,"Seafoam")
    for x in (-10.85,-8.274):
        armchair(a,x,-1.312,180,"Cognac")
        table(a,x,.079,.614)
    planter(a,-12.75,3.524,1.154)
    return a


def chandelier():
    a=Model()
    for j in range(18):
        t=j*2.4
        x,y=1.21+1.59*cos(t),.57+1.16*sin(t)
        z=3.11+.139*j+.124*sin(j*5.)
        a.cyl("Espresso",x,y,(6.598+z)/2,.011,6.598-z,6)
        a.cyl("Brass",x,y,z+.249,.093,.145,12,.059)
        # Individually cut alabaster drops, with a warm core and a bronze collar.
        rings=[]
        for k,(dz,r) in enumerate(((-.29,.032),(-.25,.079),(-.14,.129),(-.031,.152),(.098,.124),(.211,.08),(.254,.059))):
            row=[]
            for i in range(12):
                u=i*pi/6+.037*k+.034*j
                rr=r*(1.+.099*sin(5*u+4.01*k+.3*j))
                row.append((x+rr*cos(u),y+rr*.94*sin(u),z+dz+.012*cos(5*u+2*k+j)))
            rings.append(row)
        a.loft("LampShell" if j%3 else "Alabaster",rings)
    return a


def robot_pose(seconds):
    t=2*pi*seconds/20+.19
    return (-.895+.49*cos(t),.48+2.729*sin(t),.016),-90+21*cos(t)


def wood_floor(a,x,y,w,d):
    a.box("Umber",x,y,-.057,w,d,.064)
    for i in range(math.floor((x-w/2)/.22),math.ceil((x+w/2)/.22)):
        l=max(i*.22,x-w*.5)
        r=min((i+1)*.22,x+w*.5)
        j=y-.5*d
        while j<y+.5*d-.004:
            end=min(j+(1.132+.292*(i%4) if j==y-.5*d else 2.34),y+.5*d)
            if r-l>.004:
                a.box("Parquet",(r+l)*.5,(j+end)*.5,-.013,r-l-.00185,end-j-.0025,.026)
            j=end


def drape(a,x,y,height,width=.75,axis=0,tie=False):
    # A single full-height pleated linen panel with eased folds and a weighted hem.
    nx,nz=82,10
    points,faces=[],[]
    for j in range(nz+1):
        h=j/nz
        for i in range(nx+1):
            u=i/nx-.5
            t=2*pi*(u*9+.112*sin(12*u+2.83*h)+.096*cos(2.9*h+9.3*u))
            cinch=.34*math.exp(-((h-.34)/.19)**2) if tie else 0
            dx=u*width*(1.028-.076*h-cinch)+.011*sin(u*28+h*4)
            dy=(.061*cos(t)+.006*sin(2*t)+.018*sin(3.4*h+u*8))*(1-cinch)
            xx,yy=rotate(dx,dy,axis)
            k=len(points)
            points.append((x+xx,y+yy,.024+h*(height-.044)+(1-h)**8*(.01*cos(t)+.006*sin(u*12))))
            if i and j:faces.append((k-nx-2,k-nx-1,k,k-1))
    a.mesh("Curtain",points,faces)
    if tie:
        a.deck("SatinGold",x,y,height*.342,width*.746,.176,.034,.084,axis)


def lace(a,x,y,z,w,h,axis="x",count=28):
    # A geometric screen made from irregular cells, inset from a balcony rail.
    rng=random.Random(71)
    rows=max(3,round(h/w*count))
    def xyz(i,j):
        u=w*(i+(rng.uniform(-.31,.31) if 0<i<count else 0))/count
        v=h*(j+(rng.uniform(-.28,.28) if 0<j<rows else 0))/rows
        if axis=="h":
            return (x+u,y+v,z)
        return (x+(u if axis=="x" else 0),y+(u if axis=="y" else 0),z+v)
    grid=[[xyz(i,j) for i in range(count+1)] for j in range(rows+1)]
    for j in range(rows+1):
        for i in range(count+1):
            if i<count:a.rod("Ivory",grid[j][i],grid[j][i+1],.018 if axis!="h" else .046,4)
            if j<rows:a.rod("Ivory",grid[j][i],grid[j+1][i],.018 if axis!="h" else .046,4)
            if j<rows and i<count and (i+j)%3==0:
                a.rod("Ivory",grid[j][i],grid[j+1][i+1],.016 if axis!="h" else .037,4)


def terrace(a,x,y,w,h,opening=False):
    a.box("Teak",x+w*.5,y-.871,-.089,w,1.822,.141)
    a.box("Ivory",x+w*.5,y-1.716,1.041,w,.088,.059)
    lace(a,x,y-1.716,.07,w,.94,count=round(5.6*w))
    lace(a,x,y-1.77,h,w,1.752,"h",30)
    for s in (-1,1):
        a.box("Brass",x+w*.5,y,h*.5+s*(h*.5-.044),w,.11,.088)
    a.box("Brass",x+w*.5,y,h-.567,w,.104,.075)
    for i in range(5):
        a.box("Oak",x+i*w/4,y,h*.5,.081,.1,h)
    if opening:
        # The third bay slides behind the fourth to reach the lift.
        a.box("ClearPane",x+w/4,y,h/2,w/2,.032,h)
        a.box("ClearPane",x+7*w/8,y,h/2,w/4,.032,h)
        a.box("Brass",x+.738*w,y-.069,1.05,.026,.027,.411)
    else:
        a.box("ClearPane",x+w/2,y,h/2,w,.032,h)
    for edge in (x+.304,x+w-.304):
        drape(a,edge,y+.162,h,.688)


def dining_chair(a,x,y,angle):
    for u in (-.221,.221):
        for v in (-.218,.218):
            dx,dy=rotate(u,v,angle)
            a.cyl("Deco",x+dx,y+dy,.248,.022,.493,7,.029)
    cushion(a,"WalnutSilk",x,y,.521,.563,.571,.119,angle)
    dx,dy=rotate(0,.25,angle)
    cushion(a,"Oak",x+dx,y+dy,.826,.533,.103,.539,angle)
    cushion(a,"Suede",x+dx*1.119,y+dy*1.119,.826,.469,.057,.452,angle)


def stemware(a,x,y,z):
    a.cyl("Crystal",x,y,z+.003,.047,.006,16)
    a.cyl("Crystal",x,y,z+.071,.005,.137,8,.004)
    a.loft("Crystal",[[(x+r*cos(i*pi/10),y+r*sin(i*pi/10),z+h)for i in range(20)]
           for h,r in ((.123,.005),(.132,.022),(.144,.042),(.174,.055),(.218,.057),
                       (.252,.048),(.252,.046),(.217,.054),(.174,.052),(.147,.039),(.137,.014))])
    circle_band(a,"AlloyCutlery",x,y,z+.251,.047,.0015,.0018,20)


def dining(a,x,y):
    a.deck("WalnutSilk",x,y,.76,1.33,3.234,.098,.401)
    a.deck("Calacatta",x,y,.823,1.35,3.261,.053,.416)
    for s in (-1,1):
        a.cyl("Deco",x,y+s*1.061,.36,.161,.72,18,.239)
        dining_chair(a,x,y+s*1.848,0 if s>0 else 180)
        for j in range(3):
            py=y+(j-1)*.94
            dining_chair(a,x+s*.881,py,90 if s<0 else -90)
            px=x+s*.433
            a.box("Linen",px,py,.857,.415,.57,.016)
            a.cyl("Porcelain",px,py,.881,.168,.029,20)
            a.cyl("SatinGold",px,py,.899,.154,.006,20)
            a.cyl("Ivory",px,py,.905,.142,.011,20)
            cushion(a,"Towel",px,py,.933,.117,.219,.031,8)
            for side in (-1,1):
                a.deck("AlloyCutlery",px,py+side*.222,.88,.206,.017,.011,.008,0,3)
                for j in (-1,0,1):
                    a.box("AlloyCutlery",px-s*.118,py+side*.222+j*.009,.882,.052,.004,.005)
            for k in range(2):
                xx,yy=x+s*(.23-.082*k),py+.184+.116*k
                stemware(a,xx,yy,.859)
    for j in (-1,0,1):
        floral(a,x,y+j*.921,.858,1.06 if j==0 else .681)


def ocean_lounge():
    a=Model()
    a.deck("Porcelain",0,1.05,-.17,31.574,12.167,.287,3.56)
    wood_floor(a,-5.947,1.964,11.985,9.589)
    a.box("Stucco",0,1.88,2.853,28.48,10.03,.105)
    for s in (-1,1):
        a.box("Ivory",-6.009,1.89+s*4.276,2.709,11.619,.638,.173)
        a.box("Ivory",-6.09+s*5.442,1.89,2.709,.706,7.921,.173)
    a.box("Linen",-6.036,6.771,1.407,12.184,.212,2.811)
    a.box("Linen",.155,1.956,1.407,.214,9.789,2.811)
    a.deck("AzureGlass",7.206,1.926,1.34,14.224,9.94,2.854,2.9)
    terrace(a,-11.837,-2.794,11.875,2.792)
    a.box("ClearPane",-11.906,1.769,1.392,.028,9.217,2.785)
    for j in range(5):
        a.box("Oak",-11.884,-2.81+j*2.32,1.39,.094,.083,2.78)
    a.box("Teak",-12.945,1.422,-.07,2.178,9.11,.12)
    a.box("Ivory",-13.94,1.424,1.043,.081,9.108,.071)
    a.box("Oak",-11.88,1.8,2.225,.094,9.321,.071)
    lace(a,-13.94,-3.049,.092,8.95,.917,"y",51)
    lace(a,-13.96,-3.049,2.8,1.984,8.95,"h",6)
    drape(a,-11.723,5.978,2.797,1.211,90)
    a.box("Oak",-11.769,-2.63,1.394,.44,.47,2.788)
    for j in range(3):
        dining_chair(a,-12.836,-1.84+j*1.343,-90)
    a.box("Teak",-12.873,.167,.732,.692,2.04,.124)
    a.border("Cove",rounded(-6.075,1.888,10.114,7.84,.16),2.741,.053,.052)
    drape(a,-11.369,-2.611,2.754,.761)
    a.box("Suede",-5.207,1.896,.019,4.68,4.711,.03)
    sofa(a,-5.318,-.109,180,3.31,"Biscuit")
    sofa(a,-5.33,3.878,0,3.313,"Biscuit")
    sofa(a,-6.922,1.871,90,1.842,"Ivory")
    armchair(a,-3.71,1.621,-84,"Dune")
    table(a,-5.268,1.931,.739)
    a.cyl("Brass",-6.963,.299,.932,.031,1.844)
    a.cyl("Alabaster",-6.963,.299,1.755,.301,.416,20,.229)
    dining(a,-9.35,3.361)
    for x in (-6.81,-5.081,-3.36):
        dining_chair(a,x,-3.683,180)
    planter(a,-1.281,-1.65,1.029)
    return a

def tub(a,x,y,yaw=0,s=1.):
    # Open double-walled enamel tub with a curved foot, rolled lip and recessed basin.
    rings=[]
    for z,k in ((0,.69),(.097,.82),(.332,.95),(.641,1.0),(.682,.997),(.687,.946),
                (.623,.933),(.298,.838),(.148,.712)):
        pts=[]
        for j in range(48):
            u,v=rotate(1.095*s*k*cos(j*pi/24),.533*s*k*sin(j*pi/24),yaw)
            pts.append((x+u,y+v,z))
        rings.append(pts)
    a.loft("Enamel",rings)
    a.cyl("Alloy",x,y,.152,.051,.008,16)


def washbowl(a,x,y):
    # A continuous rolled rim leading down to the plug inside the bowl.
    rings=[]
    for height,w,h in ((.909,.528,.288),(.923,.581,.322),(.975,.618,.363),
                  (.997,.624,.367),(1.002,.616,.361),(1.002,.598,.344),
                  (.994,.588,.335),(.965,.561,.305),(.937,.522,.263),
                  (.925,.446,.205),(.919,.107,.087)):
        z=.909+1.43*(height-.909)
        rings.append([(px,py,z) for px,py in rounded(x,y,w,h,h*.478,10)])
    a.loft("Enamel",rings)
    a.cyl("AlloyCutlery",x,y,.921,.026,.004,24)
    a.cyl("SatinGold",x,y,.924,.02,.004,24)


def hung_linen(a,x,y,z,w,h):
    # Two folds over a rail. The selvage has a slightly stiffer gathered edge.
    pts,quads=[],[]
    rows=[(-.024,-.82*h),(-.028,-.37*h),(-.029,0),(-.021,.022),(0,.031),
          (.021,.022),(.032,0),(.031,-.13*h),(.031,-.31*h),(.033,-.58*h),
          (.031,-.78*h),(.031,-.915*h),(.031,-.952*h),(.033,-.984*h),(.029,-h)]
    n=32
    for j,(dy,dz) in enumerate(rows):
        for i in range(n+1):
            u=i/n-.5
            f=abs(dz)/h
            wave=.008*sin(31*u+f)+.012*cos(14*u+f*.9)+.005*sin(63*u+f*.7)
            k=len(pts)
            pts.append((x+w*u*(1+.028*f),y+dy+wave*(.12+f),z+dz+.009*f*sin(19*u)))
            if i and j:quads.append((k-n-2,k-n-1,k,k-1))
    a.mesh("Towel",pts,quads)


def tap(a,x,y,z,d=1):
    a.cyl("SatinGold",x,y,z+.175,.019,.35,24)
    a.cyl("Brass",x,y,z+.026,.049,.052,12)
    arc=[]
    for i in range(23):
        t=pi*i/22
        arc.append([(x+.019*cos(v),y+d*(.089-(.089-.019*sin(v))*cos(t)),
                     z+.349+(.089-.019*sin(v))*sin(t)) for v in (d*k*pi/10 for k in range(20))])
    a.loft("SatinGold",arc,False)
    a.cyl("SatinGold",x,y+d*.178,z+.318,.019,.069,20)
    a.cyl("Brass",x,y+d*.178,z+.281,.021,.012,20)
    for sign in (-1,1):
        a.cyl("SatinGold",x+.127*sign,y,z+.043,.022,.085,12)
        a.box("Brass",x+.127*sign,y,z+.087,.031,.071,.019)


def twins():
    a=Model()
    wood_floor(a,0,2.024,7.394,7.135)
    a.box("Stucco",0,.767,2.817,7.462,4.716,.098)
    a.border("Cove",rounded(0,.793,6.615,3.89,.076,3),2.741,.064,.059)
    terrace(a,-3.579,-1.474,7.204,2.769,opening=True)
    for s in (-1,1):
        a.box("Ivory",3.608*s,2.056,1.376,.166,7.21,2.775)
    drape(a,-3.048,-1.236,2.764,.687)
    drape(a,3.277,-1.234,2.764,.474)
    for s in (-1,1):
        a.box("Ivory",0,.734+2.088*s,2.677,7.087,.358,.212)
        a.box("Cove",0,.734+1.897*s,2.717,6.838,.036,.034)
    a.box("Blackwood",-3.479,.719,1.318,.092,4.163,2.469)
    for j in range(3):
        a.box("Raffia",-3.421,.719,.539+j*.773,.05,4.09,.764)
    a.box("Weave",-1.829,.796,.021,3.326,3.828,.036)
    for i in range(7):
        a.box("Biscuit",-1.895,-.918+i*.555,.043,3.173,.023,.009)
    for y in (-.358,1.694):
        a.deck("Blackwood",-2.296,y,.206,2.193,1.347,.36,.107)
        cushion(a,"Towel",-2.274,y,.528,2.207,1.349,.384)
        coverlet(a,-1.963,y,.795,1.66,1.417,"Dune")
        for s in (-1,1):
            pillow(a,"Sheets",-3.139,y+s*.302,1.012,.648,.664,.34,-90,.192)
            pillow(a,"Towel",-2.911,y+s*.271,.926,.607,.537,.241,-90+7*s,.357)
        a.deck("Umber",-.879,y,.122,.454,1.16,.127,.093)
        cushion(a,"Biscuit",-.879,y,.293,.513,1.185,.393)
    a.box("DarkOak",-3.066,.686,.456,.679,.604,.578)
    floral(a,-2.925,.585,.764,.493)
    a.cyl("SatinGold",-3.114,.775,1.056,.026,.63,12)
    a.cyl("Alabaster",-3.114,.775,1.358,.257,.307,20,.191)
    a.box("Deco",2.463,-.253,.796,1.445,.673,.093)
    for s in (-1,1):
        a.rod("DarkOak",(2.465+.615*s,-.521,0),(2.465-.615*s,-.51,.777),.052)
        a.box("Deco",2.466+.588*s,.01,.392,.065,.071,.756)
    a.box("Blackwood",2.364,-.284,.868,.714,.316,.049)
    dining_chair(a,2.23,.41,0)
    floral(a,1.934,-.36,.845,.873)
    a.rod("Blackwood",(2.91,-.493,.81),(2.78,-.484,1.341),.019)
    a.rod("Blackwood",(2.78,-.484,1.341),(2.52,-.489,1.514),.017)
    a.cyl("Brass",2.52,-.489,1.481,.072,.083)
    dining_chair(a,-2.89,-2.31,168)
    table(a,-2.283,-2.315,.251)
    sofa(a,-1.13,-2.302,180,1.68,"Biscuit")
    return a


def merge_piece(a,piece,offset=(0,0,0),yaw=0,swap=None):
    """Apply a rigid transform before including a set of material batches."""
    for mat,(xyz,ix) in piece.data.items():
        pts=[]
        for i in range(0,len(xyz),3):
            x,y=rotate(xyz[i],xyz[i+1],yaw)
            pts.append((x+offset[0],y+offset[1],xyz[i+2]+offset[2]))
        a.mesh((swap or {}).get(mat,mat),pts,[ix[j:j+3] for j in range(0,len(ix),3)])


def yacht_interior():
    """A single furnished fit-out, referenced by the stationary and underway fleet."""
    # Draw the furniture at finished-floor level, then merge each deck just once.
    main,lower,upper=Model(),Model(),Model()
    for x0,x1,y0,y1 in [(-2.59,2.59,-6.09,-3.86),(-2.59,1.09,-3.86,-.56),
                       (-2.59,2.59,-.56,2.8)]:
        main.box("MarineTeak",(x0+x1)*.5,(y0+y1)*.5,-.074,x1-x0,y1-y0,.148)
    for j in range(33):
        x=(j-16)*.149
        for y0,y1 in ([(-5.92,-3.87),(-.549,9.63)] if x>1.064 else [(-5.92,9.63)]):
            main.box("DeckSeam",x,(y0+y1)*.5,.002,.006,y1-y0,.003)
    # Teak stern terrace, built-in banquette and dining table.
    sofa(main,1.229,9.189,0,2.878,"Chalk")
    pillow(main, "Quilt",1.531,9.123,.708,.513,.42,.173,13,.334)
    main.deck("MarineTeak",.792,8.048,.706,1.881,.651,.093,.196)
    for x in (.131,1.473):
        main.cyl("MarineSteel",x,8.04,.363,.066,.71)
        main.cyl("MarineSteel",x,8.04,.037,.157,.036)
    for x in (.342,1.222):
        main.cyl("Enamel",x,7.96,.768,.145,.023,24)
        stemware(main,x+.21,8.184,.756)
    # Two facing window seats, ribbed timber credenza and marble tables.
    main.deck("Weave",-.607,3.624,.019,3.24,4.279,.029,.173)
    sofa(main,-1.948,3.588,90,3.48)
    sofa(main,1.995,3.595,-90,3.213,"Chalk")
    table(main,-.967,3.154,.515)
    main.deck("Basalt",-.964,4.112,.356,1.075,.785,.065,.3)
    main.cyl("Brass",-.961,4.092,.181,.23,.352,24)
    main.box("DarkOak",-1.811,1.423,1.146,1.351,.105,2.306)
    for i in range(16):
        main.box("WalnutSilk",-2.444+i*.081,1.491,1.12,.038,.038,2.251)
    main.box("Blackwood",-1.805,1.524,1.379,1.146,.063,.69)
    main.box("BotGlass",-1.805,1.563,1.379,1.09,.019,.631)
    # Side bar and galley. The central aisle stays clear to the wheelhouse.
    main.deck("DarkOak",-2.063,-.816,.473,.878,3.724,.92,.097)
    main.deck("Calacatta",-2.057,-.819,.956,.959,3.789,.075,.096)
    for i in range(6):
        y=-2.356+i*.614
        main.box("Oak",-1.602,y,.488,.037,.586,.754)
        main.box("SatinGold",-1.576,y,.749,.028,.27,.022)
    main.deck("MarineSteel",-2.018,.325,1.003,.584,.664,.02,.083)
    main.deck("BootStripe",-2.018,.325,1.016,.512,.592,.015,.076)
    main.rod("MarineSteel",(-2.326,.486,1),(-2.326,.486,1.352),.024)
    main.rod("MarineSteel",(-2.326,.486,1.352),(-2.058,.486,1.352),.023)
    main.rod("MarineSteel",(-2.058,.486,1.352),(-2.058,.486,1.266),.024)
    main.box("BotGlass",-2.072,-1.64,1.008,.662,1.065,.024)
    for y in (-1.391,-1.85):
        main.cyl("Graphite",-2.082,y,1.025,.19,.011,24)
    main.deck("DarkOak",-.403,-.95,.445,.768,2.312,.861,.139)
    main.deck("Calacatta",-.409,-.956,.914,.871,2.44,.085,.136)
    main.box("LampEdge",.019,-.948,.842,.021,2.137,.021)
    for y in (-1.713,-.998,-.247):
        main.cyl("Enamel",-.289,y,.979,.149,.019,28)
        main.cyl("Brass",-.289,y,.991,.103,.009,28)
        stemware(main,-.652,y+.045,.958)
    main.deck("WalnutSilk",1.941,.528,.524,1.05,.621,1.04,.09)
    main.deck("Calacatta",1.945,.528,1.076,1.086,.635,.064,.086)
    floral(main,1.907,.389,1.113,.93)
    # Dimmable coves, directional reading lamps and a slatted central ceiling.
    for y,d in ((3.61,4.24),(-2.24,6.124)):
        main.deck("Stucco",0,y,2.283,4.89,d,.068,.213)
        main.border("LampEdge",rounded(0,y,4.486,d-.26,.267,5),2.234,.025,.038)
        for side in (-1,1):
            for j in range(3):
                main.cyl("Opal",side*1.61,y+(j-1)*d*.31,2.222,.06,.026,12)
    for i in range(14):
        main.box("Oak",(i-6.5)*.091,3.61,2.229,.054,3.389,.051)
    for x in (-1.04,-.78,-.52):
        b=1.61+.15*sin(x*11)
        main.cyl("SatinGold",x,3.514,(b+2.226)*.5,.008,2.226-b,9)
        main.cyl("Brass",x,3.514,b+.107,.043,.069,15)
        marine_bulb(main,"Alabaster",x,3.514,b,.092,.092,.127,18,12)
        circle_band(main,"BrushedGold",x,3.514,b-.037,.091,.005,.009,24)
        for k in range(6):
            t=k*pi/3
            rail(main,[(x+.094*cos(t)*cos(v),3.514+.094*sin(t)*cos(v),b+.129*sin(v))
                    for v in (-1.267,-.887,-.412,0,.437,.903,1.23)],.003,"Brass",5)
    for s in (-1,1):
        for y in (5.704,1.718,-2.709):
            drape(main,s*2.372,y,2.24,.342)
    def helm(a,x,y):
        a.deck("WalnutSilk",x,y,.492,1.992,.924,.936,.156)
        a.deck("BootStripe",x,y,1.001,2.151,1.036,.173,.136)
        a.deck("Leather",x,y-.204,1.139,2.016,.518,.251,.09)
        for i in (-1,0,1):
            u=x+.608*i
            a.box("Graphite",u,y+.053,1.237,.542,.133,.369)
            a.box("BotGlass",u,y+.125,1.237,.49,.014,.31)
            for j in range(11):
                a.box("PanelLED" if j%4 else "Amber",u-.198+j*.04,y+.136,1.22+.045*sin(j*1.07+i),.027,.011,.044+.037*cos(j*2.05))
            for j in range(6):
                a.cyl("MarineSteel",u-.22+j*.067,y+.274,1.096,.023,.057,7)
        def wheel(t):return x+.201*cos(t),y+.647+.057*sin(t),1.064+.201*sin(t)
        for j in range(32):
            a.rod("DarkOak",wheel(pi*j/16),wheel(pi*(j+1)/16),.021,6)
            if not j%8:a.rod("MarineSteel",(x,y+.647,1.064),wheel(pi*j/16),.017)
        a.rod("MarineSteel",(x,y+.371,1.061),(x,y+.693,1.061),.061,12)
        for i in range(2):
            a.rod("MarineSteel",(x+.695+.09*i,y+.329,1.062),(x+.695+.09*i,y+.204,1.296),.025)
    def pilot(a,x,y):
        a.cyl("MarineSteel",x,y,.274,.086,.531)
        a.deck("Graphite",x,y,.054,.605,.613,.058,.204)
        cushion(a,"Biscuit",x,y,.584,.753,.812,.211)
        cushion(a,"Parchment",x,y+.325,1.037,.732,.211,.891)
        for s in (-1,1):
            cushion(a,"Biscuit",x+s*.356,y,.761,.116,.649,.31)
    helm(main,-.964,-5.302)
    pilot(main,-1.114,-4.011)
    helm(upper,0,-3.716)
    for x in (-.886,.886):pilot(upper,x,-2.235)
    sofa(upper,-1.861,1.713,90,3.243)
    upper.deck("MarineTeak",-.782,1.663,.671,.841,2.178,.078,.206)
    for y in (.925,2.35):
        upper.cyl("MarineSteel",-.77,y,.325,.073,.618)
        stemware(upper,-.787,y,.716)
    # Lower deck. Corridor edged with warm wall washes, separated sleeping cabins.
    # Taper the oak sole inside the chine at the bow. The underside of the
    # foredeck is lined, hiding the backs of the exterior sun pads.
    lower.slab("Parquet",[(-1.966,-8.694),(1.966,-8.694),(2.377,-7.322),(2.56,-6.354),
                         (2.56,7.694),(-2.56,7.694),(-2.56,-6.354),(-2.377,-7.322)],-.126,.126)
    # Continuous dry liner and a raised sill following the angled fore-cabin sides.
    for side in (-1,1):
        lower.box("SilkOak",side*2.181,-7.621,.251,.107,2.115,.52,-side*16.7)
    lower.deck("Stucco",0,-6.726,2.306,4.237,4.175,.096,.094)
    lower.box("Stucco",0,-5.827,2.291,5.322,2.915,.063)
    lower.box("Stucco",0,4.013,2.297,5.284,6.921,.083)
    lower.box("Stucco",-.832,-1.909,2.297,3.812,5.081,.083)
    for sign in (-1,1):
        for v in (-7.476,-5.43,2.061,4.323,6.68):
            lower.cyl("Opal",sign*1.34,v,2.248,.048,.021,12)
        upper.box("LampEdge",sign*1.916,-.217,2.211,.041,6.611,.021)
        for j in range(6):
            upper.cyl("Opal",sign*1.649,-3.098+j*1.163,2.193,.068,.039,12)
    upper.box("Stucco",0,-.131,2.209,3.747,6.567,.032)
    for s in (-1,1):
        for y in (-4.919,.71):
            lower.box("SilkOak",s*1.695,y,1.124,2.366,.107,2.248)
            lower.box("Brass",s*.528,y,1.125,.038,.145,2.25)
        lower.box("Oak",s*2.529,.391,.254,.108,14.412,.508)
        lower.box("Oak",s*2.529,.391,1.964,.108,14.412,.603)
        for y,d in ((4.076,6.46),(-6.422,2.585)):
            lower.box("LampEdge",s*1.672,y,2.246,.026,d,.026)
        lower.box("SilkOak",s*2.046,-8.018,1.12,.12,.916,2.24,s*-23.9)
        lower.deck("DarkOak",s*1.335,-7.629,.302,.574,.626,.588,.057)
        lower.cyl("SatinGold",s*1.335,-7.629,.826,.026,.498)
        lower.cyl("Alabaster",s*1.335,-7.629,1.14,.148,.283,22,.115)
    for y in (-8.513,7.352):
        lower.box("DarkOak",0,y,1.127,4.183 if y<0 else 5.311,.146,2.255)
        for j in range(7):
            lower.deck("SilkOak",(j-3)*.551,y+(.093 if y<0 else -.093),1.174,.534,.076,1.994,.031)
        lower.box("LampEdge",0,y+(.141 if y<0 else -.141),2.175,3.837,.028,.028)
    def berth(x,y,w,sign):
        lower.deck("DarkOak",x,y,.224,w+.055,2.266,.419,.115)
        cushion(lower,"Sheets",x,y,.55,w,2.245,.328)
        coverlet(lower,x,y+sign*.198,.761,1.899,w+.072,"Sheets",angle=90*sign,trim="Wool",density=2)
        coverlet(lower,x,y+sign*.644,.812,.802,w+.124,"Plaid",True,90*sign,density=2)
        for dx in (-w*.228,w*.228):
            pillow(lower,"Sheets",x+dx,y-sign*.853,.973,w*.472,.593,.236,90+90*sign,.264)
        pillow(lower,"Dune",x,y-sign*.543,.868,w*.478,.338,.22,90+90*sign,.316)
    berth(0,-7.241,1.884,1)
    for s in (-1,1):
        berth(1.336*s,5.803,1.268,-1)
        lower.deck("WalnutSilk",s*2.225,2.334,.975,.637,1.645,1.95,.056)
        lower.box("SatinGold",s*1.88,2.338,.949,.038,.043,.487)
    lower.box("Oak",0,6.924,.37,.861,.743,.734)
    floral(lower,0,6.857,.75,.81)
    for y,d in ((-3.347,2.964),(.082,1.349)):
        lower.box("BathStone",-.826,y,1.09,.092,d,2.18)
    lower.deck("BathStone",-1.734,-2.07,.013,1.807,5.339,.025,.019)
    lower.box("BathStone",-2.568,-2.612,1.131,.156,4.452,2.26)
    lower.box("Oak",-2.127,-3.016,.465,.66,1.745,.781)
    lower.box("BathStone",-2.047,-3.021,.883,.826,1.767,.093)
    bowl=Model()
    washbowl(bowl,0,0)
    merge_piece(lower,bowl,(-2.004,-3.071,.021),90)
    lower.box("LampEdge",-1.781,-3.011,.823,.016,1.569,.021)
    lower.box("LampEdge",-2.153,-3.034,.083,.037,1.596,.016)
    for j in range(4):
        z=.174+j*.185
        lower.box("SilkOak",-1.787,-3.014,z,.052,1.662,.168)
        lower.box("SatinGold",-1.751,-3.038,z+.017,.027,.308,.016)
    for s in (-1,1):
        v=-3.071+s*.569
        lower.cyl("SatinGold",-2.371,v,1.597,.03,.592,12)
        lower.cyl("Alabaster",-2.358,v,1.597,.035,.455,14)
    lower.box("Brass",-2.441,-3.071,1.018,.063,1.062,.023)
    lower.box("Brass",-2.441,-3.071,2.036,.063,1.062,.023)
    lower.cyl("SatinGold",-1.808,-2.491,.943,.113,.027,17)
    lower.cyl("Enamel",-1.808,-2.491,1.045,.067,.198,18,.073)
    for k in (-1,1):
        lower.cyl("DarkOak",-1.812+.022*k,-2.491,1.19,.007,.226,7)
        lower.cyl("Chalk",-1.812+.022*k,-2.491,1.279,.01,.073,9)
    lower.box("BathStone",-1.837,-4.793,1.119,1.144,.088,2.238)
    lower.box("BrushedGold",-1.506,-4.741,.914,.229,.032,.142)
    for offset in (-.043,.043):
        lower.rod("Brass",(-1.506+offset,-4.738,.914),(-1.506+offset,-4.712,.914),.032,14)
    lower.box("LampEdge",-2.463,-3.07,1.527,.041,1.123,1.04)
    lower.box("BronzedMirror",-2.432,-3.07,1.527,.033,1.066,.975)
    lower.rod("Brass",(-2.446,-3.083,1.215),(-2.344,-3.083,1.215),.051,18)
    rail(lower,[(-2.374,-3.083,1.215),(-2.142,-3.083,1.215),(-2.116,-3.083,1.21),
                (-2.101,-3.083,1.196),(-2.095,-3.083,1.158)],.019,"SatinGold",12)
    lower.cyl("MarineSteel",-2.095,-3.083,1.155,.021,.014,14)
    pump(lower,-2.143,-2.46,.93)
    lower.box("ShowerGlass",-1.966,-.518,1.034,1.191,.026,2.054)
    lower.cyl("Brass",-1.874,.092,2.059,.216,.047,24)
    lower.rod("Brass",(-1.874,.092,2.056),(-1.874,.092,2.241),.03)
    lower.deck("Enamel",-1.505,-4.499,.368,.476,.672,.417,.227)
    lower.deck("Enamel",-1.505,-4.499,.601,.511,.698,.054,.247)
    lower.box("Oak",1.725,.223,1.115,1.734,.717,2.23)
    cabin_finish(lower,main,upper)
    cabin_craft(lower,main,upper)
    vessel=Model()
    for part,z in zip((main,lower,upper),DECK_Z):
        merge_piece(vessel,part,(0,0,z))
    for lo,hi,entry,end,level in STAIRS:
        x=(lo+hi)/2
        n=13
        dz=(DECK_Z[level]-DECK_Z[0])/n
        dy=(end-entry)/n
        for i in range(n):
            y=entry+(i+.5)*dy
            z=DECK_Z[0]+(i+1)*dz
            vessel.box("MarineTeak",x,y,z-.039,hi-lo+.137,-dy,.078)
            vessel.box("LampEdge",x,y-dy*.49,z-.045,hi-lo-.12,.015,.014)
        for u in (lo-.06,hi+.06):
            def corner(t,h):return u,entry+t*(end-entry),DECK_Z[0]+t*n*dz+h
            vessel.rod("MarineSteel",corner(0,.905),corner(1,.905),.029,8)
            vessel.rod("Oak",corner(0,-.157),corner(1,-.157),.077,8)
            for t in (0,.33,.667,1):vessel.rod("MarineSteel",corner(t,0),corner(t,.905),.024)
            if level==1:
                vessel.box("Crystal",u,(end+entry)*.5,3.084,.017,entry-end,.843)
                vessel.box("MarineSteel",u,(end+entry)*.5,3.533,.036,entry-end,.042)
                vessel.box("Oak",u,(end+entry)*.5,1.383,.064,entry-end,2.265)
    return vessel


def pump(a,x,y,z,ht=.16,m="Enamel"):
    a.cyl(m,x,y,z+ht*.43,.038,.86*ht,20)
    a.cyl(m,x,y,z+ht*.91,.038,.105*ht,20,.023)
    a.cyl("Brass",x,y,z+ht,.023,.025,16)
    a.cyl("Brass",x,y,z+ht+.024,.007,.033,10)
    a.box("SatinGold",x+.021,y,z+ht+.042,.071,.014,.009)


def rolled(a,x,y,z,r=.075):
    a.rod("Towel",(x-.232,y,z),(x,y,z),r,24)
    spiral=[]
    for j in range(45):
        t=j*.348
        spiral.append((x+.002,y+r*.020*j*cos(t),z+r*.020*j*sin(t)))
    for b,e in zip(spiral,spiral[1:]):
        a.rod("Biscuit",b,e,.0026,4)


def blossom(a,x,y,z,s=1.):
    piece=Model()
    floral(piece,0,0,0,s)
    merge_piece(a,piece,(x,y,z),swap={k:"Milk" for k in ("OrchidBlush","OrchidRose","Magenta","Brass")})
    for j in range(6):
        t=j*2.399
        p=x+cos(t)*.174*s,y+sin(t)*.174*s,z+s*(.506+.11*sin(j*15))
        a.rod("Stem",(x,y,z+s*.142),p,.0028*s,5)
        for k in range(4):
            u=k*pi*.5
            a.bush("Milk",p[0]+s*.021*cos(u),p[1]+s*.021*sin(u),p[2],.021*s,.019*s,.021*s,6)


def votives(a,x,y,z):
    for dx,dy,h in ((-.096,.027,.176),(.064,.04,.119),(0,-.072,.087)):
        a.cyl("LampShell",x+dx,y+dy,z+h/2,.053,h,18)
        a.cyl("Brass",x+dx,y+dy,z+.015,.055,.019,16)
        a.bush("Opal",x+dx,y+dy,z+h+.016,.008,.008,.019,6)


def rain_suite(a):
    # A glazed wet room. The front of the enclosure is x=0, facing +X.
    for h,z in ((.987,.4935),(1.256,2.122)):
        a.box("BathStone",-1.254,0,z,.236,1.59,h)
    for s in (-1,1):
        a.box("BathStone",-1.254,.646*s,1.24,.236,.295,.509)
    a.box("Calacatta",-1.36,0,1.241,.046,1.072,.537)
    for z in (.999,1.482):
        a.box("LampEdge",-1.275,0,z,.064,1.002,.014)
    for i,m in enumerate(("Milk","Enamel","Milk")):
        pump(a,-1.229,-.164+.164*i,.99,.174-i*.021,m)
    # Low-iron safety glass, pivots and a vertical pull.
    for y,d in ((-.569,.39),(.203,1.13)):
        a.box("ShowerGlass",0,y,1.232,.008,d,2.362)
        for v in (y-d/2,y+d/2):
            a.box("Alloy",0,v,1.232,.012,.006,2.363)
    for z in (.196,2.302):
        a.box("SatinGold",.011,.744,z,.04,.107,.065)
        a.box("SatinGold",.011,-.72,z,.04,.093,.056)
    a.cyl("BrushedGold",.06,-.232,1.196,.014,.428,18)
    for z in (1.021,1.373):
        a.rod("Brass",(0,-.232,z),(.06,-.232,z),.013)
    a.box("BathStone",-.582,0,.052,1.238,1.549,.037)
    a.box("Brass",-.987,0,.073,.044,1.05,.003)
    a.box("Graphite",-.987,0,.075,.015,.97,.003)
    # Rose with concentric rows of nozzles, diverter and flexible hose.
    a.rod("SatinGold",(-.671,.803,2.298),(-.671,.019,2.298),.017,14)
    a.cyl("Brass",-.671,.019,2.244,.018,.116)
    a.cyl("SatinGold",-.671,.019,2.172,.207,.031,36)
    for n in (1,2,3,4):
        for j in range(n*6):
            t=pi*j/(n*3)
            a.cyl("Umber",-.671+.043*n*cos(t),.019+.043*n*sin(t),2.155,.004,.006,5)
    for z in (.965,1.255):
        a.rod("SatinGold",(-.569,.718,z),(-.569,.823,z),.076 if z<1 else .04,24)
        a.rod("Brass",(-.569,.662,z),(-.569,.734,z),.032,16)
    a.cyl("SatinGold",-.569,.666,1.414,.022,.43,16)
    a.box("SatinGold",-.569,.642,1.547,.03,.01,.133)
    p=(-.569,.671,.965)
    for j in range(1,34):
        t=j/33
        end=(-.569+.174*sin(t*2*pi),.668-.093*sin(t*pi),.965+.251*t-.748*sin(t*pi))
        a.rod("Brass",p,end,.009,6)
        p=end
    a.box("LampEdge",-.697,0,2.68,.066,1.53,.019)


def vanity_top(a):
    # Rounded brass-rimmed mirror, champagne reveal and floating fluted drawers.
    for m,y,w,h in (("LampEdge",3.101,2.049,1.367),("SatinGold",3.12,2.002,1.321),
                    ("Mirror",3.141,1.986,1.305)):
        a.loft(m,[[(u,p,z) for u,z in rounded(-.939,1.907,w,h,.165,10)] for p in (y+.01,y-.01)])
    a.deck("BathStone",-.939,3.429,.849,2.103,.681,.121,.05)
    a.box("Enamel",-.94,3.391,.562,2.039,.572,.439)
    for j in range(72):
        a.cyl("Enamel",-1.94+.0282*j,3.673,.55,.0141,.412,8)
    a.box("SatinGold",-.94,3.693,.776,2.044,.034,.025)
    a.box("LampEdge",-.94,3.592,.341,1.953,.064,.024)
    x=-.898
    washbowl(a,x,3.511)
    a.rod("SatinGold",(x,3.085,1.224),(x,3.14,1.224),.051,24)
    a.rod("SatinGold",(x,3.132,1.224),(x,3.411,1.224),.016,18)
    for j in range(9):
        def bend(k):
            return (x,3.411+.045*sin(k*pi/18),1.179+.045*cos(k*pi/18))
        a.rod("SatinGold",bend(j),bend(j+1),.016,18)
    a.cyl("SatinGold",x,3.456,1.168,.016,.03,16)
    a.rod("Brass",(x+.17,3.087,1.22),(x+.17,3.172,1.22),.027,18)
    blossom(a,-1.428,3.319,.911,1.226)
    for j in range(30):
        a.cyl("Enamel",-1.428+.078*cos(j*pi/15),3.319+.078*sin(j*pi/15),1.004,.009,.179,7)
    a.deck("SatinGold",-.312,3.525,.919,.207,.159,.016,.067)
    pump(a,-.308,3.531,.93,.168)
    a.rod("SatinGold",(-1.826,3.823,.802),(-1.27,3.823,.802),.012,12)
    for x in (-1.818,-1.278):
        a.rod("Brass",(x,3.823,.802),(x,3.69,.802),.009)
    hung_linen(a,-1.538,3.823,.802,.384,.469)


def shelf_tower(a):
    # Lit vertical niche, champagne back, two ceramic objects and rolled linen.
    a.box("Calacatta",-.267,0,1.361,.06,.641,2.722)
    for s in (-1,1):
        a.box("BathStone",-.117,.324*s,1.361,.34,.165,2.722)
    for z,h in ((.417,.834),(2.452,.546)):
        a.box("BathStone",-.117,0,z,.34,.55,h)
    for z in (.829,1.289,1.723,2.179):
        a.box("BathStone",-.108,0,z,.304,.48,.028)
        a.box("LampEdge",-.035,0,z-.019,.053,.455,.016)
    for dy,h in ((-.071,.91),(.071,.91),(0,1.032)):
        rolled(a,.017,dy,h,.066)
    blossom(a,-.108,0,1.312,.581)
    pump(a,-.12,0,1.746,.211)


def wall_wc(a,x,y):
    a.loft("Enamel",[[(u,v,z) for u,v in rounded(x,y+shift,w,d,min(w,d)*.467,10)]
                    for z,w,d,shift in ((.183,.24,.368,.067),(.211,.32,.445,.037),
                    (.351,.385,.583,0),(.437,.391,.596,0),(.45,.375,.579,0))])
    a.deck("Umber",x,y,.45,.365,.551,.012,.177)
    a.deck("Enamel",x,y,.468,.388,.572,.032,.189,steps=10)
    a.box("Enamel",x,y+.212,.31,.348,.197,.272)
    a.box("SatinGold",x,y+.297,.99,.247,.016,.154)
    for s in (-1,1):
        a.box("BronzedMirror",x+s*.055,y+.284,.99,.099,.012,.077)
    a.rod("SatinGold",(x-.42,y+.216,.727),(x-.234,y+.216,.727),.008)
    a.rod("Brass",(x-.42,y+.216,.727),(x-.42,y+.306,.727),.009)
    a.rod("Towel",(x-.4,y+.216,.727),(x-.273,y+.216,.727),.059,18)


def spa_bath():
    a=Model()
    for x,w in ((-1.656,3.998),(2.674,1.934)):
        a.box("BathStone",x,3.016,1.397,w,.145,2.785)
    a.box("BathStone",1.032,3.016,2.571,1.425,.148,.444)
    a.box("Stucco",0,4.257,2.813,7.347,2.535,.121)
    a.box("BathStone",0,4.283,.021,7.294,2.431,.044)
    a.box("BathStone",-3.463,4.3,1.395,.166,2.613,2.784)
    a.box("BathStone",0,5.541,1.389,7.19,.12,2.778)
    for j in range(10):
        x=-3.32+j*.711
        a.box("Vein",x,4.296,.044,.0017,2.378,.0015)
        a.box("Vein",x,5.479,1.382,.0017,.003,2.748)
    # Leave the aisle from the suite door clear between the washstand and WC.
    vanity_top(a)
    shower=Model()
    rain_suite(shower)
    merge_piece(a,shower,(-2.063,4.678,0))
    shelf=Model()
    shelf_tower(shelf)
    merge_piece(a,shelf,(-2.102,3.497,0))
    a.box("BathStone",-2.826,3.502,1.376,.91,.797,2.75)
    wall_wc(a,-.579,5.17)
    # A separate soaking bay at the other end of the bathroom.
    a.box("BathStone",3.481,4.291,1.388,.082,2.388,2.752)
    a.box("BronzedMirror",3.413,4.318,1.56,.057,1.451,2.347)
    for j in range(31):
        a.cyl("SatinGold",3.375,3.637+j*.046,1.569,.009,2.316,7)
    tub(a,2.792,4.313,90,.916)
    a.rod("SatinGold",(3.412,4.311,.837),(3.01,4.311,.837),.024,14)
    a.cyl("Brass",3.012,4.311,.796,.024,.091)
    a.cyl("Calacatta",2.083,3.583,.328,.177,.538,24)
    votives(a,2.083,3.583,.603)
    a.border("LampEdge",rounded(.119,4.274,6.344,2.194,.061,3),2.716,.032,.037)
    for i in range(5):
        a.cyl("LampEdge",-2.777+i*1.382,4.083,2.727,.049,.022)
    return a


def aquarium():
    a=Model()
    a.box("BathStone",-.75,.76,-.087,8.6,6.883,.174)
    a.box("Stucco",-.75,.76,3.311,8.6,6.883,.17)
    for x,w in ((-5.247,.602),(-2.291,.842),(3.101,.616)):
        a.box("Linen",x,-2.276,1.613,w,.496,3.224)
    a.box("BathStone",-.71,-2.28,2.996,8.599,.519,.451)
    a.box("ClearPane",-.71,-2.493,1.38,8.474,.026,2.753)
    a.box("Linen",-.71,4.034,1.623,8.603,.186,3.27)
    for x in (-5.016,3.338,-2.283):
        a.box("BathStone",x,-.625,1.632,.324,3.354,3.26)
    a.box("Ivory",-2.306,.831,1.581,.581,.41,3.161)
    tub(a,.738,-.87,0,1.183)
    a.cyl("Brass",.689,-.196,.337,.029,.674,10)
    tap(a,.689,-.196,.661,-1)
    # Fold a terry towel over the enamel rim. Follow the changing radius
    # instead of letting a rigid cloth intersect the basin.
    towel=[]
    faces=[]
    line=[(-.403,.451),(-.345,.543),(-.327,.621),(-.326,.674),(-.319,.699),
          (-.292,.709),(-.264,.706),(-.239,.692),(-.226,.648),(-.222,.512),
          (-.216,.414),(-.204,.26),(-.208,.173),(-.207,.14)]
    for j,(edge,z) in enumerate(line):
        for i in range(19):
            u=i/18-.5
            k=len(towel)
            towel.append((.14+.387*u,edge+.011*cos(17*u)+.016*sin(5*u+j*.34),z+.007*sin(12*u)))
            if i and j:faces.append((k-20,k-19,k,k-1))
    a.mesh("Towel",towel,faces)
    # Brass door trim leads to the second viewing gallery.
    for x in (-4.84,-2.349):
        a.box("Oak",x,1.074,1.601,.134,.146,3.212)
    a.box("Oak",-3.597,1.074,2.982,2.619,.152,.149)
    for x in (-4.824,3.11):
        a.box("BathStone",x,.98,1.615,.246,6.095,3.224)
        a.box("Bronze",x-(.137 if x>0 else -.137),.98,.098,.056,6.095,.196)
    floral(a,-.731,-1.427,.748,1.034)
    a.box("Oak",-.842,-1.465,.731,.664,.619,.058)
    a.cyl("Brass",-.842,-1.465,.378,.049,.712,10)
    a.cyl("SatinGold",.773,-.551,3.109,.346,.127,28)
    a.cyl("Opal",.773,-.551,3.047,.324,.068,28)
    for i in range(24):
        a.cyl("Amber",.773+.33*cos(i*pi/12),-.551+.33*sin(i*pi/12),3.086,.012,.126,5)
    sofa(a,-3.698,-1.416,180,1.98)
    # The aquarium remains the focal point. Frame it with two spa vitrines.
    niche=Model()
    shelf_tower(niche)
    for sign in (-1,1):
        x=.568+sign*2.096
        merge_piece(a,niche,(x,-1.79,.032),90)
        a.box("BathStone",x,-2.012,2.948,.835,.579,.521)
        a.box("LampEdge",x+.396*sign,-1.715,1.602,.022,.028,3.075)
    a.border("LampEdge",rounded(.49,.68,4.643,5.248,.19,5),3.185,.04,.037)
    a.cyl("SpaWater",.738,-.87,.537,1,.004,50)
    verts=a.data["SpaWater"][0]
    for k in range(1,len(verts),3):
        verts[k]=-.87+(verts[k]+.87)*.512
    # Bath bridge, floating petals, candles, rolled linen on a teak stool.
    for j in range(7):
        a.box("Teak",1.421+j*.049,-.868,.714,.043,1.395,.044)
    votives(a,1.558,-1.172,.744)
    pump(a,1.577,-.637,.739,.142,"Ivory")
    for j in range(17):
        ang=2.4*j
        a.bush("OrchidBlush" if j%3 else "Milk",.642+.618*sin(ang),-.871+.392*cos(ang*2.1),.543,.029,.018,.004,5)
    a.deck("Walnut",2.335,-.257,.222,.682,.818,.421,.068)
    a.deck("Calacatta",2.335,-.257,.459,.735,.866,.069,.073)
    votives(a,2.344,-.459,.5)
    blossom(a,2.254,-.132,.497,1.27)
    a.deck("Oak",-.984,-.31,.197,.766,.87,.378,.066)
    linen=Model()
    for i,j in ((-.09,.083),(.09,.083),(0,.238)):
        rolled(linen,0,i,j,.081)
    merge_piece(a,linen,(-.969,-.108,.39),90)
    planter(a,-1.637,-.727,.989)
    # Rear shower bay and stone washstand, facing the relaxation space.
    rain=Model()
    rain_suite(rain)
    merge_piece(a,rain,(-3.872,2.501,0),-90)
    a.box("BathStone",-3.06,3.215,1.563,.116,1.424,3.126)
    a.box("BathStone",-3.884,3.195,2.973,1.68,1.456,.503)
    counter=Model()
    vanity_top(counter)
    merge_piece(a,counter,(-2.124,7.004,0),180,{"Mirror":"BronzedMirror"})
    a.box("Calacatta",-1.171,3.906,1.576,2.332,.062,3.149)
    sofa(a,1.588,3.275,0,2.453,"Biscuit")
    planter(a,.021,3.181,.854)
    # A real tank behind two glazed bays. Layered schools and reef silhouettes.
    a.box("DeepBlue",0,-7.09,1.426,21,.11,4.681)
    a.box("Reef",0,-5.14,-.123,21,5.562,.213)
    a.box("DeepBlue",0,-5.14,3.39,21,5.562,.157)
    for s in (-1,1):
        a.box("DeepBlue",s*8.03,-4.754,1.564,.113,5.07,3.625)
    rng=random.Random(142)
    for j in range(37):
        x,y=rng.uniform(-5.8,5.8),rng.uniform(-6.7,-3.98)
        for k in range(4):
            ht=.51+rng.random()*.39
            a.rod("Reef",(x,y,.116),(x+.29*cos(k*1.81),y+.18*sin(k*.83),ht),.022,5)
            for h in (.7,.96):
                a.rod("SeaBed",(x+.29*h*cos(k*1.81),y+.18*h*sin(k*.83),ht*h+.116*(1-h)),
                      (x+.39*cos(k*1.81),y+.168*sin(k*.83),ht*h+.123),.012,5)
    for j in range(65):
        x,y=rng.uniform(-7,7),rng.uniform(-6.67,-3.27)
        a.bush(("SeaBed","Reef","Glass")[j%3],x,y,.117,.448,.458,.412*rng.random()+.08)
        for k in range(3):
            a.rod("Reef",(x,y,.123),(x+rng.uniform(-.16,.16),y+.011*k,rng.uniform(.31,.54)),.022,5)
    for j in range(115):
        x,y,z=rng.uniform(-7,7),rng.uniform(-6.7,-3.9),rng.uniform(.35,1.97)
        s=rng.uniform(.083,.221)
        dx=s if j%4 else -s
        # Fusiform reef fish with a caudal peduncle, dorsal and ventral fins.
        rings=[]
        for u,r in ((-.92,.12),(-.705,.23),(-.325,.407),(.036,.46),(.498,.408),(.789,.263),(.991,.061)):
            rings.append([(x+dx*u,y+s*r*.536*cos(v),z+dx*r*sin(v)) for v in (k*pi/5 for k in range(10))])
        a.loft("SilverFish",rings)
        for sign in (-1,1):
            a.mesh("SilverFish",[(x+.46*dx,y,z+sign*s*.325),(x-.31*dx,y,z+sign*s*.595),
                                  (x-.76*dx,y,z+sign*s*.211)],[(0,1,2)])
        a.mesh("Fin",[(x-.814*dx,y,z),(x-1.371*dx,y,z-s*.419),(x-1.134*dx,y,z),(x-1.371*dx,y,z+s*.419)],
               [(0,1,2),(0,2,3)])
        a.bush("Navy",x+.647*dx,y+.183*s,z+.117*s,.071*s,.055*s,.061*s,5)
    return a


def manta():
    a=Model()
    a.bush("RayBlue",0,0,0,.49,.247,.129,12)
    a.bush("RayWhite",.045,0,-.069,.429,.216,.079,12)
    # Swept dorsal fins and gently cupped wings.
    for s in (-1,1):
        for material,side in (("RayBlue",1),("RayWhite",-1)):
            pts,faces=[],[]
            for i in range(21):
                u=i/20
                width=.382*(1-u**1.13)+.007
                centre=.038-.217*u+.04*sin(pi*u)
                for j in range(11):
                    v=j/5-1
                    k=len(pts)
                    pts.append((centre+width*v,s*(.089+.982*u),
                                .049+.234*u*u-.106*sin(pi*u)+side*(.009+.074*(1-u)*(1-v*v))+.07*v*(1-u)))
                    if i and j:
                        q=(k-12,k-11,k,k-1)
                        faces.append(q if side*s>0 else q[::-1])
            a.mesh(material,pts,faces)
        a.rod("RayBlue",(.357,s*.162,.018),(.572,s*.178,.061),.041,7)
        a.bush("Navy",.314,s*.174,.039,.037,.037,.031,6)
    a.rod("RayBlue",(-.329,0,0),(-1.227,0,-.143),.022)
    return a



def service_robot():
    a=Model()
    for m,z,r,top,h in (("Tire",.084,.297,.314,.164),("BotSignal",.178,.337,.344,.032),
                         ("Pearl",.289,.356,.297,.196),("BotGlass",.408,.292,.287,.051),
                         ("Pearl",.651,.29,.191,.462),("Brass",.888,.202,.212,.054),
                         ("Pearl",.973,.209,.286,.129),("BotGlass",1.071,.19,.152,.08)):
        a.cyl(m,0,0,z,r,h,28,top)
    a.deck("Pearl",0,-.017,1.214,.639,.491,.298,.218)
    a.deck("BotGlass",0,-.12,1.225,.621,.384,.228,.176)
    a.deck("Pearl",0,-.017,1.361,.55,.427,.06,.189)
    for s in (-1,1):
        a.bush("BotSignal",s*.104,-.315,1.237,.027,.014,.052,10)
        a.rod("SatinGold",(s*.29,0,1.241),(s*.348,0,1.241),.086,16)
    a.box("BotGlass",0,-.244,.813,.315,.043,.184)
    for i in range(3):
        a.box("BotSignal",-.02,-.271,.771+i*.044,.23-i*.043,.017,.014)
    a.cyl("SatinGold",0,.137,.05,.024,.056)
    return a


def villa_gallery():
    # A recessed suite with a sheltered open-air balcony across the pool front.
    a=Model()
    a.deck("PearlStone",0,5.53,5.857,7.85,7.739,.307,.17)
    a.deck("PearlStone",0,3.763,2.71,7.74,11.116,.351,.13)
    a.box("Parquet",0,-.739,2.879,7.14,1.996,.028)
    a.box("SatinGold",0,-1.8,2.71,7.49,.025,.032)
    for s in (-1,1):
        a.box("Crystal",s*3.565,-.676,3.429,.026,2.221,1.07)
        a.box("SatinGold",s*3.565,-.676,3.973,.04,2.221,.039)
        for u in (-1.76,.254):
            a.box("SatinGold",s*3.565,u,3.43,.034,.033,1.09)
    a.box("Crystal",0,-1.767,3.429,7.15,.03,1.07)
    a.box("SatinGold",0,-1.767,3.972,7.174,.041,.042)
    for x in (-3.4,-1.7,0,1.7,3.4):
        a.box("SatinGold",x,-1.767,3.42,.028,.033,1.058)
    # Extend the cedar pergola as a light brise-soleil over the terrace.
    for s in (-1,1):
        a.box("WalnutSilk",s*3.46,.27,4.289,.114,.122,2.789)
        a.box("WalnutSilk",s*3.46,1.047,5.658,.153,1.919,.135)
    a.box("DarkOak",0,.218,5.611,7.127,.171,.146)
    for j in range(37):
        a.box("Oak",-3.33+j*.185,1.03,5.691,.067,1.842,.091)
    # A louvred pier screens the lift at the side of the balcony.
    a.box("PearlStone",3.617,-.441,4.07,.159,2.28,3.304)
    for x in (3.281,3.397,3.513,3.629):
        a.box("PaleTeak",x,-1.594,4.235,.057,.182,2.647)
    a.box("DeckOak",3.451,-1.61,5.581,.568,.209,.066)
    border_garden(a,-3.215,-.832,2.908,1.517,.508,911)
    border_garden(a,2.76,-1.314,2.908,.522,1.155,173)
    a.box("Ivory",3.617,1.309,2.55,.159,1.26,.637)
    a.box("Ivory",3.617,1.309,5.409,.159,1.26,.51)
    # Extended canopy, planted roof terrace and shaded garden under the suite.
    for y in (2.1,8.94):
        for x in (-3.1,1.07):
            a.box("Timber",x,y,6.543,.124,.124,1.151)
    for j in range(10):
        a.box("Teak",-3.12+j*.47,5.481,7.136,.153,7.251,.158)
    a.panels(-.971,5.481,7.27,4.419,7.071,4,6)
    border_garden(a,2.223,5.511,6.004,6.926,1.696,714)
    a.deck("Teak",0,7.536,-.146,7.352,3.822,.206,.11)
    for x in (-3.436,3.436):
        a.box("Limestone",x,8.913,1.264,.301,.299,2.566)
        for j in range(11):
            a.box("Walnut",x,5.978+j*.246,1.256,.119,.072,2.578)
    sofa(a,-.92,7.41,180,2.84)
    planter(a,2.32,7.52,1.12)
    return a



def lift_frame():
    a=Model()
    for level in (0,2.928):
        for y in (.683,1.977):
            a.box("Brass",3.529,y,level+1.132,.102,.054,2.272)
        a.box("SatinGold",3.53,1.33,level+2.258,.114,1.36,.071)
        a.box("Blackwood",3.513,.511,level+1.211,.071,.144,.322)
        a.rod("LampEdge",(3.462,.511,level+1.21),(3.481,.511,level+1.21),.038,14)
    for y in (.041,2.628):
        a.box("Crystal",4.424,y,2.744,1.664,.025,5.716)
        for x in (3.771,5.235):
            a.box("Walnut",x,y,2.762,.11,.11,5.797)
    a.box("BronzedMirror",5.257,1.33,2.761,.125,2.638,5.802)
    a.box("Brass",4.457,1.33,5.718,1.87,2.774,.18)
    return a


def lift_car():
    a=Model()
    a.box("Calacatta",4.377,1.33,-.075,1.691,2.452,.149)
    a.box("Oak",4.378,1.33,2.395,1.632,2.448,.114)
    a.border("LampEdge",rounded(4.402,1.33,1.316,2.006,.053),2.323,.024,.031)
    for y in (.146,2.53):
        a.rod("SatinGold",(3.766,y,.979),(5.12,y,.979),.023,12)
    a.box("Calacatta",5.128,1.33,1.171,.087,2.406,2.341)
    a.box("Blackwood",5.058,.904,1.391,.062,.226,.537)
    for j in (0,1):
        a.rod("LampEdge",(5,.903,1.292+.16*j),(5.034,.903,1.292+.16*j),.053,24)
    return a


def lift_panel():
    a=Model()
    a.box("BronzedMirror",0,0,1.128,.061,.644,2.245)
    for y in (-.305,.305):
        a.box("SatinGold",-.033,y,1.128,.014,.012,2.231)
    return a



def villa_lounge():
    a=Model()
    entrance(a,"Retreat",3.608)
    marble_floor(a,7.212,7.15,2.035,1.19)
    # A shaded single-storey salon below the open terrace.
    a.box("Ivory",-3.618,2.088,1.26,.158,7.273,2.52)
    a.box("Ivory",3.618,-.44,1.26,.158,2.277,2.52)
    a.box("Ivory",3.618,3.831,1.26,.158,3.73,2.52)
    for j in range(3):
        y=-.872+j*1.113
        a.box("FeatureStone",-3.487,y,1.233,.085,1.083,2.453)
        for side in (-1,1):
            a.box("LampEdge",-3.439,y+.544*side,1.233,.021,.018,2.411)
    a.box("Brass",-3.416,.241,1.91,.053,1.425,.914)
    a.box("BronzedMirror",-3.377,.241,1.91,.038,1.37,.865)
    for side in (-1,1):
        drape(a,side*2.685,-1.332,2.409,1.286)
        a.box("Brass",side*2.653,-1.328,2.414,1.83,.16,.054)
    a.box("Ivory",0,5.596,1.248,7.32,.19,2.497)
    # A wide door between the living area and the master suite.
    for x,w in ((-1.87,3.49),(2.984,1.26)):
        a.box("Ivory",x,2.24,1.25,w,.15,2.5)
        a.box("Oak",x,2.141,1.24,w,.043,2.48)
        for j in range(int(w/.102)):
            a.box("DarkOak",x-w*.5+.047+j*.102,2.105,1.244,.035,.04,2.487)
    for x in (-.117,2.355):
        a.box("Brass",x,2.233,1.171,.101,.229,2.342)
    a.box("DarkOak",1.121,2.235,2.389,2.61,.23,.215)
    a.box("Cove",1.121,2.235,2.279,2.38,.046,.016)
    a.deck("Weave",-1.97,.15,.015,2.81,3.055,.025,.22)
    a.border("Ivory",rounded(-1.97,.15,2.58,2.822,.2),.031,.009,.037)
    sofa(a,-2.939,.294,90,2.658)
    table(a,-1.593,.123,.471)
    table(a,-1.59,.927,.286)
    sofa(a,2.62,-.74,-65,1.079,"Velvet")
    planter(a,-3.067,1.759,.631)
    a.box("Oak",3.392,-.389,.322,.42,1.68,.399)
    a.box("Calacatta",3.393,-.389,.55,.451,1.691,.069)
    a.box("Brass",3.522,-.38,1.372,.076,1.377,1.191)
    a.box("Malachite",3.473,-.38,1.372,.045,1.298,1.119)
    blossom(a,3.311,.209,.585,.737)
    blossom(a,-1.611,.138,.499,1.25)
    # Framed seascape above the lounge.
    a.box("Brass",-1.884,2.043,1.45,1.89,.098,1.008)
    for j,m in enumerate(("Malachite","SeaSilk","Linen","Ivory")):
        a.box(m,-1.884,1.991,1.108+j*.229,1.795,.035,.229)
    a.rod("SatinGold",(-1.475,1.972,1.595),(-1.475,1.944,1.595),.176,24)
    return a


def master_suite():
    a=Model()
    a.box("DarkOak",-.785,5.476,1.252,5.319,.14,2.504)
    for j in range(43):
        a.box("Oak",-3.34+j*.121,5.367,1.252,.062,.076,2.5)
    a.box("Cove",-.784,5.265,1.222,4.864,.049,.072)
    a.box("SatinGold",-.784,5.253,.756,4.79,.128,.876)
    for i in range(12):
        cushion(a,"SeaSilk", -2.943+i*.393,5.169,.774,.387,.167,.791)
    a.deck("Weave",-.784,3.865,.013,3.662,2.667,.022,.251)
    a.deck("Brass",-.784,4.05,.159,2.203,2.061,.163,.148)
    cushion(a,"Ivory",-.784,4.05,.406,2.223,2.104,.403)
    coverlet(a,-.784,3.784,.687,1.604,2.304,"Sheets",True,-90)
    coverlet(a,-.784,3.377,.756,.619,2.45,"SeaSilk",True,-90)
    coverlet(a,-.784,3.29,.788,.071,2.45,"Dune",True,-90)
    coverlet(a,-.784,3.186,.799,.062,2.45,"Dune",True,-90)
    for sx in (-3.318,1.83):
        drape(a,sx,5.178,2.409,.522,tie=True)
    for s in (-1,1):
        x=-.784+s*1.491
        a.deck("DarkOak",x,4.775,.373,.663,.661,.485,.096)
        a.deck("Calacatta",x,4.775,.643,.705,.683,.069,.079)
        a.box("SatinGold",x,4.422,.46,.227,.06,.031)
        for j,material in enumerate(("Ivory","Linen","SeaSilk")):
            pillow(a,("Sheets","Towel","SeaSilk")[j],-.784+s*(.514-j*.086),4.868-.228*j,.927-j*.076,
                   .988-j*.165,.558-j*.092,.309-j*.041,s*(7-j*4),.225)
    floral(a,-2.27,4.776,.683,.864)
    a.rod("Brass",(-.784,5.24,1.887),(-.784,5.19,1.887),.456,40)
    a.rod("Malachite",(-.784,5.188,1.887),(-.784,5.173,1.887),.411,40)
    for j in range(3):
        a.box("SatinGold",-.784,5.154,1.833+j*.09,.49-j*.083,.035,.018,0)
    a.box("Oak",3.212,4.008,1.228,.701,2.94,2.452)
    for k in range(4):
        a.box("DarkOak" if k%2 else "Umber",2.831,2.974+.689*k,1.25,.065,.664,2.338)
        a.box("SatinGold",2.77,2.781+.689*k,1.23,.047,.049,.574)
    planter(a,2.267,5.018,.838)
    return a


def villa_ceiling():
    a=Model()
    for y,d in ((.3,3.621),(3.885,3.341)):
        a.box("Ivory",0,y,2.499,7.29,d,.053)
        a.box("Linen",0,y,2.47,6.588,d-.58,.064)
        a.border("Cove",rounded(0,y,6.659,d-.52,.09,2),2.462,.043,.043)
        for x in (-2.6,0,2.6):
            for sign in (-1,1):
                a.cyl("Opal",x,y+sign*.913,2.424,.061,.03,10)
    for s in (-1,1):
        pendant(a,-.784+s*1.491,4.86,2.428,1.438,.141)
    for j in range(3):
        pendant(a,-1.557+.272*cos(j*2.095),.376+.271*sin(j*2.095),2.45,1.922+j*.133,.113)
    return a


def curtain():
    a=Model()
    drape(a,0,0,2.409,1.038)
    return a


def meter():
    a=Model()
    a.box("SatinGold",0,0,0,.361,.071,.482)
    a.box("Navy",0,-.041,0,.335,.034,.454)
    a.box("PanelLED",0,-.06,.159,.221,.014,.014)
    for j in range(6):
        a.box("PanelLED",-.099+j*.039,-.06,-.134,.027,.017,.024+j*.009)
    # Seven-segment setpoint and degree symbol.
    for i,segments in enumerate(("abged","abgcd")):
        x=i*.102-.064
        for name,u,v in (("a",0,1),("b",1,.5),("c",1,-.5),("d",0,-1),("e",-1,-.5),("g",0,0)):
            if name in segments:
                a.box("SmartDigit" if i==1 and not u else "PanelLED",x+u*.034,-.064,.027+v*.069,.014 if u else .065,.019,.061 if u else .014)
    a.box("PanelLED",.119,-.064,.097,.024,.02,.024)
    return a


def interior_models():
    gallery=Model()
    gallery.box("Champagne",-4.48,.63,.157,.091,10.05,.044)
    sky=Model()
    sky.deck("Limestone",0,1.28,-.043,30.58,11.2,.11,3.42)
    return dict(Panorama=ocean_lounge(),TwinBedroom=twins(),MarbleBath=spa_bath(),Aquarium=aquarium(),
                Manta=manta(),Mezzanine=gallery,SkyBase=sky,GlassAtrium=lobby(),ConciergeDesk=reception(),LobbySalon=lounge(),CrystalDrops=chandelier(),
                LobbyPanel=meter(),HotelDoor=sliding_leaf(1.65,3.597),Robot=service_robot(),
                FlagshipBase=villa("base"),UpperStorey=villa_gallery(),LiftCar=lift_car(),LiftPortal=lift_frame(),LiftPanel=lift_panel(),VillaLounge=villa_lounge(),
                MasterSuite=master_suite(),VillaCeiling=villa_ceiling(),VillaDoor=sliding_leaf(1.26,2.44),
                SmartCurtain=curtain(),RoomPanel=meter())


def furnishings():
    # room, prim name, mesh key, local translation, local yaw, moving part, sign
    items=[["Yacht","Cabins","MotorSuite",[0,0,0],0,"",0]]
    for room in ("Atrium","Retreat"):
        hotel=room=="Atrium"
        cfg=ROOMS[room]
        for name,key in ([("Glass_Atrium","GlassAtrium"),("Concierge_Desk","ConciergeDesk"),
                          ("Palm_Lounge","LobbySalon"),("Chandelier","CrystalDrops"),
                          ("Hospitality_Robot","Robot")] if hotel else
                         [("Living_Room","VillaLounge"),("Master_Suite","MasterSuite"),
                          ("Upper_Storey","UpperStorey"),("Lighting_Ceiling","VillaCeiling")]):
            items.append([room,name,key,[0,0,.035 if key=="UpperStorey" else 0],0,
                          "robot" if key=="Robot" else "",0])
        for s,label in ((-1,"West"),(1,"East")):
            items.append([room,"Sliding_Door_"+label,"HotelDoor" if hotel else "VillaDoor",
                          [s*cfg["door"]/2,cfg["entrance"]+.102,.004],0,"slide",s])
            if not hotel:
                items.append([room,"Smart_Curtain_"+label,"SmartCurtain",[s*3.03,-1.088,0],0,"curtain",s])
        items.append([room,"Climate_Energy_Sensor","LobbyPanel" if hotel else "RoomPanel",
                      [5.299,-3.59,1.36] if hotel else [2.689,2.04,1.394],180 if hotel else 0,"sensor",0])
    items.append(["Retreat","Lift_Shaft","LiftPortal",[0,0,0],0,"shaft",0])
    items.append(["Retreat","Lift_Cabin","LiftCar",[0,0,0],0,"lift",0])
    for floor in range(2):
        for side in (-1,1):
            items.append(["Retreat",f"Lift_Door_{floor}_{'A' if side<0 else 'B'}","LiftPanel",
                          [3.613,1.33+side*.321,floor*2.928],0,"liftDoor",side*(1+floor)])
    for room,model,name in (("Ocean","Panorama","Dining_Salon"),("Guest","TwinBedroom","Twin_Bedroom"),
                            ("Guest","MarbleBath","Marble_Bath"),("Spa","Aquarium","Aquarium_Bath")):
        items.append([room,name,model,[0,0,0],0,"",0])
    for j in range(3):
        items.append(["Spa",f"Manta_{j+1}","Manta",[0,-3.27-j*.957,2.062-j*.412],0,"manta",j])
    return items


def ray_pose(seconds,index):
    t=seconds*2*pi/30+index*2.09
    return ((.539+3.18*sin(t),-4.11-index*.898+.317*cos(t),1.979-index*.356+.178*cos(3*t)),
            degrees(atan2(-.317*sin(t),3.18*cos(t)))-360*math.floor((t+pi)/(2*pi)))


# Split normals at sharp seams while keeping the sweep of an armchair, the lip
# of a bath and fitted linens smooth. The two renderers share the same topology.
SOFT_SURFACES = ("SatinRail","SailSilk","SailBlue","Lemon","Lime","PlaidMist","PlaidOat","PlaidIvory","PlaidStone","Polar","Quilt","Chalk","Indigo","Pewter","Cetacean","PearlBelly","BlueBack","Cognac","Seafoam","Biscuit","Velvet","SeaSilk","Dune","Towel",
                 "Bolster","Pearl","BotGlass","Amber","Ivory","RayBlue","RayWhite",
                 "Enamel","Alabaster","Curtain","SatinGold","Brass","SilverFish",
                 "Parchment","Sheets","Wine","Crystal","LampShell","Welt","Basalt")


def split_seams(data):
    xyz, indices = data
    p = [Gf.Vec3f(*xyz[i:i+3]) for i in range(0,len(xyz),3)]
    fans = [[] for _ in p]
    smooth = []
    for i in range(0,len(indices),3):
        u,v,w = indices[i:i+3]
        n = Gf.Cross(p[v]-p[u],p[w]-p[u]).GetNormalized()
        for j,k in enumerate((u,v,w)):
            for ref,index in fans[k]:
                if Gf.Dot(ref,n)>.59:
                    break
            else:
                if fans[k]:
                    index = len(xyz)//3
                    xyz.extend(xyz[3*k:3*k+3])
                else:
                    index = k
                fans[k].append((n,index))
            smooth.append(index)
    data[1] = smooth


def smooth_normals(pts, ix):
    values = [Gf.Vec3f(0) for _ in pts]
    for j in range(0,len(ix),3):
        a,b,c = ix[j:j+3]
        n = Gf.Cross(pts[b]-pts[a],pts[c]-pts[a]).GetNormalized()
        for i in (a,b,c):
            values[i] += n
    return Vt.Vec3fArray([n.GetNormalized() if n.GetLength()>.00001 else Gf.Vec3f(0,0,1) for n in values])


def build_models():
    sea=Model()
    # One continuous interface, with fixed bathymetry and animated capillary ripples.
    sea.mesh("Sea",[(-3100,-3100,0),(3100,-3100,0),(3100,3100,0),(-3100,3100,0)],[(0,1,2,3)])
    market=retail()
    suite=tower_level()
    # Upper guest wings support a planted sky terrace on each side.
    wing=tower_level(True)
    garden=Model()
    garden.deck("Grass",0,0,.047,19.04,20.13,.096,5)
    garden.deck("Limestone",0,0,.133,12.7,15.57,.096,2.22)
    garden.deck("Lagoon",0,0,.184,9.28,12.68,.065,3.56)
    for x in (-6,6):
        garden.shade(x,3,.24,1.63)
        garden.lounger(x,1.45,.22)
    beach=Model()
    for i in (-1,1):
        beach.lounger(i*.71,-.75,0)
    beach.shade(0,.343,0,1.67)
    campus=Model()
    campus.deck("Graphite",0,163,1.064,129,63,.046,12)
    campus.deck("Limestone",0,163,1.102,122,57,.058,10)
    for s in (-1,1):
        campus.deck("Lawn",s*41.6,173,1.167,38.96,34.17,.083,4)
        campus.box("Alloy",s*15.6,149,1.8,.56,23,.56)
        for k in range(4):
            campus.cyl("Alloy",s*(19.6+3.54*k),164,3.79,1.551,5.29,20)
            campus.cyl("ReefGlass",s*(19.6+3.54*k),164,6.502,1.54,.162,20)
            campus.cyl("Band",s*(19.6+3.54*k),164,5.36,1.561,.402,20)
    for j in range(2):
        campus.box("Band",0,136+j,1.512,31.7,.36,.34)
    hedge=Model()
    border_garden(hedge,0,0,.026,10.92,1.21,745)
    models=dict(Hedge=hedge,Harbour=harbour(),Water=sea,Island=island(),Lobby=lobby_shell(),Suite=suite,WingBase=wing,
                SkyDeck=crown(),BeachClub=pool_club(),Residence=scaled(villa(),1.44,1.29,1.16),
                WaterVilla=scaled(villa(),1.27,1.23,1.12),Garden=garden,Grove=grove(),
                Chillers=scaled(plant(),1.34,1.29,1.32),EV=plaza(),Campus=campus,
                Boardwalk=quay(),Pier=walkway(3.69,102),Berth=walkway(1.86,12.74),
                Jetty=walkway(2.51,56),TeakDeck=fishing_deck(),SolarRack=solar_rack(),
                Battery=storage(),Retail=market,Cabana=beach,
                Yacht=yacht(),Superyacht=yacht(True),Cruiser=wake_yacht(),MotorSuite=yacht_interior(),
                PalmA=scaled(palm(1),1.46),PalmB=scaled(palm(19),1.32),DeckPalm=scaled(palm(44),.714,.723,.717),
                PalmC=scaled(palm(46),1.39,1.42,1.93),TideClub=tide_club(),Daybed=daybed(),
                Buggy=patrol_vehicle(),PatrolBot=guard())
    models.update(Royal=sky_terraces(),Cayan=marina_twist(),Palace=palm_palace(),Corniche=corniche(),SailHotel=sail_hotel(),Bottlenose=swimmer(True),Trevally=swimmer(False))
    models.update(interior_models())
    for model in models.values():
        for m,data in model.data.items():
            if m in SOFT_SURFACES:
                split_seams(data)
    return {name:model.data for name,model in models.items()}


def villa_sites():
    # Rule IDs stay stable across slider changes. Preserve Villa_03 and a mix
    # of both typologies even in the smallest eight-key scenario.
    land=[(s,t) for t in (69.8,44,95.6,52.6,87,112.8,61.2,78.4,104.2) for s in (1,-1)]
    sea=[(s,t) for t in (70,100,51.4,80,110,60.7,90) for s in (1,-1)]
    order="LLLWWWLW"+"LLWWLLLWLLWWLLWL"+"LWLWLWLW"
    for i,kind in enumerate(order,1):
        s,t=(land if kind=="L" else sea).pop(0)
        water=kind=="W"
        d=-35 if water else 16
        x,y=FLAG_XY if i==3 else coast(s*t,d)
        yield (i,water,x,y,0 if i==3 else -s*t,s*t)


def layout():
    entries=[]
    def put(zone,name,model,x=0,y=0,z=0,yaw=0,rule=0):
        entries.append([zone,name,model,[round(float(v),4) for v in (x,y,z)],round(yaw,3),rule])
    put(MARINA,"Arabian_Gulf","Water")
    put("Context","Harbour_Skyline","Harbour")
    put("Context","Palm_Crescent/Atlantis","Palace",0,1481)
    put("Context","Jumeirah/Sail_Hotel","SailHotel",1160,1420)
    put("Context","DubaiMarina/Cayan","Cayan",-490,1534)
    put("Context","Palm_Crescent/Sky_Terraces","Royal",269,1396,0,19)
    for i in range(7):
        put("Context",f"Corniche/Towers_{i}","Corniche",(-1 if i<3 else 1)*(382+201*(i if i<3 else i-3)),1537)
    for i in range(46):
        x=(i%23-11)*16.421
        put("Context",f"Palm_Crescent/Palm_{i}","PalmA" if i%3 else "PalmB",x,1481+(-66 if i<23 else -44)+2.3*sin(i*1.49),1.25,i*107)
    put(MARINA,"Crescent_600m_x_450m","Island")
    put(MARINA,"Promenade","Boardwalk")
    put(HOTEL,"Storey_01_Lobby","Lobby",*HOTEL_XY,1.045)
    for k in range(21):
        special={0:"Mezzanine",9:"SkyBase"}.get(k)
        x,y=HOTEL_XY
        put(HOTEL,f"Storey_{k+2:02d}",special or "Suite",
            x if special else x+1.04*sin(k*.39),y if special else y+.36*cos(k*.51),
            5.245+k*3.05,0 if special else 3.9*sin(k*.42))
    put(HOTEL,"Solar_Skydeck","SkyDeck",.96,92.77,69.295,3.42)
    rng=random.Random(420)
    palms=[]
    groves=[]
    for s,label in ((-1,"West"),(1,"East")):
        x,y,angle=s*64,92,-s*16
        for k in range(14):
            put(HOTEL,f"{label}_Boutique/Storey_{k+1:02d}","Suite" if k else "WingBase",
                x+s*.86*sin(k*.46),y,1.073 if not k else 5.273+(k-1)*3.05,angle+s*3.4*sin(k*.34))
        put(HOTEL,f"{label}_Boutique/Planted_Roof","SkyDeck",x,y,44.923,angle)
        put(HOTEL,f"{label}_Promenade_Pool","BeachClub",s*70,75.1,1.065)
        for j in range(5):
            put(MARINA,f"{label}_Arcade_{j+1:02d}","Retail",s*(18.7+16.57*j),65.3,1.046)
        for j in range(13):
            palms.extend([(s*(7.6+7.17*j),57.79),(s*(12.4+6.1*j),106.4)])
        for x0 in (8.21,14.34):
            palms.extend((s*x0,61.4+j*7.7) for j in range(4))
        for t in range(36,115,2):
            for d in (24,43,74,105,114):
                if t%4==0 and d==43:continue
                palms.append(coast(s*(t+rng.uniform(-.55,.55)),d+rng.uniform(-1.47,1.47)))
            if t%4==0:
                put(MARINA,f"{label}_Beach_Cabana_{t}","Cabana",*coast(s*t,120),1.033,180-s*t)
        for j in range(14):
            angle=s*(36.5+5.67*j)
            groves.extend([(*coast(angle,48),-angle),(*coast(angle,70),-angle)])
        for j in range(9):
            t=s*(3+j*3.64)
            palms.extend([coast(t,113),coast(t,108)])
            put(MARINA,f"{label}_Sun_Deck_{j}","Cabana",*coast(t,119),1.03,180-t)
        for j in range(6):
            t=s*(19+j*3.14)
            groves.extend([(*coast(t,81),-t),(*coast(t,97),-t)])
        tx,ty=coast(s*TIP,65)
        put(HOTEL,f"{label}_Beach_Club","BeachClub",tx,ty-14,1.05,0)
        put(MARINA,f"{label}_Sunset_Restaurant","Retail",tx,ty+3,1.041)
        for j in range(14):
            # Move the loungers around the seaward half of each headland.
            a0=TIP*s+s*(j*180/13-90)
            u=radians(a0)
            put(MARINA,f"{label}_Headland_Cabana_{j:02d}","Cabana",tx+55*sin(u),ty+55*cos(u),1.02,180-a0)
            palms.append((tx+46*sin(u),ty+46*cos(u)))
        for j in range(24):
            t=j*pi/12
            palms.append((tx+36*cos(t),ty+36*sin(t)))
        for t in (14,21,28):
            put(HOTEL,f"{label}_Garden_{t}","Garden",*coast(s*t,17),1.032,-s*t)
    for i,water,x,y,heading,angle in villa_sites():
        key="WaterVilla" if water else ("FlagshipBase" if i==3 else "Residence")
        put(VILLAS,f"Villa_{i:02d}",key,x,y,1.052,heading,i)
        if water:
            put(VILLAS,f"Private_Jetty_{i:02d}","Jetty",*coast(angle,1),0,-angle,i)
            put(VILLAS,f"Pier_House_Deck_{i:02d}","TeakDeck",x,y,0,heading,i)
        else:
            put(VILLAS,f"Palm_Court_{i:02d}","Garden",x,y,1.043,heading,-i)
            # Low planted privacy screens leave the seaward view and front door open.
            for sign in (-1,1):
                u,v=rotate(sign*(6.1 if i==3 else 7.2),.04,heading)
                put(VILLAS,f"Privacy_Garden_{i:02d}_{'R' if sign>0 else 'L'}","Hedge",x+u,y+v,1.048,heading,i)
            for dx in (-8.56,8.56):
                u,v=rotate(dx,2.84,heading)
                palms.append((x+u,y+v))
    put(PLANT,"Integrated_Utilities","Campus")
    put(PLANT,"District_Cooling_Desalination","Chillers",0,162,1.139)
    put(PLANT,"Battery_Banks","Battery",0,146,1.14)
    for s,label in ((-1,"West"),(1,"East")):
        put(PLANT,label+"_Smart_EV_Hub","EV",s*39,146,1.139)
    for j in range(3):
        for k in range(6):
            put(PLANT,f"Solar_Farm/Rack_{6*j+k+1:02d}","SolarRack",(k-2.5)*19.4,170.52+j*7.78,1.214)
    for j in range(6):
        x=(j-2.5)*30.4
        put(MARINA,f"Pontoon_{j+1:02d}","Pier",x,-4.5)
        for k in range(3):
            y=29-32*k
            for s in (-1,1):
                i=1+j*6+k*2+(s+1)//2
                put(MARINA,f"Berth_{i:02d}","Berth",x+8.04*s,y+10.3,.038,90)
                if i%9:
                    heave,heading=rng.uniform(-.06,.05),rng.uniform(-2,2)
                    pos=BERTH if i==5 else (x+8.018*s,y-3.27,heave)
                    put(MARINA,f"Yacht_{i:02d}","Superyacht" if i==5 else "Yacht",
                        *pos,0 if i==5 else heading)
    # Sunset swimming pontoon and private timber cabanas off the west point.
    put(MARINA,"Sunset_Pool","TideClub",-289,-160,1.018,-90)
    for side in (-1,1):
        for j in range(8):
            if side>0 and j in (3,4):
                continue
            put(MARINA,f"BeachClub/Suite_{'A' if side>0 else 'B'}{j}","Daybed",
                -289+side*6.12,-160-(j-3.5)*4.17,1.057,-90*side)
        for j in range(9):
            if side>0 and j==4:
                continue
            put(MARINA,f"BeachClub/Palm_{'A' if side>0 else 'B'}{j}","DeckPalm",
                -289+side*6.096,-160-(j-4)*4.17,1.39,rng.uniform(0,360))
        tx,ty=coast(TIP*side,65)
        for j in range(9):
            angle=radians(side*(TIP+14+19*j))
            groves.append((tx+42*sin(angle),ty+42*cos(angle),-degrees(angle)))
        for j in range(5):
            groves.append((tx+(j-2)*12,ty+16+1.9*sin(j*2),24*j))
        for t in (10,16,21,26,31):
            groves.append((*coast(side*t,106),-side*t))
        for t in range(38,113,5):
            groves.append((*coast(side*t,72 if t%2 else 49),-side*t))
            for d in (45,72,114):
                palms.append(coast(side*(t+rng.uniform(-1,1)),d))
    for j,(x,y) in enumerate(palms):
        put(MARINA,f"Landscape/Palm_{j+1:03d}",("PalmB","PalmA","PalmC","PalmA","PalmB")[j%5],x,y,1.046,rng.uniform(0,360))
    for j,(x,y,yaw) in enumerate(groves):
        put(MARINA,f"Landscape/Grove_{j+1:03d}","Grove",x,y,1.046,yaw)
    return entries


def patrol(seconds):
    """Constant-speed stadium circuit with tangent turns and unwrapped yaw."""
    r, lo, hi = ROUTE["radius"], ROUTE["west"], ROUTE["east"]
    span, arc = hi-lo, pi*r
    length = 2*(span+arc)
    laps, s = divmod(ROUTE["start"]+seconds*length/ROUTE["seconds"], length)
    if s < span:
        x, dy, angle = lo+s, -r, 0.
    elif s < span+arc:
        angle = (s-span)/r
        x, dy = hi+r*sin(angle), -r*cos(angle)
    elif s < 2*span+arc:
        x, dy, angle = hi-(s-span-arc), r, pi
    else:
        angle = pi+(s-2*span-arc)/r
        x, dy = lo+r*sin(angle), -r*cos(angle)
    return Gf.Vec3d(x, ROUTE["y"]+dy, ROUTE["z"]), 360*laps+degrees(angle)


def mobile_position(index, sec):
    # Four promenade vehicles, two per curved residential road and three
    # offshore vessels. Each circuit closes in precisely one timeline loop.
    if index<4:
        p,_=patrol(sec+15*index)
        return tuple(p)
    if index<8:
        # A rounded return in arc-length coordinates, mapped onto the crescent.
        r=2.32
        d=197*radians(72)
        u=((sec/60+.5*(index%2)+.07*(index-4))%1)*2*(d+pi*r)
        if u<d:
            along,across=u,-r
        elif u<d+pi*r:
            t=(u-d)/r
            along,across=d+r*sin(t),-r*cos(t)
        elif u<2*d+pi*r:
            along,across=2*d+pi*r-u,r
        else:
            t=(u-2*d-pi*r)/r
            along,across=-r*sin(t),r*cos(t)
        angle=(1 if index<6 else -1)*(40+degrees(along/197))
        return (*coast(angle,33+across),1.056)
    t=2*pi*(sec/60+(index-8)/3+.08)
    return (101*cos(t),-155+43*sin(t),.084+.077*sin(9*t))


def motion_tracks():
    """Share a ten-Hz transform cache. USD and Three.js interpolate between knots."""
    out=[]
    for index in range(11):
        if index<8:
            bot=index in (5,7)
            key="PatrolBot" if bot else "Buggy"
            name="Autonomous_Resort_Buggy" if not index else ("Security_Bot_" if bot else "Resort_Buggy_")+f"{index+1:02d}"
        else:
            key,name="Cruiser",f"Offshore_Yacht_{index-7:02d}"
        poses=[]
        for j in range(601):
            t=j/10
            a,b=mobile_position(index,t-.004),mobile_position(index,t+.004)
            yaw=degrees(atan2(b[1]-a[1],b[0]-a[0]))+(90 if index>=8 else 0)
            if poses:
                yaw+=360*round((poses[-1][3]-yaw)/360)
            poses.append([round(c,5) for c in (*mobile_position(index,t),yaw)])
        out.append(dict(name=name,model=key,poses=poses))
    return out


def utility_paths():
    # Raised diagrams trace the common distribution spine and service drops.
    paths=[]
    def link(kind,points,rule=0):
        paths.append([kind,rule,[list(p) for p in points]])
    for kind,bus in (("solar",17),("cooling",4.6),("dewa",9)):
        start=(0,163,10.3) if kind=="cooling" else (0,178,5.1)
        link(kind,[start,(0,146,7),(0,127,bus),(0,108,bus),(0,93,73 if kind=="solar" else bus)])
        for s in (-1,1):
            link(kind,[(0,127,bus),(s*64,127,bus),(s*64,92,49 if kind=="solar" else bus)])
            link(kind,[(0,146,7),(s*39,146,6),(s*47,174,5)])
            arc=[(*coast(s*t,33),bus) for t in range(32,117,2)]
            link(kind,[(s*64,127,bus),*arc])
        for i,water,x,y,yaw,t in villa_sites():
            link(kind,[(*coast(t,33),bus),(x,y,10.6 if kind=="solar" else 3.7)],i)
    return paths


def inspection_views(stage):
    for key,(p,q) in VIEWS.items():
        eye,aim=Gf.Vec3d(*p),Gf.Vec3d(*q)
        cam=UsdGeom.Camera.Define(stage,"/World/"+key+"Cam")
        cam.CreateHorizontalApertureAttr(36)
        cam.CreateVerticalApertureAttr(22.5)
        cam.CreateFocalLengthAttr(25 if key in ("SolarCanopies","CoolingLoad","VillasADR","MarinaPier") else 27)
        cam.CreateClippingRangeAttr(Gf.Vec2f(.24,4900))
        place=cam.AddTransformOp()
        place.Set(Gf.Matrix4d().SetLookAt(eye,aim,Gf.Vec3d(0,0,1)).GetInverse())
        if key=="ESGValuation":
            for f in range(0,FPS*60+1,5):
                x,y=rotate(eye[0],eye[1],360*f/(FPS*60))
                place.Set(Gf.Matrix4d().SetLookAt(Gf.Vec3d(x,y,eye[2]),aim,Gf.Vec3d(0,0,1)).GetInverse(),f)
        cam.GetPrim().SetCustomDataByKey("aquafin:inspection",key)
    follow=UsdGeom.Camera.Define(stage,"/World/FollowBuggyCam")
    follow.CreateHorizontalApertureAttr(36)
    follow.CreateVerticalApertureAttr(22.5)
    follow.CreateFocalLengthAttr(24)
    follow.CreateClippingRangeAttr(Gf.Vec2f(.07,4800))
    place=follow.AddTransformOp()
    for f in range(0,FPS*60+1,2):
        pos,yaw=patrol(f/FPS)
        direction=Gf.Vec3d(cos(radians(yaw)),sin(radians(yaw)),0)
        eye=pos-6.6*direction+Gf.Vec3d(0,0,3.35)
        target=pos+2.6*direction+Gf.Vec3d(0,0,1.12)
        view=Gf.Matrix4d().SetLookAt(eye,target,Gf.Vec3d(0,0,1)).GetInverse()
        place.Set(view,f)
        if f==0:place.Set(view)
    # A stronger material on the asset root colors the existing instances.
    world=stage.GetDefaultPrim()
    palette=world.GetVariantSets().AddVariantSet("capitalView")
    palette.AddVariant("Natural")
    palette.AddVariant("Allocation")
    palette.SetVariantSelection("Allocation")
    with palette.GetVariantEditContext():
        for zone,swatch in zip(ZONES,("85afff","4de5b5","ffd070","fb887e")):
            mat=UsdShade.Material.Define(stage,"/World/Looks/Cost_"+zone)
            shader=UsdShade.Shader.Define(stage,mat.GetPath().AppendChild("Surface"))
            shader.CreateIdAttr("UsdPreviewSurface")
            shader.CreateInput("diffuseColor",Sdf.ValueTypeNames.Color3f).Set(linear(swatch))
            shader.CreateInput("emissiveColor",Sdf.ValueTypeNames.Color3f).Set(linear(swatch)*.21)
            shader.CreateOutput("surface",Sdf.ValueTypeNames.Token)
            mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),"surface")
            group=stage.GetPrimAtPath("/World/"+zone)
            assets=[group] if zone!=MARINA else [p for p in group.GetChildren() if
                  p.GetCustomDataByKey("aquafin:asset") in ("Retail","Boardwalk","Berth","Pier","Yacht","Superyacht","Cruiser","Buggy")]
            for asset in assets:
                UsdShade.MaterialBindingAPI.Apply(asset).Bind(mat,UsdShade.Tokens.strongerThanDescendants)
    palette.SetVariantSelection("Natural")
    # Native viewport overlays are opt-in. Select a flow on /World/Utilities.
    controller=UsdGeom.Xform.Define(stage,"/World/Utilities").GetPrim()
    vs=controller.GetVariantSets().AddVariantSet("flow")
    for kind,tint in (("Off",None),("solar",(1.,.64,.063)),("cooling",(.04,.85,1.)),("dewa",(.1,1.,.44))):
        vs.AddVariant(kind)
        vs.SetVariantSelection(kind)
        if tint is None: continue
        with vs.GetVariantEditContext():
            runs=[p for k,i,p in utility_paths() if k==kind and i<=A["villas"]]
            curve=UsdGeom.BasisCurves.Define(stage,"/World/Utilities/Distribution")
            curve.CreatePointsAttr([Gf.Vec3f(*p) for run in runs for p in run])
            curve.CreateCurveVertexCountsAttr([len(run) for run in runs])
            curve.CreateTypeAttr("linear")
            curve.CreateWidthsAttr([.91])
            curve.SetWidthsInterpolation(UsdGeom.Tokens.constant)
            curve.CreateDisplayColorAttr([Gf.Vec3f(*tint)])
    vs.SetVariantSelection("Off")


def financial_rows(a):
    n = a["villas"]
    rows = {}
    def record(group, unit, count, bill, sales, extra=0, credit=0):
        pct = a["solarSaving"] if a["solar"] else 0.
        recovered = bill*a["recovery"]
        solar = (bill-recovered)*a["coolingShare"]*pct
        ai = (bill-recovered-solar)*a["wasteShare"]*a["aiSaving"] if a["ai"] else 0.
        facility = a["fixedFacilities"]+n*a["villaFacilities"] if group == MARINA else 0.
        reduction = facility*a["fleetSaving"] if a["fleet"] else 0.
        uplift = (a["solarUplift"] if a["solar"] else 0.) + (a["aiUplift"] if a["ai"] else 0.)
        rows[group] = dict(unit_capex_aed=unit, unit_count=count, upgrade_capex_aed=extra,
                           annual_dewa_opex_aed=bill, solar_offset_pct=100*pct,
                           annual_hospitality_revenue_aed=round(sales,2),
                           carbon_credits_value_aed=credit, annual_dewa_savings_aed=round(recovered+solar+ai,2),
                           recovery_savings_aed=round(recovered,2), solar_savings_aed=round(solar,2),
                           ai_savings_aed=round(ai,2),
                           annual_facility_opex_aed=facility, annual_facility_savings_aed=reduction,
                           other_cost_pct=100*a["otherCostShare"], green_uplift_pct=100*uplift)
    record(HOTEL, a["towerCost"], 1, a["towerBill"], a["towerSales"])
    record(VILLAS, a["villaCost"], n, n*a["villaBill"], n*a["days"]*a["occupancy"]*a["adr"],
           a["canopyCost"]*n if a["solar"] else 0)
    record(PLANT, a["plantCost"], 1, a["plantBill"], 0,
           (a["solarCost"] if a["solar"] else 0)+(a["aiCost"] if a["ai"] else 0),
           a["carbon"] if a["solar"] else 0)
    record(MARINA, a["marinaCost"], 1, a["marinaBill"], a["marinaSales"],
           a["fleetCost"] if a["fleet"] else 0)
    return rows


def print_resort_financial_report(stage):
    """Read authoritative attributes only once per bookable asset group."""
    totals = dict(capex=0., dewa=0., facilities=0., sales=0., carbon=0., uplift=0., net=0.)
    print("\nAquaFin-USD | Executive Real Estate & ESG ROI Table | Illustrative AED")
    print("600 x 450 m  |  3 hotels  |  14 beachfront + 10 overwater villas  |  36 berths")
    print("Asset group                  CapEx      DEWA saved       Revenue        Credits")
    print("-"*79)
    found = set()
    for prim in stage.Traverse():
        if not prim.GetCustomDataByKey("aquafin:financial_group"):
            continue
        found.add(prim.GetName())
        def get(key):
            return prim.GetAttribute(key).Get()
        cap = get("unit_capex_aed")*get("unit_count")+get("upgrade_capex_aed")
        dewa, facility = get("annual_dewa_savings_aed"), get("annual_facility_savings_aed")
        sales, credits = get("annual_hospitality_revenue_aed"), get("carbon_credits_value_aed")
        totals["capex"] += cap
        totals["dewa"] += dewa
        totals["facilities"] += facility
        totals["sales"] += sales
        totals["carbon"] += credits
        totals["uplift"] += cap*get("green_uplift_pct")/100
        totals["net"] += (sales*(1-get("other_cost_pct")/100) - get("annual_dewa_opex_aed")
                          + dewa - get("annual_facility_opex_aed") + facility + credits)
        print(f"{prim.GetName():<23} {cap:>11,.0f} {dewa:>15,.0f} {sales:>13,.0f} {credits:>14,.0f}")
    if found != set(ZONES):
        raise ValueError("Missing or unexpected AquaFin financial groups: "+str(found))
    totals["payback"] = totals["capex"]/totals["net"] if totals["net"]>0 else math.inf
    print("-"*79)
    for label, key in [("Total Development CapEx", "capex"),
                       ("Annual DEWA Energy & Water OpEx Savings", "dewa"),
                       ("Annual Facility OpEx Savings", "facilities"),
                       ("Projected Annual Hospitality Revenue", "sales"),
                       ("Annual Carbon Credits", "carbon"),
                       ("Green Financing Valuation Uplift", "uplift"),
                       ("Annual Net Operating Cash Flow", "net")]:
        print(f"{label:<45} AED {totals[key]:>16,.2f}")
    print(f"Net Payback Period (Years)                       {totals['payback']:>16.2f}")
    print("Model assumptions: ADR AED 28,700 at 78% occupancy. Base recovery saves 30% of gross utilities.")
    print("Solar offsets 34% of residual cooling. AI saves 24% of remaining 45% waste share.")
    print("Simple payback excludes valuation uplift, financing, taxes and discounting.\n")
    return totals


def linear(swatch):
    def channel(i):
        v = int(swatch[i:i+2],16)/255
        return v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4
    return Gf.Vec3f(*(channel(i) for i in (0,2,4)))


# Physical texture widths and heights in metres. Keep albedo, normal and
# linear microsurface data together so the browser and RTX use one palette.
MAPS = ROOT/"Materials"
SURFACES = {}


def finish(name, swatch, rough, texture, width, height, bump, metal=0., spread=.3):
    MATS[name]=(swatch,rough,metal,0.)
    SURFACES[name]=(texture,width,height,bump,spread)


# Three.js uses its own procedural Gulf shader. RTX uses these seamless wave maps.
finish("Sea","104e62",.13,"Tide",41,36,.109,.086,.096)
finish("Lagoon","53c9cc",.098,"Tide",5.8,5.1,.063,.043,.075)
finish("Sand","dcbd99",.86,"Strand",11,11,.28,spread=.18)
finish("TidalSand","c6a47e",.58,"Strand",11,11,.25,spread=.23)
finish("WetSand","a78f70",.26,"Strand",11,11,.19,spread=.21)
finish("Grass","508137",.91,"Verdure",13,13,.34,spread=.12)
finish("Lawn","306437",.913,"Verdure",10,10,.28,spread=.12)
MATS.update({"LeafLight":("79933d",.87,0,0),"LeafMid":("426d25",.81,0,0),
             "Leaves":("184726",.81,0,0),"Shade":("123c28",.76,0,0),
             "Palm":("246331",.72,0,0),"Frond":("638930",.77,0,0),
             "Teak":("bc8153",.52,0,0),"Timber":("956240",.64,0,0),
             "Limestone":("d1bda1",.69,0,0),"Tile":("349ca9",.22,.11,0),
             "Glass":("215364",.172,.41,0),"ReefGlass":("418e8f",.161,.43,0)})
finish("Coquina","d2c3b1",.622,"Travertine",2.74,1.76,.264)
finish("PalmBark","75604b",.786,"Walnut",.637,.652,.37)
finish("SunCloth","f4eee1",.785,"Broadcloth",.862,.862,.34)
finish("DeckOak","966446",.466,"Oak",.812,2.941,.266)
finish("PaleTeak","c08759",.391,"Oak",.671,2.691,.205)
finish("PearlStone","f3ede1",.561,"Travertine",2.938,1.952,.169)
MATS.update({"QuayStone":("b6b5ab",.66,.034,0),"CoastPine":("587370",.83,.016,0),
             "HarbourBlue":("5b7b8a",.257,.315,0),"HarbourShade":("405f73",.44,.13,0),
             "HarbourSand":("b19e8a",.549,.18,0),"HarbourPearl":("bfc0ba",.458,.161,0),
             "HarbourSteel":("7494a4",.323,.324,0),"PoolGrout":("99c9c5",.196,.074,0)})
finish("MarineTeak","b38b64",.449,"Oak",1.026,2.682,.203)
MATS.update({"PearlHull":("eff4f7",.196,.165,0),"MarineGlass":("0e2234",.092,.305,0),
             "BootStripe":("102336",.195,.317,0),"MarineSteel":("b2c2cb",.186,.76,0),
             "DeckSeam":("4d382d",.662,.08,0)})
finish("FeatureStone","fbfdff",.102,"Statuario",2.75,4.09,.022,spread=.062)
finish("Calacatta","fcfdff",.088,"Statuario",2.91,2.91,.021,spread=.056)
finish("BathStone","fcfdff",.057,"Statuario",2.18,2.18,.016,.027,.028)
finish("Basalt","352924",.215,"Emperador",1.61,1.61,.11,spread=.18)
finish("Travertine","cbb9a0",.38,"Travertine",2.11,2.11,.24)
finish("Stucco","f2eae0",.81,"Plaster",1.44,1.44,.126)
finish("Parquet","b58867",.306,"Oak",.826,2.44,.305,spread=.255)
finish("Oak","a9714f",.352,"Oak",1.12,1.62,.27)
finish("DarkOak","5e3b29",.348,"Walnut",1.48,1.09,.32)
finish("Deco","76503a",.359,"Oak",1.06,1.22,.26)
finish("WalnutSilk","965b39",.356,"Walnut",1.58,1.39,.31)
finish("Espresso","211d1a",.271,"Walnut",1.86,1.45,.13)
finish("Blackwood","362e2a",.312,"Oak",.777,1.571,.175)
finish("Raffia","a46e52",.725,"Linen",.735,.734,.61)
finish("Dune","ad8c72",.783,"Herringbone",.523,.525,.46)
finish("Cognac","d78452",.482,"Hide",.431,.431,.42)
finish("Seafoam","4c7977",.658,"Hide",.402,.402,.46)
finish("Biscuit","d9c3ab",.784,"Linen",.483,.481,.46)
finish("Parchment","f0e3d5",.797,"Linen",.486,.487,.36)
finish("Velvet","145650",.782,"Velour",.461,.461,.48)
finish("SeaSilk","7caaa4",.799,"Velour",.344,.344,.373)
finish("Bolster","ba8062",.746,"Herringbone",.339,.339,.43)
finish("Weave","b9a084",.949,"Herringbone",.912,.912,.698,spread=.15)
finish("Suede","ccb395",.849,"Velour",.51,.51,.55)
finish("Towel","fcf8ef",.821,"Broadcloth",.356,.356,.42)
finish("Sheets","fffcf7",.757,"Broadcloth",.421,.421,.299)
finish("Wine","963929",.735,"Velour",.431,.431,.47)
finish("Curtain","c9b59f",.813,"Linen",.466,.466,.393)
finish("Welt","ac957c",.802,"Linen",.493,.493,.35)
MATS.update({
    "ShowerGlass":("eefbff",.019,0,0), "BrushedGold":("edc990",.227,.58,.124),
    "Crystal":("d7f3ff",.042,.04,0), "AlloyCutlery":("e0e0db",.178,.91,0),
    "Enamel":("fffcfa",.136,.043,0), "SatinGold":("e4b576",.193,.86,0),
    "Brass":("c0965c",.253,.801,0), "BronzedMirror":("d7b880",.095,.905,0),
    "Mirror":("e7f3f1",.047,.98,0), "Stem":("416037",.712,0,0),
    "OrchidRose":("95204c",.637,.014,0), "OrchidBlush":("dc5297",.731,0,0),
    "Milk":("fffaef",.624,0,0), "Magenta":("681131",.653,0,0),
    "PalmShadow":("243922",.758,0,0), "Sage":("68754a",.715,0,0),
    "Halo":("fff3cf",.2,.04,5.64),
    "LampShell":("ffd99d",.267,.047,1.71), "LampEdge":("ffe8bc",.32,.017,2.23),
    "Vein":("bcae97",.53,.02,0), "SpaWater":("7fc2c2",.091,.27,.011),
})



finish("SilkOak","deceba",.32,"Oak",1.512,2.067,.14)
finish("Quilt","b9ab9d",.703,"Herringbone",.33,.35,.42)
for tone,swatch in (("Mist","d9d5cc"),("Oat","c4bdb2"),("Ivory","e1ddd6"),("Stone","a49c93")):
    finish("Plaid"+tone,swatch,.79,"Herringbone",.519,.51,.41)
finish("Chalk","fbf7ee",.734,"Broadcloth",.313,.387,.372)
finish("Indigo","2b4657",.641,"Velour",.456,.453,.318)
finish("Wool","dbd3c7",.96,"Herringbone",.732,.688,.53)
finish("CoralStucco","e19978",.682,"Plaster",9,8,.14)
finish("RoseStone","efc299",.633,"Travertine",8,7,.139)
finish("PoolRipple","50cfde",.093,"Tide",3.5,4.5,.082,.11,.064)
MATS.update({
 "SatinRail":("94a6ad",.395,.54,0),"SailSilk":("edf1ef",.45,.081,0),
 "SailBlue":("18506a",.234,.335,0),
 "Polar":("f8f9fa",.183,.109,0),"PoolGlass":("60dfea",.044,.18,.154),
 "LightWash":("ffbb81",.34,.03,.298),"StepLED":("ffca83",.194,.027,3.41),
 "IceLED":("b8f8ff",.15,.077,3.19),"IceGlass":("8cdee7",.094,.392,.33),
 "PoolLiner":("2a9db6",.227,.13,.219),"Lemon":("ffcc23",.43,.08,0),
 "Lime":("c2d53a",.46,0,0),"Patina":("294c51",.381,.416,0),
 "LagoonPane":("41778a",.157,.36,.06),"LagoonShade":("142c3b",.168,.32,0),
 "Vault":("ac6757",.669,.03,0),"SeaCurtain":("698188",.346,.263,0),
 "NightSuite":("c6a07d",.423,.174,.23),"Balcony":("576d72",.197,.27,.038),
 "Spandrel":("1c2130",.484,.16,0),"Glint":("f4ffff",.123,.355,.41),
 "Pewter":("809eab",.214,.183,0),"Cetacean":("506b78",.236,.069,0),
 "PearlBelly":("d8e1db",.334,.084,0),"BlueBack":("18607b",.22,.46,0),
 "FinGold":("e1b952",.323,.171,0)})

def map_uv(points,ix,m):
    # Face-varying planar projections preserve crisp corners without changing
    # the surface normals, even on material-batched furniture and wall returns.
    name,w,h,_,_=SURFACES[m]
    coords=[]
    for j in range(0,len(ix),3):
        a,b,c=(points[i] for i in ix[j:j+3])
        n=Gf.Cross(b-a,c-a)
        axis=max(range(3),key=lambda k:abs(n[k]))
        for v in (a,b,c):
            u,t=v[1 if axis==0 else 0],v[1 if axis==2 else 2]
            if m=="Parquet":
                # Random starting height per plank; consistent down its length.
                u+=.22*math.floor((a[0]+b[0]+c[0])/.66)*.367
                t+=.41*math.floor((a[0]+b[0]+c[0])/.66)
            coords.append(Gf.Vec2f(u/w,t/h))
    return Vt.Vec2fArray(coords)


def bind_surface_maps(stage,path,shader,name,rgb):
    texture,_,_,_,spread=SURFACES[name]
    reader=UsdShade.Shader.Define(stage,path+"/Coordinates")
    reader.CreateIdAttr("UsdPrimvarReader_float2")
    reader.CreateInput("varname",Sdf.ValueTypeNames.String).Set("st")
    uv=reader.CreateOutput("result",Sdf.ValueTypeNames.Float2)
    if texture=="Tide":
        # One complete repeat over the same loop as the fleet and camera.
        drift=UsdShade.Shader.Define(stage,path+"/Drift")
        drift.CreateIdAttr("UsdTransform2d")
        drift.CreateInput("in",Sdf.ValueTypeNames.Float2).ConnectToSource(uv)
        offset=drift.CreateInput("translation",Sdf.ValueTypeNames.Float2)
        offset.Set(Gf.Vec2f(0,0))
        offset.Set(Gf.Vec2f(0,0),0)
        offset.Set(Gf.Vec2f(0,1),FPS*ROUTE["seconds"])
        uv=drift.CreateOutput("result",Sdf.ValueTypeNames.Float2)
    def source(suffix,scale,bias,color=False):
        tex=UsdShade.Shader.Define(stage,path+"/"+suffix.title()+"Map")
        tex.CreateIdAttr("UsdUVTexture")
        tex.CreateInput("file",Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath("./Materials/"+texture+"_"+suffix+".jpg"))
        tex.CreateInput("st",Sdf.ValueTypeNames.Float2).ConnectToSource(uv)
        tex.CreateInput("sourceColorSpace",Sdf.ValueTypeNames.Token).Set("sRGB" if color else "raw")
        for k in ("wrapS","wrapT"):
            tex.CreateInput(k,Sdf.ValueTypeNames.Token).Set("repeat")
        tex.CreateInput("scale",Sdf.ValueTypeNames.Float4).Set(Gf.Vec4f(*scale,1))
        tex.CreateInput("bias",Sdf.ValueTypeNames.Float4).Set(Gf.Vec4f(*bias,0))
        tex.CreateInput("fallback",Sdf.ValueTypeNames.Float4).Set(
            Gf.Vec4f(.456,.456,.456,1) if color else Gf.Vec4f(.5,.5,1,1))
        if suffix=="rough":
            return tex.CreateOutput("r",Sdf.ValueTypeNames.Float)
        return tex.CreateOutput("rgb",Sdf.ValueTypeNames.Float3)
    if name=="Sea":
        # Sample the sediment field in world space. Only the normal and
        # microsurface maps drift, keeping the breakers tied to the beach.
        shelf=UsdShade.Shader.Define(stage,path+"/Seabed")
        shelf.CreateIdAttr("UsdUVTexture")
        shelf.CreateInput("file",Sdf.ValueTypeNames.Asset).Set(Sdf.AssetPath("./Materials/Shelf_base.jpg"))
        st=UsdShade.Shader.Define(stage,path+"/DepthUV")
        st.CreateIdAttr("UsdTransform2d")
        st.CreateInput("in",Sdf.ValueTypeNames.Float2).ConnectToSource(reader.GetOutput("result"))
        st.CreateInput("scale",Sdf.ValueTypeNames.Float2).Set(Gf.Vec2f(41/1200,36/1200))
        st.CreateInput("translation",Sdf.ValueTypeNames.Float2).Set(Gf.Vec2f(.5,.5))
        shelf.CreateInput("st",Sdf.ValueTypeNames.Float2).ConnectToSource(st.CreateOutput("result",Sdf.ValueTypeNames.Float2))
        # Attenuate seabed return as skylight reflections become more visible.
        shelf.CreateInput("scale",Sdf.ValueTypeNames.Float4).Set(Gf.Vec4f(.678,.668,.754,1.))
        shelf.CreateInput("sourceColorSpace",Sdf.ValueTypeNames.Token).Set("sRGB")
        for k in ("wrapS","wrapT"):
            shelf.CreateInput(k,Sdf.ValueTypeNames.Token).Set("clamp")
        base=shelf.CreateOutput("rgb",Sdf.ValueTypeNames.Float3)
    else:
        base=source("base",tuple(rgb/.456411),(0,0,0),True)
    # Use the same tangent-space amplitude controls as the live web materials.
    # Preserve the normal's Z component while scaling only its lateral slope.
    unit=dict(Tide=.16,Strand=.38,Verdure=.74,Statuario=.082,Emperador=.128,Travertine=.22,
              Oak=.30,Walnut=.285,Broadcloth=.32,Linen=.445,Herringbone=.53,Velour=.53,Hide=.42,Plaster=.135)
    strength=SURFACES[name][3]/unit[texture]
    if name=="Lagoon":strength=.58
    norm=source("normal",(2*strength,2*strength,2),(-strength,-strength,-1))
    rough=source("rough",(spread,)*3,(MATS[name][1]-spread*.5,)*3)
    shader.GetInput("diffuseColor").ConnectToSource(base)
    shader.CreateInput("normal",Sdf.ValueTypeNames.Normal3f).ConnectToSource(norm)
    shader.GetInput("roughness").ConnectToSource(rough)


def coast_light_probe():
    """Linear, Z-up daylight illumination. Package the light field with the stage.
    The narrow solar disk is supplied by the separate shadow-casting key.
    """
    path=MAPS/"GulfDaylight.hdr"
    if path.is_file():
        return
    width,height=1024,512
    raw=bytearray(("#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y %d +X %d\n"%(height,width)).encode())
    for y in range(height):
        lat=pi*(.5-(y+.5)/height)
        z=sin(lat)
        above=max(0.,z)
        haze=math.exp(-above*6.84)
        # Pale sunlit sand and sea contribute a cool, dim ground bounce.
        bounce=1-.826*min(1.,max(0.,-z*3.71))
        bands=[bytearray() for k in range(4)]
        for x in range(width):
            az=2*pi*((x+.5)/width-.5)
            u,v=cos(lat)*sin(az),cos(lat)*cos(az)
            sun=max(0.,-.493*u-.679*v+.544*z)
            cirrus=sin(46*u+29*v+4*sin(12*v-8*z)+2.1*sin(29*z+6*u))
            cloud=.191*min(1.,above*8)*max(0.,.89*sin(13*z+2*u-6*v+cirrus*.206)+.21*cirrus)**3
            airglow=.347*sun**7+1.91*sun**98
            channels=(.327+.831*haze+cloud+airglow,
                      .714+.622*haze+cloud+.817*airglow,
                      1.397+.129*haze+cloud+.563*airglow)
            power=math.frexp(max(channels)*bounce)[1]
            gain=2**(8-power)*bounce
            for c in range(3):bands[c].append(min(255,int(channels[c]*gain)))
            bands[3].append(power+128)
        raw.extend((2,2,width>>8,width&255))
        for band in bands:
            for i in range(0,width,128):
                raw.append(128)
                raw.extend(band[i:i+128])
    path.write_bytes(raw)


def material_files():
    yield MAPS/"GulfDaylight.hdr"
    names={x[0] for x in SURFACES.values()}
    for key in sorted(names):
        for suffix in ("base","normal","rough"):
            yield MAPS/(key+"_"+suffix+".jpg")
    yield MAPS/"Shelf_base.jpg"
    yield MAPS/"Seaview.hdr"


def package_stage(stage):
    # The first entry is a compact crate. Every asset is relative to its root.
    import tempfile
    package=FILE.with_suffix(".usdz")
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        crate=Path(temp)/(FILE.stem+".usdc")
        stage.GetRootLayer().Export(str(crate))
        with Usd.ZipFileWriter.CreateNew(str(Path(temp)/package.name)) as pack:
            pack.AddFile(str(crate),crate.name)
            for tex in material_files():
                pack.AddFile(str(tex),"Materials/"+tex.name)
        (Path(temp)/package.name).replace(package)
    print("Packaged",package)


def materials(stage):
    UsdGeom.Scope.Define(stage, "/World/Looks")
    lib = {}
    for name, (hex_code, roughness, metal, intensity) in MATS.items():
        path = "/World/Looks/"+name
        mat = UsdShade.Material.Define(stage,path)
        shader = UsdShade.Shader.Define(stage,path+"/Surface")
        shader.CreateIdAttr("UsdPreviewSurface")
        rgb = linear(hex_code)
        shader.CreateInput("diffuseColor", Sdf.ValueTypeNames.Color3f).Set(rgb)
        shader.CreateInput("metallic", Sdf.ValueTypeNames.Float).Set(float(metal))
        shader.CreateInput("roughness", Sdf.ValueTypeNames.Float).Set(float(roughness))
        if name in SURFACES:
            bind_surface_maps(stage,path,shader,name,rgb)
        if name in ("ClearPane","SmartGlass","Crystal","ShowerGlass","MarineGlass","PoolGlass"):
            shader.CreateInput("opacity", Sdf.ValueTypeNames.Float).Set(
                {"PoolGlass":.39,"ClearPane":.061,"Crystal":.12,"MarineGlass":.226,"SmartGlass":.147,"ShowerGlass":.035}[name])
            shader.CreateInput("ior", Sdf.ValueTypeNames.Float).Set(1.18 if name=="ShowerGlass" else 1.49)
        if name in ("Polar","Calacatta","BathStone","FeatureStone","PearlHull","MarineTeak","MarineSteel"):
            # Fine polished top coat. Keep the stone, timber and hull substrates.
            gloss=dict(Polar=.48,Calacatta=.182,BathStone=.211,FeatureStone=.127,PearlHull=.325,MarineTeak=.102,MarineSteel=.062)
            shader.CreateInput("clearcoat",Sdf.ValueTypeNames.Float).Set(gloss[name])
            shader.CreateInput("clearcoatRoughness",Sdf.ValueTypeNames.Float).Set(.18 if name=="MarineTeak" else .093)
        if intensity:
            shader.CreateInput("emissiveColor", Sdf.ValueTypeNames.Color3f).Set(rgb*intensity)
        shader.CreateOutput("surface", Sdf.ValueTypeNames.Token)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
        lib[name] = mat
    return lib


def author_meshes(stage, path, model, library):
    for m, (xyz, indices) in model.items():
        mesh = UsdGeom.Mesh.Define(stage, path+"/"+m)
        points = Vt.Vec3fArray([Gf.Vec3f(*xyz[j:j+3]) for j in range(0,len(xyz),3)])
        mesh.CreatePointsAttr(points)
        if m in SURFACES:
            st=UsdGeom.PrimvarsAPI(mesh).CreatePrimvar("st",Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.faceVarying)
            coords=map_uv(points,indices,m)
            # Preserve every seam at the original UV precision. Index repeated
            # corners on the detailed yacht and the new waterfront facades.
            if len(coords)>1800 and ("/Yacht_" in path or "/Context/" in path or path.endswith("/Interior/Cabins")):
                unique={}
                corners=[unique.setdefault((uv[0],uv[1]),len(unique)) for uv in coords]
                if len(unique)*3<len(coords)*2:
                    st.Set(Vt.Vec2fArray([Gf.Vec2f(*uv) for uv in unique]))
                    st.SetIndices(Vt.IntArray(corners))
                else:st.Set(coords)
            else:st.Set(coords)
        if m in SOFT_SURFACES:
            mesh.CreateNormalsAttr(smooth_normals(points,indices))
            mesh.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
        mesh.CreateFaceVertexCountsAttr(Vt.IntArray([3]*(len(indices)//3)))
        mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(indices))
        mesh.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(points))
        mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
        mesh.CreateDoubleSidedAttr(True)
        mesh.CreateDisplayColorAttr([linear(MATS[m][0])])
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(library[m])


def lights_and_camera(stage):
    UsdGeom.Scope.Define(stage, "/World/Lighting")
    sky = UsdLux.DomeLight.Define(stage, "/World/Lighting/Golden_Hour_Dome")
    sky.CreateTextureFormatAttr("latlong")
    sky.CreateTextureFileAttr(Sdf.AssetPath("./Materials/GulfDaylight.hdr"))
    sky.CreateColorAttr(Gf.Vec3f(.938,.979,1.))
    sky.CreateIntensityAttr(469)
    sun = UsdLux.DistantLight.Define(stage, "/World/Lighting/Setting_Sun")
    sun.CreateColorAttr(Gf.Vec3f(1.,.865,.704))
    sun.CreateIntensityAttr(1850)
    sun.CreateAngleAttr(1.27)
    sun.AddRotateXYZOp().Set(Gf.Vec3f(57,0,-36))
    UsdLux.ShadowAPI.Apply(sun.GetPrim()).CreateShadowEnableAttr(True)
    camera = UsdGeom.Camera.Define(stage, "/World/RenderCam")
    camera.CreateProjectionAttr(UsdGeom.Tokens.perspective)
    camera.CreateExposureAttr(AERIAL_EV)
    eye, target = Gf.Vec3d(105,-610,560), Gf.Vec3d(0,0,6)
    view = Gf.Matrix4d().SetLookAt(eye,target,Gf.Vec3d(0,0,1))
    camera.AddTransformOp().Set(view.GetInverse())
    camera.CreateHorizontalApertureAttr(36)
    camera.CreateVerticalApertureAttr(22.5)
    camera.CreateFocalLengthAttr(34.1)
    camera.CreateFocusDistanceAttr((eye-target).GetLength())
    camera.CreateClippingRangeAttr(Gf.Vec2f(.12,4800))
    stage.GetRootLayer().customLayerData = {
        "cameraSettings": {"boundCamera":"/World/RenderCam",
                           "Perspective":{"position":eye,"target":target}},
        "project": TITLE, "financialBasis":"Illustrative AED per year. Net zero is a design goal."}


def room_stage(stage, models, library):
    """Author walkable interiors under the original financial groups."""
    settings = {}
    camera_specs = [("HotelLobbyCam","Atrium",[-3.75,.53,1.7],[7,.53,3.1],17),
                    *[(cam,"Yacht",[*d["start"],z+1.7],
                         [d["start"][0]+3*sin(d["yaw"]),d["start"][1]+3*cos(d["yaw"]),z+1.7+3*math.tan(d["pitch"])],16)
                      for cam,d,z in zip(YACHT_CAMS,YACHT_DECKS,DECK_Z)],
                    ("VillaLivingCam","Retreat",[1.83,1.78,1.7],[-1.19,-1.09,.78],16),
                    ("OceanDiningCam","Ocean",[-7.29,6.326,1.7],[-7.594,1.33,.45],16),
                    ("VillaTwinCam","Guest",[2.698,2.477,1.7],[-1.268,-.566,.817],16),
                    ("MarbleBathCam","Guest",[.59,4.825,1.7],[-2.513,3.589,.739],16),
                    ("AquariumSpaCam","Spa",[.612,2.619,1.7],[.908,-.87,1.137],16),
                    ("VillaSuiteCam","Retreat",[1.56,2.63,1.7],[-.78,4.82,1.13],16)]
    for name,room,eye,aim,lens in camera_specs:
        base=Gf.Vec3d(*ROOMS[room]["xyz"])
        if room in ("Ocean","Guest","Spa"):
            point=ROOMS[room]["bath"] if name=="MarbleBathCam" else ROOMS[room]
            x,y=point["start"]
            heading,pitch=point["yaw"],point["pitch"]
            eye=[x,y,1.7]
            aim=[x+3*sin(heading)*cos(pitch),y+3*cos(heading)*cos(pitch),1.7+3*sin(pitch)]
        camera=UsdGeom.Camera.Define(stage,"/World/"+name)
        camera.CreateHorizontalApertureAttr(36)
        camera.CreateVerticalApertureAttr(22.5)
        camera.CreateFocalLengthAttr(lens)
        camera.CreateClippingRangeAttr(Gf.Vec2f(.035,4400))
        camera.CreateFocusDistanceAttr((Gf.Vec3d(*eye)-Gf.Vec3d(*aim)).GetLength())
        view=Gf.Matrix4d().SetLookAt(base+Gf.Vec3d(*eye),base+Gf.Vec3d(*aim),Gf.Vec3d(0,0,1))
        camera.AddTransformOp().Set(view.GetInverse())
    for room,cfg in ROOMS.items():
        parent=cfg["parent"]
        if room=="Spa":
            sf=UsdGeom.Xform.Define(stage,parent)
            sf.AddTranslateOp().Set(Gf.Vec3d(*cfg["xyz"]))
        path=parent+("/Guest_Floor" if room=="Guest" else "/Interior")
        base=UsdGeom.Xform.Define(stage,path)
        base.AddTranslateOp().Set(Gf.Vec3d(0,3.48 if room=="Guest" else 0,cfg.get("offset",.52 if room=="Atrium" else .445)))
        base.GetPrim().SetDocumentation("Use the smartRoom variant for occupancy control and dimming." if "entrance" in cfg else "Walkthrough at 1.7 m above the finished floor.")
        shapes=UsdGeom.Scope.Define(stage,path+"/Collision").GetPrim()
        bounds=cfg["bounds"]
        # For the vessel the walk controller resolves the three local floor plans
        # and interpolates stair heights. No solid collider across the stair voids.
        for i,(x1,x2,y1,y2) in enumerate([] if room=="Yacht" else [bounds]+cfg["blocks"]):
            floor=i==0
            coll=UsdGeom.Cube.Define(stage,str(shapes.GetPath())+("/Floor" if floor else f"/Fixture_{i:02d}"))
            coll.CreateSizeAttr(1.)
            coll.AddTranslateOp().Set(Gf.Vec3d(.5*(x1+x2),.5*(y1+y2),-.05 if floor else .43))
            coll.AddScaleOp().Set(Gf.Vec3f(x2-x1,y2-y1,.1 if floor else .86))
            coll.CreateVisibilityAttr(UsdGeom.Tokens.invisible)
            UsdPhysics.CollisionAPI.Apply(coll.GetPrim())
        lights=[]
        lamp_path=path
        if room=="Yacht":
            lamp_path=path+"/Lighting"
            UsdGeom.Xform.Define(stage,lamp_path)
        fixtures={"Retreat":[(-1.51,.3,2.04),(1.82,.56,2.21),(-2.27,4.83,1.52),(.71,4.83,1.52)],
                  "Yacht":[(-.632,3.819,4.396),(1.103,1.753,4.637),(-.55,-1.251,4.586),
                            (.45,-6.272,2.051),(-.27,4.593,2.111)],
                  "Atrium":[(2,.52,4.35),(1.87,3.18,3.57),(6.1,3.03,4.36),(7.4,-.531,5.08),
                             (-8,1.16,3.18),(-2.29,.159,3.05),(2.82,-2.424,3.51)],
                  "Ocean":[(-8.88,3.42,2.17),(-4.4,1.92,2.13),(-7.89,-.33,2.18)],
                  "Guest":[(-3,.75,1.46),(1.19,1.46,2.17),(-1.44,4.46,2.686),(.66,4.55,2.689)],
                  "Spa":[(.73,.47,2.54),(-1.299,-3.17,3.164),(2.12,-3.32,3.164)]}[room]
        for i,xyz in enumerate(fixtures):
            light=UsdLux.SphereLight.Define(stage,lamp_path+f"/Warm_Light_{i+1:02d}")
            light.AddTranslateOp().Set(Gf.Vec3d(*xyz))
            # Larger emitters soften shadows and compensate for the bright gulf
            # beyond the windows. Both variants use the same exposure scale.
            daylight=room=="Guest" and i>=2
            light.CreateColorAttr(Gf.Vec3f(1,.986,.971) if daylight else Gf.Vec3f(1,.847,.707))
            light.CreateRadiusAttr(.043 if daylight else .105 if room=="Spa" and i else dict(Atrium=.57,Ocean=.451,Guest=.294,Spa=.402,Yacht=.284).get(room,.311))
            light.CreateExposureAttr(dict(Atrium=2.6,Ocean=2.6,Guest=2.3,Spa=2.35).get(room,2.67))
            light.CreateSpecularAttr(.009 if room!="Spa" else 0.)
            light.CreateIntensityAttr()
            lights.append(light)
        # Large soft sources approximate diffuse bounce from the pale ceilings
        # and daylight admitted by the glazing. They carry no specular image.
        bounce={
            "Yacht":[(0,3.641,4.818,3.773,3.614,519),(0,-1.97,4.829,3.568,5.195,424),
                     (0,-6.365,2.39,2.896,2.16,656),(-.35,-1.668,2.365,2.19,4.04,435),
                     (0,4.912,2.392,3.75,3.98,576),(0,.633,7.41,3.41,4.249,209)],
            "Atrium":[(-1.7,.53,5.58,5.68,6.32,477),(5.92,.36,5.43,6.97,6.1,529)],
            "Retreat":[(-.34,.177,2.345,5.73,2.49,404),(.24,3.52,2.334,3.98,1.56,391)],
            "Ocean":[(-7.936,5.437,2.491,5.74,2.07,730),(-4.783,-.73,2.54,6.08,2.41,745)],
            "Guest":[(-.721,1.22,2.538,5.43,2.39,699),(-.039,4.168,2.602,5.96,1.87,1364),
                     (-2.612,4.69,2.597,1.038,1.24,2250),(-3.287,4.686,1.461,.156,.962,1162),
                     *[(-2.189,3.497,z,.17,.411,744) for z in (1.255,1.692,2.144)],
                     (-.942,3.563,.306,1.904,.272,1375),
                     (-2.149,4.671,1.339,1.941,1.343,1754),(-3.232,4.683,1.226,.421,.905,1340),
                     (-.952,3.227,1.82,1.86,1.075,565)],
            "Spa":[(.418,1.15,2.924,4.811,2.174,732),(-2.12,2.43,2.86,3.09,1.35,571),
                   (.15,-3.138,3.23,7.91,.71,2170),(-3.885,3.213,2.596,1.23,1.029,1483)]

        }
        for j,(x,y,z,w,h,lux) in enumerate(bounce[room]):
            light=UsdLux.RectLight.Define(stage,lamp_path+f"/Indirect_{j+1:02d}")
            light.AddTranslateOp().Set(Gf.Vec3d(x,y,z))
            if room=="Guest" and j in (8,9):
                # Light the stone from inside the glass enclosure, including its recessed shelf.
                light.AddRotateYOp().Set(90.)
            if room=="Guest" and j==10:
                light.AddRotateXOp().Set(90.)
            light.CreateWidthAttr(w)
            light.CreateHeightAttr(h)
            light.CreateColorAttr(Gf.Vec3f(.876,.925,1.) if room=="Ocean" else Gf.Vec3f(1.,.952,.902))
            if room=="Guest" and j in (1,2):
                light.GetColorAttr().Set(Gf.Vec3f(1.,.984,.965))
            if room=="Guest" and j in (3,4,5,6,9,10):
                light.GetColorAttr().Set(Gf.Vec3f(1.,.861,.704))
            if room=="Spa" and j==2:
                light.GetColorAttr().Set(Gf.Vec3f(.28,.823,1.))
            light.CreateSpecularAttr((.036 if j>=8 else .52) if room=="Guest" and j else .032)
            if room in ("Yacht","Retreat","Ocean","Atrium") or room=="Guest" and j==0:
                light.GetColorAttr().Set(Gf.Vec3f(.935,.963,1.))
            light.CreateIntensityAttr(lux*dict(Yacht=1.21,Retreat=1.1,Ocean=1.05,Guest=1.026).get(room,1.))
            UsdLux.ShadowAPI.Apply(light.GetPrim()).CreateShadowEnableAttr(True)
        settings[room]=dict(path=path,lights=lights,curtains=[])
    for room,name,key,pos,yaw,part,sign in furnishings():
        rec=settings[room]
        path=rec["path"]+"/"+name
        xf=UsdGeom.Xform.Define(stage,path)
        move,turn=xf.AddTranslateOp(),xf.AddRotateZOp()
        if part!="curtain":
            move.Set(Gf.Vec3d(*pos))
        turn.Set(yaw)
        author_meshes(stage,path,models[key],library)
        if part=="lift":
            # The ceiling fixture inherits the car transform, including during travel.
            lamp=UsdLux.RectLight.Define(stage,path+"/Cabin_Light")
            lamp.AddTranslateOp().Set(Gf.Vec3d(4.38,1.33,2.279))
            lamp.CreateWidthAttr(1.13)
            lamp.CreateHeightAttr(1.788)
            lamp.CreateIntensityAttr(1395)
            lamp.CreateColorAttr(Gf.Vec3f(1.,.899,.792))
            lamp.CreateSpecularAttr(.08)
            UsdLux.ShadowAPI.Apply(lamp.GetPrim()).CreateShadowEnableAttr(True)
        elif part=="manta":
            for f in [None]+list(range(0,60*FPS+1,6)):
                p,angle=ray_pose((f or 0)/FPS,sign)
                when=Usd.TimeCode.Default() if f is None else Usd.TimeCode(f)
                move.Set(Gf.Vec3d(*p),when)
                turn.Set(angle,when)
        elif part=="robot":
            xf.GetPrim().SetCustomDataByKey("aquafin:role","Autonomous hospitality concierge")
            for f in [None]+list(range(0,60*FPS+1,2)):
                p,angle=robot_pose((f or 0)/FPS)
                when=Usd.TimeCode.Default() if f is None else Usd.TimeCode(f)
                move.Set(Gf.Vec3d(*p),when)
                turn.Set(angle,when)
        elif part=="slide":
            # Two glass leaves slide past the fixed panes. Default pose is open.
            shift=sign*ROOMS[room]["door"]
            move.Set(Gf.Vec3d(pos[0]+shift,*pos[1:]))
            for k in range(3):
                for seconds in [0,14]+[14+j/10 for j in range(1,16)]+[17]+[17+j/10 for j in range(1,16)]+[20]:
                    u=max(0,min(1,(abs(seconds-16.25)-.75)/1.5))
                    move.Set(Gf.Vec3d(pos[0]+shift*u*u*(3-2*u),*pos[1:]),(k*20+seconds)*FPS)
        elif part=="curtain":
            xf.AddScaleOp().Set(Gf.Vec3f(1))
            rec["curtains"].append((move,pos,sign))
        elif part=="sensor":
            rec["sensor"]=xf.GetPrim()
            rec["sensor"].SetCustomDataByKey("aquafin:dependencies","Cooling load / DEWA savings")
    for room,rec in settings.items():
        prim=stage.GetPrimAtPath(rec["path"])
        if "sensor" not in rec:
            for i,light in enumerate(rec["lights"]):
                light.GetIntensityAttr().Set(1460. if room=="Spa" else 1000. if room=="Yacht" else 1840.)
                if room=="Spa" and i>=1: light.GetColorAttr().Set(Gf.Vec3f(.13,.6,1))
            continue
        if room=="Retreat":
            panel=stage.GetPrimAtPath(rec["path"]+"/Living_Room/SmartGlass")
            panel.GetRelationship("material:binding").ClearTargets(True)
        vs=prim.GetVariantSets().AddVariantSet("smartRoom")
        for value,smart in (("Manual",False),("OccupancyAI",True)):
            vs.AddVariant(value)
            vs.SetVariantSelection(value)
            with vs.GetVariantEditContext():
                sensor=rec["sensor"]
                digit=stage.GetPrimAtPath(str(sensor.GetPath())+"/SmartDigit")
                UsdGeom.Imageable(digit).CreateVisibilityAttr().Set("inherited" if smart else "invisible")
                if room=="Retreat":
                    UsdShade.MaterialBindingAPI(panel).Bind(library["SmartGlass" if smart else "ClearPane"])
                for key,kind,v in (("occupied",Sdf.ValueTypeNames.Bool,True),
                                   ("aiCooling",Sdf.ValueTypeNames.Bool,smart),
                                   ("setpointC",Sdf.ValueTypeNames.Float,23. if smart else 21.),
                                   ("lightingPct",Sdf.ValueTypeNames.Int,68 if smart else 100),
                                   ("powerKw",Sdf.ValueTypeNames.Float,1.52 if smart else 2.0)):
                    sensor.CreateAttribute("smart:"+key,kind,custom=True).Set(v)
                for light in rec["lights"]:
                    light.GetIntensityAttr().Set((2400 if room=="Atrium" else 1500)*(.68 if smart else 1))
                for op,pos,s in rec["curtains"]:
                    op.Set(Gf.Vec3d(pos[0]-s*(.10 if smart else 0),*pos[1:]))
        vs.SetVariantSelection("OccupancyAI")
        if room=="Retreat":
            vs=prim.GetVariantSets().AddVariantSet("villaView")
            for value in ("Cutaway","WalkIn"):
                vs.AddVariant(value)
                vs.SetVariantSelection(value)
                with vs.GetVariantEditContext():
                    for child in ("Upper_Storey","Lighting_Ceiling","Guest_Floor"):
                        image=UsdGeom.Imageable(stage.GetPrimAtPath(settings["Guest"]["path"] if child=="Guest_Floor" else rec["path"]+"/"+child))
                        image.CreateVisibilityAttr().Set("invisible" if value=="Cutaway" else "inherited")
            vs.SetVariantSelection("WalkIn")


def build_stage(models, entries):
    stage = Usd.Stage.CreateInMemory()
    UsdGeom.SetStageMetersPerUnit(stage,1.)
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
    stage.SetTimeCodesPerSecond(FPS)
    stage.SetFramesPerSecond(FPS)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(FPS*ROUTE["seconds"])
    world = UsdGeom.Xform.Define(stage,"/World").GetPrim()
    stage.SetDefaultPrim(world)
    world.SetDocumentation(TITLE)
    world.SetCustomDataByKey("aquafin:masterplan",dict(width_m=600,depth_m=450,flagship_floors=22,
        boutique_towers=2,beachfront=14,overwater=10,berths=36,ev_fleet=8,cruising_yachts=3))
    world.SetCustomDataByKey("aquafin:scenario", A)
    physics = UsdPhysics.Scene.Define(stage,"/World/PhysicsScene")
    physics.CreateGravityDirectionAttr(Gf.Vec3f(0,0,-1))
    physics.CreateGravityMagnitudeAttr(9.81)
    library = materials(stage)
    rows = financial_rows(A)
    for group in ZONES:
        prim = UsdGeom.Xform.Define(stage,"/World/"+group).GetPrim()
        prim.SetCustomDataByKey("aquafin:financial_group",True)
        prim.SetCustomDataByKey("aquafin:finance",rows[group])
        prim.SetCustomDataByKey("aquafin:currency","AED")
        prim.SetCustomDataByKey("aquafin:semantic_class",group)
        for key, value in rows[group].items():
            attr_type = Sdf.ValueTypeNames.Int if key=="unit_count" else Sdf.ValueTypeNames.Double
            attr = prim.CreateAttribute(key, attr_type, custom=True)
            attr.Set(value)
            attr.SetDisplayGroup("AquaFin | Finance and ESG")
    # Illustrative blended input, not a tariff quote. Convert only cooling spend.
    cooling_cost = sum(row["annual_dewa_opex_aed"] for row in rows.values())*A["coolingShare"]
    cooling_cost *= 1-A["recovery"]
    if A["solar"]:
        cooling_cost *= 1-A["solarSaving"]
    if A["ai"]:
        cooling_cost *= 1-A["wasteShare"]*A["aiSaving"]
    plant_group = stage.GetPrimAtPath("/World/"+PLANT)
    for key, value in (("cooling_assumption_aed_per_kwh", A["coolingCostPerKwh"]),
                       ("annual_cooling_grid_kwh", cooling_cost/A["coolingCostPerKwh"])):
        plant_group.CreateAttribute(key, Sdf.ValueTypeNames.Double, custom=True).Set(value)
    # Keep each material batch just once in the layer. References are internal.
    originals = {}
    for group,name,model,pos,yaw,rule in entries:
        if (rule>0 and rule>A["villas"]) or (rule<0 and -rule<=A["villas"]):
            continue
        path = f"/World/{group}/{name}"
        xf = UsdGeom.Xform.Define(stage,path)
        xf.AddTranslateOp().Set(Gf.Vec3d(*pos))
        xf.AddRotateZOp().Set(yaw)
        xf.GetPrim().SetCustomDataByKey("aquafin:asset", model)
        if name.startswith("Villa_"):
            xf.GetPrim().SetCustomDataByKey("aquafin:accommodation","overwater" if model=="WaterVilla" else "beachfront")
        geom = UsdGeom.Xform.Define(stage,path+"/Geometry").GetPrim()
        if model not in originals:
            originals[model] = geom.GetPath()
            author_meshes(stage,path+"/Geometry",models[model],library)
        else:
            geom.GetReferences().AddInternalReference(originals[model])
            geom.SetInstanceable(True)
    # A single invisible collider prevents the many decorative slats acting as separate bodies.
    coll = UsdGeom.Cube.Define(stage,"/World/Marina_Promenade/Promenade/DeckCollider")
    coll.CreateSizeAttr(1.)
    coll.AddTranslateOp().Set(Gf.Vec3d(0,ROUTE["y"],.78))
    coll.AddScaleOp().Set(Gf.Vec3f(198,11.32,.66))
    coll.CreateVisibilityAttr(UsdGeom.Tokens.invisible)
    UsdPhysics.CollisionAPI.Apply(coll.GetPrim())
    # Keep vehicle paths separate from their instanced bodywork.
    for i,track in enumerate(motion_tracks()):
        path="/World/"+(VILLAS if 4<=i<8 else MARINA)+"/"+track["name"]
        xf=UsdGeom.Xform.Define(stage,path)
        model=track["model"]
        xf.GetPrim().SetCustomDataByKey("aquafin:asset",model)
        xf.GetPrim().SetCustomDataByKey("aquafin:role",
            "offshore cruise" if i>=8 else "villa security" if model=="PatrolBot" else "electric shuttle")
        if not i:
            xf.GetPrim().SetCustomDataByKey("aquafin:patrol",ROUTE)
        move,turn=xf.AddTranslateOp(),xf.AddRotateZOp()
        xyz=track["poses"][0]
        move.Set(Gf.Vec3d(*xyz[:3]))
        turn.Set(xyz[3])
        for j,sample in enumerate(track["poses"]):
            move.Set(Gf.Vec3d(*sample[:3]),3*j)
            turn.Set(sample[3],3*j)
        shape=UsdGeom.Xform.Define(stage,path+"/Geometry").GetPrim()
        if model in originals:
            shape.GetReferences().AddInternalReference(originals[model])
            shape.SetInstanceable(True)
        else:
            originals[model]=shape.GetPath()
            if model=="Cruiser":shape.GetReferences().AddInternalReference(originals["Superyacht"])
            author_meshes(stage,path+"/Geometry",models[model],library)
    marine_scene(stage,models,library)
    inspection_views(stage)
    lights_and_camera(stage)
    room_stage(stage,models,library)
    # Every motor yacht references one immutable, fully detailed fit-out.
    # Share the meshes, without multiplying hundreds of active light sources.
    for vessel in stage.GetPrimAtPath("/World/"+MARINA).GetChildren():
        if vessel.GetCustomDataByKey("aquafin:asset") not in ("Yacht","Superyacht","Cruiser"):continue
        if vessel.GetCustomDataByKey("aquafin:asset")!="Yacht":
            vessel.SetCustomDataByKey("aquafin:modelName","Signature Model Yacht")
            vessel.SetDisplayName("Signature Model Yacht  |  "+vessel.GetName().replace("_"," "))
            vessel.SetCustomDataByKey("aquafin:stern", "Swim step / glass pool / upper spa bar")
        vessel.SetCustomDataByKey("aquafin:walkableDecks","Main / Cabins / Flybridge")
        if vessel.GetName()!=BOARDING:
            clone=UsdGeom.Xform.Define(stage,str(vessel.GetPath())+"/Interior/Cabins").GetPrim()
            clone.GetReferences().AddInternalReference(ROOMS["Yacht"]["parent"]+"/Interior/Cabins")
            clone.SetInstanceable(True)
            rig=UsdGeom.Xform.Define(stage,str(vessel.GetPath())+"/Interior/Lighting").GetPrim()
            rig.GetReferences().AddInternalReference(ROOMS["Yacht"]["parent"]+"/Interior/Lighting")
            rig.SetActive(False)
    return stage


BUGGY = "/World/Marina_Promenade/Autonomous_Resort_Buggy"


def generate(sync_web=False):
    coast_light_probe()
    for tex in material_files():
        if not tex.is_file():
            raise FileNotFoundError("Keep the AquaFin Materials folder beside the generator. Missing "+tex.name)
    models, entries = build_models(), layout()
    stage = build_stage(models, entries)
    if not stage.GetRootLayer().Export(str(FILE)):
        raise RuntimeError("USD export failed")
    print("Saved", FILE)
    package_stage(stage)
    report=io.StringIO()
    with contextlib.redirect_stdout(report):
        print_resort_financial_report(stage)
    (ROOT/"AquaFin_Financial_Report.txt").write_text(report.getvalue().lstrip(),encoding="utf8")
    print(report.getvalue())
    if sync_web:
        html = ROOT / "index.html"
        markup = html.read_text(encoding="utf8")
        marker = '<script type="application/json" id="resort">'
        start = markup.index(marker) + len(marker)
        end = markup.index("</script>", start)
        data = dict(materials=MATS, models=models, entries=entries, config=A,
                    route=ROUTE, motion=motion_tracks(), views=VIEWS, paths=utility_paths(), zones=ZONES, title=TITLE, rooms=ROOMS, interiors=furnishings(),
                    softSurfaces=SOFT_SURFACES,surfaces={k:v for k,v in SURFACES.items() if v[0]!="Tide"},
                    textureFiles={p.name:base64.b64encode(p.read_bytes()).decode("ascii")
                                  for p in material_files() if not p.name.startswith("Tide_")})
        html.write_text(markup[:start]+json.dumps(data,separators=(",",":"))+markup[end:],encoding="utf8",newline="\n")
        print("Updated",html)
    return stage


# Interior camera and concierge controls. All distances refer to the local floor.
YACHT_CAMS=("YachtSaloonCam","YachtCabinCam","YachtBridgeCam")
# Eye positions are relative to the ship. Each starts in a navigable aisle.
# Use the live saloon or flybridge camera so walking can continue on either stair.
YACHT_WALK_INS = {
    "SeaTerraceCam":(0,-2.607,12.173,pi-1.012,-.309),
    "PoolBarCam":(2,-.872,4.228,pi-2.639,-.213),
    "SkyBarWalk":(2,-.544,4.951,pi-.725,-.262),
    "SwimStepWalk":(0,-2.299,18.662,pi-.555,.058),
    "PoolsideWalk":(0,2.53,13.69,pi+2.05,-.42)
}
INDOOR_CAMERAS = {
    **dict.fromkeys(YACHT_CAMS,"Yacht"),
    "HotelLobbyCam":"Atrium", "VillaLivingCam":"Retreat", "VillaSuiteCam":"Retreat",
    "OceanDiningCam":"Ocean", "VillaTwinCam":"Guest", "MarbleBathCam":"Guest",
    "AquariumSpaCam":"Spa"
}
ROBOT = ROOMS["Atrium"]["parent"] + "/Interior/Hospitality_Robot"


class RoomNavigator:
    """Floor-constrained visitor and manual robot. Independent of the Kit UI."""
    def __init__(self):
        self.view = self.room = None
        self.manual = self.returning = False
        self.robot, self.heading = robot_pose(0)

    def enter(self, name):
        self.view = name
        self.room = INDOOR_CAMERAS.get(name)
        self.ride=[]
        self.travel=0.
        self.cabin=2.928 if self.room=="Guest" else 0.
        self.doors=(float(self.room=="Retreat"),float(self.room=="Guest"))
        if self.manual:
            self.drive(False)
        if not self.room:
            return
        p = ROOMS[self.room]
        if self.room=="Yacht":
            self.deck=YACHT_CAMS.index(name)
            self.vessel=None
            p=YACHT_DECKS[self.deck]
        if name == "MarbleBathCam":
            p = p["bath"]
        elif name == "VillaSuiteCam":
            p = dict(start=(1.57,2.89), yaw=-1.018, pitch=-.24)
        self.x, self.y = p["start"]
        self.yaw, self.pitch = p["yaw"], p["pitch"]

    def drive(self, manual):
        if manual and self.room != "Atrium":
            return
        if self.manual == manual:
            return
        self.manual, self.returning = manual, not manual

    def update_robot(self, t, dt, forward, right):
        if self.manual:
            x,y,z = self.robot
            d = 1.34*dt/max(1.,math.hypot(forward,right))
            # The low reception aisle is clear of sofas, planters and doors.
            u = max(-4.5,min(.36,x+forward*d))
            v = max(-2.78,min(3.33,y-right*d))
            if (x,y) != (u,v):
                angle = degrees(atan2(u-x,y-v))
                diff = (angle-self.heading+180)%360-180
                self.heading += max(-447*dt,min(447*dt,diff))
            self.robot = (u,v,z)
        elif self.returning:
            x,y,z = self.robot
            (u,v,_),angle = robot_pose(t)
            f = min(1.,1.55*dt/max(.00001,math.hypot(u-x,v-y)))
            self.robot = x+(u-x)*f, y+(v-y)*f, z
            diff = (angle-self.heading+180)%360-180
            self.heading += max(-265*dt,min(265*dt,diff))
            if f == 1. and abs(diff)<1.:
                self.returning=False
        else:
            self.robot, self.heading = robot_pose(t)

    def board(self):
        if self.room in ("Guest","Retreat") and not self.ride:
            self.ride=ride_plan(self.room,self.x,self.y,self.yaw,self.pitch)
            self.travel=0.

    def advance_lift(self,dt):
        self.travel+=dt
        while len(self.ride)>1 and self.travel>=self.ride[1][-1]:
            self.travel-=self.ride[1][-1]
            self.ride.pop(0)
        if len(self.ride)==1:
            x,y,yaw,pitch=self.ride[0][:4]
            up=self.room=="Retreat"
            self.enter("VillaTwinCam" if up else "VillaLivingCam")
            self.x,self.y,self.yaw,self.pitch=x,y+(-3.48 if up else 3.48),yaw,pitch
            return True
        a,b=self.ride[:2]
        t=self.travel/b[-1]
        t=t*t*(3-2*t)
        self.x,self.y,self.yaw,self.pitch,self.cabin,d0,d1=[v+(w-v)*t for v,w in zip(a[:-1],b)]
        self.doors=(d0,d1)
        return False


    def move(self, dt, forward=0, right=0, turn=0, tilt=0):
        if not self.room or self.manual:
            return
        self.yaw += turn*dt*1.45
        self.pitch = min(1.32,max(-1.32,self.pitch+tilt*dt))
        sn,cs=sin(self.yaw),cos(self.yaw)
        d=dt*(2.16 if self.room=="Atrium" else 1.46)/max(1.,math.hypot(forward,right))
        # Substeps stop tunnelling. Resolve each axis separately to slide by furniture.
        n=max(1,math.ceil(d/.035))
        boat=self.room=="Yacht"
        deck_plan=GRAND_DECKS if getattr(self,"extended",True) else YACHT_DECKS
        for _ in range(n):
            cfg=deck_plan[self.deck] if boat else ROOMS[self.room]
            x0,x1,y0,y1=cfg["bounds"]
            u=max(x0,min(x1,self.x+(right*cs+forward*sn)*d/n))
            v=max(y0,min(y1,self.y+(forward*cs-right*sn)*d/n))
            if sight_line(cfg,(u,self.y),(u,self.y)):
                self.x=u
            if boat:
                next_deck=deck_step(self.deck,self.x,v,self.y)
                cfg=deck_plan[next_deck]
            if sight_line(cfg,(self.x,v),(self.x,v)):
                self.y=v
                if boat:self.deck=next_deck

    def camera_matrix(self):
        base=Gf.Vec3d(*ROOMS[self.room]["xyz"])
        if self.room=="Yacht":
            eye=Gf.Vec3d(self.x,self.y,deck_height(self.deck,self.x,self.y)+1.7)
            aim=eye+Gf.Vec3d(sin(self.yaw)*cos(self.pitch),cos(self.yaw)*cos(self.pitch),sin(self.pitch))
            world=self.vessel or Gf.Matrix4d(1).SetTranslate(base)
            return Gf.Matrix4d().SetLookAt(eye,aim,Gf.Vec3d(0,0,1)).GetInverse()*world
        if self.manual:
            x,y,_=self.robot
            eye=base+Gf.Vec3d(x-2.64,y*.81,2.38)
            aim=base+Gf.Vec3d(x,y,.83)
        else:
            ride_z=self.cabin-(2.928 if self.room=="Guest" else 0.) if self.ride else 0.
            eye=base+Gf.Vec3d(self.x,self.y,1.7+ride_z)
            aim=eye+Gf.Vec3d(sin(self.yaw)*cos(self.pitch),cos(self.yaw)*cos(self.pitch),sin(self.pitch))
        return Gf.Matrix4d().SetLookAt(eye,aim,Gf.Vec3d(0,0,1)).GetInverse()


class ResortControls:
    """Optional panel in the interactive launcher. Edit session layers only."""
    def __init__(self, stage, view, session):
        import carb.input as ci
        import omni.appwindow
        import omni.ui as ui
        import time
        self.stage,self.view,self.session=stage,view,session
        self.walk_layer=Sdf.Layer.CreateAnonymous("AquaFin_Walk.usda")
        self.bot_layer=Sdf.Layer.CreateAnonymous("AquaFin_Concierge.usda")
        for layer in (self.walk_layer,self.bot_layer):
            session.subLayerPaths.insert(0,layer.identifier)
        self.nav=RoomNavigator()
        self.ship=BOARDING
        self.fabric=self.fabric_goal=0.
        self.villa_pose=None
        self.touched=False
        self.last=time.monotonic()
        self.keys={}
        self.held=None
        self.label=None
        app=omni.appwindow.get_default_app_window()
        self.inputs=ci.acquire_input_interface()
        self.keyboard=app.get_keyboard()
        self.mouse=app.get_mouse()
        self.left_button=ci.MouseInput.LEFT_BUTTON
        self.codes={getattr(ci.KeyboardInput,k):k for k in
                    ("W","S","A","D","UP","DOWN","LEFT","RIGHT","Q","E","R","M","L","C")}
        self.down=set()
        self.taps=set()
        self.panel=ui.Window("AquaFin  |  Island tour",width=356,height=545,
                             position_x=max(10,ui.Workspace.get_main_window_width()-381),
                             position_y=92)
        self.panel.frame.set_style({
            "Button":{"border_radius":4,"background_color":0xff514233,"font_size":13},
            "Button:hovered":{"background_color":0xff806120},
            "Button:pressed":{"background_color":0xff776014},
            "Button::active":{"background_color":0xff64520c},
            "Label":{"font_size":13,"color":0xffe9edeb}
        })
        self.cameras={}
        def row(spec):
            with ui.HStack(height=27,spacing=4):
                for text,key in spec:
                    self.cameras[key]=ui.Button(text,clicked_fn=lambda k=key:self.choose(k))
        def motion_row(spec):
            with ui.HStack(height=29,spacing=4):
                for text,key in spec:
                    b=ui.Button(text)
                    b.set_mouse_pressed_fn(lambda x,y,b,m,k=key:self.press(k) if b==0 else None)
                    b.set_mouse_released_fn(lambda *a:self.release())
        with self.panel.frame:
            with ui.VStack(spacing=4):
                row([("Aerial","RenderCam"),("Marina","MarinaPierCam"),("Buggy","FollowBuggyCam"),("Lobby","HotelLobbyCam")])
                row([("Villa","VillaLivingCam"),("Suite","VillaSuiteCam"),("Lounge","OceanDiningCam"),("Twin","VillaTwinCam")])
                row([("Beachfront","BeachfrontCam"),("Yacht","YachtViewCam"),("Saloon",YACHT_CAMS[0])])
                with ui.HStack(height=27,spacing=4):
                    for text,key in zip(("Cabins","Flybridge"),YACHT_CAMS[1:]):
                        self.cameras[key]=ui.Button(text,clicked_fn=lambda k=key:self.choose(k))
                    ui.Button("Cruise",clicked_fn=self.cruise)
                    ui.Button("Next yacht",clicked_fn=self.next_ship)
                with ui.HStack(height=27,spacing=4):
                    for text,key in (("Marble bath","MarbleBathCam"),("Aquarium spa","AquariumSpaCam")):
                        self.cameras[key]=ui.Button(text,clicked_fn=lambda k=key:self.choose(k))
                    ui.Button("Reset view",clicked_fn=self.reset)
                row([("Stern","SternPoolCam"),("Lounge aft","SeaTerraceCam"),("Spa bar","PoolBarCam")])
                row([("Sky bar","SkyBarWalk"),("Stern pool","PoolsideWalk"),("Swim step","SwimStepWalk")])
                row([("Dolphins","BowLifeCam"),("Atlantis","AtlantisCam"),("Dubai","DubaiMarinaCam"),("Burj","BurjAlArabCam")])
                row([("Solar","SolarCanopiesCam"),("Cooling","CoolingLoadCam"),("DEWA","DEWASavingsCam"),("Villas","VillasADRCam")])
                row([("ESG","ESGValuationCam"),("CapEx","TotalCapExCam"),("Payback","PaybackCam")])
                with ui.HStack(height=29,spacing=4):
                    ui.Button("Pool deck",clicked_fn=lambda:self.choose("PoolDeckCam"))
                    self.lift_button=ui.Button("Lift  [L]",clicked_fn=self.start_lift)
                    self.curtain_button=ui.Button("Curtains  [C]",clicked_fn=self.curtains)
                self.status=ui.Label("Choose an interior to walk",height=19)
                motion_row([("Forward","W"),("Back","S"),("Left","A"),("Right","D")])
                motion_row([("Turn left","Q"),("Turn right","E"),("Look up","U"),("Look down","J")])
                with ui.HStack(height=29,spacing=4):
                    ui.Label("Lobby robot",width=107)
                    self.auto=ui.Button("Auto",clicked_fn=lambda:self.drive(False))
                    self.manual=ui.Button("Manual",clicked_fn=lambda:self.drive(True))
                ui.Label("WASD or arrows   /   Q E turn   /   R reset",height=18)
        self.manage_view()
        # Kit's default W/E/R and S commands run at priority 0. Consume only
        # unmodified tour controls in a focused interior, before those commands.
        self.key_subscription=self.inputs.subscribe_to_input_events(
            self.on_key,device=self.keyboard,order=-100)

    def walk_focused(self):
        if not self.panel.visible or not self.nav.room:
            return False
        if self.panel.focused:
            return True
        from omni.kit.viewport.utility import get_active_viewport_window
        return bool(getattr(get_active_viewport_window(),"focused",False))

    def on_key(self,event,*_):
        import carb.input as ci
        if event.deviceType!=ci.DeviceType.KEYBOARD:
            return True
        e=event.event
        key=self.codes.get(e.input)
        if not key:
            return True
        if e.type==ci.KeyboardEventType.KEY_RELEASE:
            captured=key in self.down
            self.down.discard(key)
            return not captured
        if e.modifiers & (ci.KEYBOARD_MODIFIER_FLAG_CONTROL | ci.KEYBOARD_MODIFIER_FLAG_ALT |
                          ci.KEYBOARD_MODIFIER_FLAG_SUPER | ci.KEYBOARD_MODIFIER_FLAG_SHIFT):
            return True
        if key in ("L","C") and self.nav.room not in ("Retreat","Guest"):
            return True
        if not self.walk_focused() or (key=="M" and self.nav.room!="Atrium"):
            return True
        if e.type==ci.KeyboardEventType.KEY_PRESS:
            # Keep taps through the next frame even if release happens first.
            self.down.add(key)
            self.taps.add(key)
        return False

    def clear_input(self):
        self.keys.clear()
        self.down.clear()
        self.taps.clear()
        self.release()

    def press(self,key):
        self.held=key
        self.keys[key]=.18

    def release(self):
        self.held=None

    def cruise(self):
        self.ship=BOARDING if self.ship.startswith("Offshore") else "Offshore_Yacht_01"
        self.choose(YACHT_CAMS[self.nav.deck] if self.nav.room=="Yacht" else YACHT_CAMS[0])

    def next_ship(self):
        fleet=[p.GetName() for p in self.stage.GetPrimAtPath("/World/"+MARINA).GetChildren()
               if p.GetCustomDataByKey("aquafin:asset") in ("Yacht","Superyacht","Cruiser")]
        self.ship=fleet[(fleet.index(self.ship)+1)%len(fleet)] if self.ship in fleet else BOARDING
        self.choose(YACHT_CAMS[self.nav.deck] if self.nav.room=="Yacht" else YACHT_CAMS[0])

    def choose(self,name):
        if name in YACHT_WALK_INS:
            level,x,y,yaw,pitch=YACHT_WALK_INS[name]
            if self.ship!=BOARDING and not self.ship.startswith("Offshore"):
                self.ship=BOARDING
            self.choose(YACHT_CAMS[level])
            self.nav.x,self.nav.y,self.nav.yaw,self.nav.pitch=x,y,yaw,pitch
            self.touched=True
            return
        if name=="YachtViewCam":self.ship=BOARDING
        camera="/World/"+name
        if name in ("SternPoolCam","BowLifeCam"):
            self.ship="Offshore_Yacht_01"
            camera="/World/"+MARINA+"/"+self.ship+"/"+name
        if UsdGeom.Camera.Get(self.stage,camera):
            self.view.camera_path=camera
            self.manage_view(True)

    def manage_view(self,reset=False):
        name=str(self.view.camera_path).rsplit("/",1)[-1]
        if reset or self.nav.view!=name:
            self.clear_input()
            self.walk_layer.Clear()
            self.nav.enter(name)
            self.nav.extended=self.ship==BOARDING or self.ship.startswith("Offshore")
            if self.nav.room=="Yacht" and self.ship!=BOARDING:
                with Usd.EditContext(self.stage,self.walk_layer):
                    for boat in (BOARDING,self.ship):
                        rig=self.stage.GetPrimAtPath("/World/"+MARINA+"/"+boat+"/Interior/Lighting")
                        if rig:rig.SetActive(boat==self.ship)
            self.villa_pose=None
            self.touched=True
            for cam,button in self.cameras.items():
                button.name="active" if cam==name else ""

    def reset(self):
        self.manage_view(True)

    def drive(self,manual):
        if self.nav.room!="Atrium":
            self.choose("HotelLobbyCam")
        self.nav.drive(manual)
        self.clear_input()
        self.touched=True

    def start_lift(self):
        if self.nav.room not in ("Guest","Retreat"):
            self.choose("VillaLivingCam")
        self.clear_input()
        self.nav.board()

    def curtains(self):
        if self.nav.room!="Retreat":
            self.choose("VillaLivingCam")
        self.fabric_goal=1-self.fabric_goal

    def villa_controls(self,dt):
        n=self.nav
        if n.room not in ("Guest","Retreat"):
            return
        if n.room=="Retreat" and n.y<-.63 and abs(n.x)<1.42:
            self.fabric_goal=0.
        self.fabric+=max(-dt,min(dt,self.fabric_goal-self.fabric))
        pose=(n.cabin,n.doors,self.fabric)
        if self.villa_pose==pose:
            return
        self.villa_pose=pose
        root=ROOMS["Retreat"]["parent"]+"/Interior/"
        with Usd.EditContext(self.stage,self.walk_layer):
            def move(key,x,y,z):
                self.stage.GetPrimAtPath(root+key).GetAttribute("xformOp:translate").Set(Gf.Vec3d(x,y,z))
            move("Lift_Cabin",0,0,n.cabin)
            for s,label in ((-1,"West"),(1,"East")):
                for lev,d in enumerate(n.doors):
                    move(f"Lift_Door_{lev}_{'A' if s<0 else 'B'}",3.613,1.33+s*(.321+.643*d),lev*2.928)
                key="Smart_Curtain_"+label
                move(key,s*(3.027-1.259*self.fabric),-1.088,0)
                self.stage.GetPrimAtPath(root+key).GetAttribute("xformOp:scale").Set(Gf.Vec3f(1+2.56*self.fabric,1,1))
                move("Sliding_Door_"+label,s*1.89,-1.418,.004)


    def update(self, clock):
        import time
        now=time.monotonic()
        dt=max(0.,min(.1,now-self.last))
        self.last=now
        self.manage_view()
        n=self.nav
        if not self.walk_focused():
            self.down.clear()
            self.taps.clear()
        if "M" in self.taps and n.room=="Atrium":
            self.drive(not n.manual)
        elif "R" in self.taps:
            self.reset()
        elif "L" in self.taps:
            self.start_lift()
        elif "C" in self.taps:
            self.curtains()
        if self.held and (not self.panel.visible or self.inputs.get_mouse_value(self.mouse,self.left_button)<.5):
            self.release()
        for key in self.taps:
            self.keys[key]=.18
        self.taps.clear()
        down=self.down.union(self.keys)
        self.keys={k:t-dt for k,t in self.keys.items() if t>dt}
        if self.held:
            down.add(self.held)
        forward=int(bool(down & {"W","UP"}))-int(bool(down & {"S","DOWN"}))
        right=int(bool(down & {"D","RIGHT"}))-int(bool(down & {"A","LEFT"}))
        turn=("E" in down)-("Q" in down)
        tilt=("U" in down)-("J" in down)
        if not self.panel.visible and n.manual:
            self.drive(False)
        n.update_robot(clock.get_current_time(),dt if clock.is_playing() else 0.,forward,right)
        if n.manual or n.returning:
            prim=self.stage.GetPrimAtPath(ROBOT)
            with Usd.EditContext(self.stage,self.bot_layer):
                prim.GetAttribute("xformOp:translate").Set(Gf.Vec3d(*n.robot))
                prim.GetAttribute("xformOp:rotateZ").Set(n.heading)
        elif not self.bot_layer.empty:
            self.bot_layer.Clear()
        riding=bool(n.ride)
        if riding and n.advance_lift(dt):
            self.view.camera_path="/World/"+n.view
            self.clear_input()
            for cam,button in self.cameras.items():
                button.name="active" if cam==n.view else ""
        if n.room=="Yacht":
            for i,cam in enumerate(YACHT_CAMS):
                if cam in self.cameras:self.cameras[cam].name="active" if n.deck==i else ""
            boat=self.stage.GetPrimAtPath("/World/"+MARINA+"/"+self.ship)
            n.vessel=UsdGeom.Xformable(boat).ComputeLocalToWorldTransform(Usd.TimeCode(clock.get_current_time()*FPS))
        if n.room and (self.touched or riding or forward or right or turn or tilt or n.room=="Yacht"):
            if not riding:
                n.move(dt,forward,right,turn,tilt)
            with Usd.EditContext(self.stage,self.walk_layer):
                self.stage.GetPrimAtPath("/World/"+n.view).GetAttribute("xformOp:transform").Set(n.camera_matrix())
        self.villa_controls(dt)
        self.touched=False
        msg=("Riding to level 1" if n.ride and n.room=="Retreat" else
             "Riding to ground" if n.ride else
             "Robot drive   /   Select Auto to walk" if n.manual else
             "Walking   /   Robot returning" if n.returning and n.room=="Atrium" else
             self.ship.replace("_"," ")+"   /   "+YACHT_DECKS[n.deck]["name"] if n.room=="Yacht" else
             "Walking   /   1.70 m eye level" if n.room else "Select an interior to walk")
        if self.label!=msg:
            self.label=self.status.text=msg
            self.auto.name="" if n.manual else "active"
            self.manual.name="active" if n.manual else ""
        lift_label="Lift down  [L]" if n.room=="Guest" else "Lift up  [L]"
        if self.lift_button.text!=lift_label:
            self.lift_button.text=lift_label
        curtain_label="Open drapes" if self.fabric_goal else "Curtains  [C]"
        if self.curtain_button.text!=curtain_label:
            self.curtain_button.text=curtain_label

    def destroy(self):
        self.inputs.unsubscribe_to_input_events(self.key_subscription)
        self.clear_input()
        self.panel.destroy()
        for layer in (self.walk_layer,self.bot_layer):
            if layer.identifier in self.session.subLayerPaths:
                self.session.subLayerPaths.remove(layer.identifier)


# The session sublayer takes precedence over baked samples only during live
# playback. Detaching, pausing or closing the stage restores ordinary scrubbing.
_HANDLE = "_aquafin_patrol_kit_handle"


def _aerial_exposure(handle, selected):
    """Isaac 5.1 RTX ignores USD camera exposure. Apply the offset for this view only."""
    active = selected == "/World/RenderCam"
    if active == ("aerial_iso" in handle):
        return
    import carb
    settings = carb.settings.get_settings()
    key = "/rtx/post/tonemap/filmIso"
    current = settings.get(key)
    if active:
        if current is not None:
            settings.set(key, float(current * 2**AERIAL_EV))
            handle["aerial_iso"] = (current, settings.get(key))
    else:
        previous, applied = handle.pop("aerial_iso")
        # Preserve a manual exposure adjustment made during the tour.
        if current == applied:
            settings.set(key, previous)


def stop_live():
    import omni.kit.app
    handle = getattr(omni.kit.app,_HANDLE,None)
    if handle is None:
        return
    handle["subscription"] = None
    _aerial_exposure(handle, None)
    if handle.get("controls"):
        handle.pop("controls").destroy()
    paths = handle["session"].subLayerPaths
    for layer in (handle["layer"],handle.get("analysis")):
        if layer and layer.identifier in paths:
            paths.remove(layer.identifier)
    delattr(omni.kit.app,_HANDLE)


def attach_live(stage, observe=None):
    import omni.kit.app
    import omni.timeline
    import omni.usd
    stop_live()
    timeline = omni.timeline.get_timeline_interface()
    session = stage.GetSessionLayer()
    layer = Sdf.Layer.CreateAnonymous("AquaFin_Patrol.usda")
    session.subLayerPaths.insert(0,layer.identifier)
    analysis=Sdf.Layer.CreateAnonymous("AquaFin_Inspection.usda")
    session.subLayerPaths.insert(0,analysis.identifier)
    handle = dict(session=session,layer=layer,analysis=analysis,writing=False,viewport=None,selected=None)
    def on_update(_event):
        if omni.usd.get_context().get_stage() != stage or not stage.GetPrimAtPath(BUGGY):
            stop_live()
            return
        view=handle.get("viewport")
        exposure_view=handle.get("exposure_view")
        if exposure_view:
            _aerial_exposure(handle, str(exposure_view.camera_path))
        if view:
            selected=str(view.camera_path)
            if selected!=handle["selected"]:
                handle["selected"]=selected
                analysis.Clear()
                kind={"/World/SolarCanopiesCam":"solar","/World/DEWASavingsCam":"dewa",
                      "/World/CoolingLoadCam":"cooling"}.get(selected)
                with Usd.EditContext(stage,analysis):
                    if kind:
                        stage.GetPrimAtPath("/World/Utilities").GetVariantSets().GetVariantSet("flow").SetVariantSelection(kind)
                    elif selected in ("/World/TotalCapExCam","/World/PaybackCam"):
                        stage.GetDefaultPrim().GetVariantSets().GetVariantSet("capitalView").SetVariantSelection("Allocation")
        if handle.get("controls"):
            try:
                handle["controls"].update(timeline)
            except Exception:
                import traceback
                traceback.print_exc()
                handle.pop("controls").destroy()
        if not timeline.is_playing():
            if handle["writing"]:
                layer.Clear()
                handle["writing"] = False
            return
        seconds = timeline.get_current_time()
        position, heading = patrol(seconds)
        prim = stage.GetPrimAtPath(BUGGY)
        with Usd.EditContext(stage,layer):
            prim.GetAttribute("xformOp:translate").Set(position)
            prim.GetAttribute("xformOp:rotateZ").Set(heading)
        handle["writing"] = True
        if observe is not None:
            observe(prim, seconds)
    stream = omni.kit.app.get_app().get_update_event_stream()
    handle["subscription"] = stream.create_subscription_to_pop(on_update,name="AquaFin | Promenade patrol")
    setattr(omni.kit.app,_HANDLE,handle)
    print("AquaFin patrol attached. Press Play.")


def playback_observer(stage):
    """Record the composed world transform through the first loop for verification."""
    import omni.timeline
    clock = omni.timeline.get_timeline_interface()
    fps = stage.GetTimeCodesPerSecond()
    out = ROOT / ".isaac51" / "patrol.csv"
    out.parent.mkdir(exist_ok=True)
    out.write_text("time_s,world_x_m,world_y_m,world_z_m,yaw_deg,playing,looping\n",
                   encoding="utf8")
    previous, finished = -1., False

    def record(prim, seconds):
        nonlocal previous, finished
        if finished or 0 <= seconds-previous < .20:
            return
        when = Usd.TimeCode(seconds*fps)
        matrix = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(when)
        x, y, z = matrix.ExtractTranslation()
        direction = matrix.TransformDir(Gf.Vec3d(1, 0, 0))
        yaw = degrees(atan2(direction[1], direction[0]))
        with out.open("a", encoding="utf8") as csv:
            csv.write(f"{seconds:.6f},{x:.6f},{y:.6f},{z:.6f},{yaw:.5f},"
                      f"{int(clock.is_playing())},{int(clock.is_looping())}\n")
        finished = seconds < previous and previous > ROUTE["seconds"]-1
        previous = seconds
    return record


def launch_in_kit(startup=False):
    """Open the saved stage without overwriting edits. Generate it only if missing."""
    import omni.kit.app
    import omni.timeline
    import omni.usd

    app = omni.kit.app.get_app()
    runtime = ROOT / ".isaac51"

    async def open_resort():
        ctx = omni.usd.get_context()
        still = startup and os.environ.pop("AQUAFIN_PATH_TRACED", "") == "1"
        if startup:
            # Wait for the initial RTX viewport to finish creating its own stage.
            from omni.kit.viewport.utility import get_active_viewport
            for step in range(720):
                await app.next_update_async()
                if step>115 and ctx.get_stage() and get_active_viewport() and not ctx.get_stage_loading_status()[2]:
                    break
            await asyncio.sleep(3)
        source=FILE
        # Prefer a verified, self-contained package if another Kit window still
        # holds the older, editable version of this scene open.
        if startup and FILE.suffix==".usda" and FILE.with_suffix(".usdz").is_file():
            raw=Sdf.Layer.FindOrOpen(str(FILE)) if FILE.is_file() else None
            if not raw or not raw.GetPrimAtPath("/World/YachtSaloonCam"):
                package=FILE.with_suffix(".usdz")
                layer=Sdf.Layer.FindOrOpen(str(package))
                if layer and layer.GetPrimAtPath("/World/YachtSaloonCam") and layer.GetPrimAtPath(ROBOT):
                    source=package
                    print("AquaFin | Opening the packaged resort with the walkable fleet.")
        if not ctx.get_stage() or Path(ctx.get_stage().GetRootLayer().realPath) != source:
            ok, problem = await ctx.open_stage_async(str(source))
            if not ok:
                raise RuntimeError(problem)
        stage = ctx.get_stage()
        if not stage or not stage.GetPrimAtPath(BUGGY):
            raise RuntimeError("The AquaFin patrol prim is missing from the open stage.")
        monitor = None
        if startup:
            report = io.StringIO()
            with contextlib.redirect_stdout(report):
                totals = print_resort_financial_report(stage)
            print(report.getvalue())
            (ROOT / "AquaFin_Financial_Report.txt").write_text(
                report.getvalue().lstrip(), encoding="utf8")
            if os.environ.pop("AQUAFIN_VERIFY_PLAYBACK", "") == "1":
                monitor = playback_observer(stage)
                (runtime / "financial_totals.json").write_text(
                    json.dumps(totals, indent=2), encoding="utf8")
        attach_live(stage, monitor)
        if startup:
            # Hide work grid, light and camera icons in this isolated launch.
            import carb
            opts=carb.settings.get_settings()
            opts.set("/app/viewport/grid/enabled",False)
            opts.set("/app/viewport/show/lights",False)
            opts.set("/app/viewport/show/camera",False)
            mask=opts.get("/persistent/app/viewport/displayOptions")
            if isinstance(mask,int):
                opts.set("/persistent/app/viewport/displayOptions",mask & ~((1 << 5) | (1 << 6) | (1 << 8)))
        if still:
            # Session-only settings, never written to user preferences or the stage.
            import carb
            opts=carb.settings.get_settings()
            opts.set("/rtx/rendermode","PathTracing")
            opts.set("/rtx/pathtracing/spp",4)
            opts.set("/rtx/pathtracing/totalSpp",256)
            opts.set("/rtx/pathtracing/optixDenoiser/enabled",True)
        try:
            from omni.kit.viewport.utility import get_active_viewport
            viewport = get_active_viewport()
            if startup:
                for _ in range(120):
                    if viewport:
                        break
                    await app.next_update_async()
                    viewport = get_active_viewport()
            if viewport:
                if startup:
                    getattr(omni.kit.app,_HANDLE)["viewport"]=viewport
                requested = os.environ.pop("AQUAFIN_VIEW","RenderCam") if startup else "RenderCam"
                target = "/World/"+requested if requested.isidentifier() else "/World/RenderCam"
                viewport.camera_path = target if UsdGeom.Camera.Get(stage,target) else "/World/RenderCam"
                tour = getattr(omni.kit.app, _HANDLE)
                tour["exposure_view"] = viewport
                _aerial_exposure(tour, str(viewport.camera_path))
                if startup and stage.GetPrimAtPath(ROBOT):
                    import carb
                    if not carb.settings.get_settings().get("/app/window/hideUi"):
                        try:
                            handle=getattr(omni.kit.app,_HANDLE)
                            handle["controls"]=ResortControls(stage,viewport,handle["session"])
                        except Exception:
                            import traceback
                            traceback.print_exc()
        except ImportError:
            pass  # A headless Kit application has no viewport.
        if startup:
            for _ in range(60):
                await app.next_update_async()
            if ctx.get_stage() == stage:
                timeline = omni.timeline.get_timeline_interface()
                timeline.set_looping(True)
                if still:
                    if timeline.is_playing():
                        timeline.pause()
                    print("AquaFin | Still view. Leave the camera stationary for path tracing. Press Play to animate.")
                else:
                    timeline.play(looping=True)
                    print("AquaFin | Looping promenade patrol started.")
        return stage

    async def run():
        try:
            return await open_resort()
        except Exception:
            if startup:
                import traceback
                (runtime / "startup_error.txt").write_text(traceback.format_exc(), encoding="utf8")
            raise

    stop_live()
    if not startup and not FILE.exists():
        generate()
    return asyncio.ensure_future(run())


if os.environ.pop("AQUAFIN_OPEN_ISAAC51", "") == "1" and "omni.kit.app" in sys.modules:
    _launch_task = launch_in_kit(startup=True)
elif __name__ == "__main__":
    if "omni.kit.app" in sys.modules and "omni.usd" in sys.modules:
        _launch_task = launch_in_kit()
    else:
        generate("--sync-web" in sys.argv)
