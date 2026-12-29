"""Isaac Sim 5.1 --exec entry point. All playback controls are session-only."""
import asyncio
import bisect
import json
import traceback
import os
import math
import time
from pxr import Usd, UsdGeom, Gf
from pathlib import Path
import carb
import omni.appwindow
import omni.kit.app
import omni.usd
import omni.timeline
import omni.ui as ui
from omni.kit.viewport.utility import get_active_viewport, capture_viewport_to_file

ROOT=Path(__file__).resolve().parents[1]
FILE=ROOT/'Signature_Model_Yacht_Dubai.usdc'
LOG=ROOT/'.isaac51'/'voyage-status.txt'
OUT=ROOT/'Previews'/'Isaac'
LOG.parent.mkdir(parents=True,exist_ok=True)
LOG.write_text('Starting the Signature Model Yacht\n',encoding='utf8')


def log(line):
    with LOG.open('a',encoding='utf8') as f:print(line,file=f,flush=True)


def clock(t):
    return '%d:%02d'%divmod(max(0,int(t)),60)


class Onboard:
    """Keep the visitor in local deck coordinates while the ship travels."""
    def __init__(self,ride):
        import carb.input as ci
        import runpy
        self.ride=ride
        g=runpy.run_path(str(ROOT/'generate_waterfront_isaac_sim.py'))
        self.cameras=g['YACHT_CAMS']
        self.nav=g['RoomNavigator']()
        self.nav.extended=True
        self.nav.vessel=Gf.Matrix4d(1)
        self.down,self.taps=set(),set()
        self.last=time.monotonic()
        self.which=None
        self.op=None
        self.inputs=ci.acquire_input_interface()
        self.keyboard=omni.appwindow.get_default_app_window().get_keyboard()
        self.codes={getattr(ci.KeyboardInput,k):k for k in (
            'W','A','S','D','UP','DOWN','LEFT','RIGHT','Q','E','U','J','R')}
        self.key_id=self.inputs.subscribe_to_input_events(self.on_key,device=self.keyboard,order=-100)

    def close(self):
        if self.key_id is not None:
            self.inputs.unsubscribe_to_input_events(self.key_id)
            self.key_id=None

    def focused(self):
        from omni.kit.viewport.utility import get_active_viewport_window
        return self.ride.panel.visible and (self.ride.panel.focused or
                bool(getattr(get_active_viewport_window(),'focused',False)))

    def on_key(self,event,*_):
        import carb.input as ci
        if not self.which or event.deviceType!=ci.DeviceType.KEYBOARD:return True
        e=event.event
        k=self.codes.get(e.input)
        if not k:return True
        if e.type==ci.KeyboardEventType.KEY_RELEASE:
            consumed=k in self.down
            self.down.discard(k)
            return not consumed
        if e.modifiers & (ci.KEYBOARD_MODIFIER_FLAG_CONTROL | ci.KEYBOARD_MODIFIER_FLAG_ALT |
                          ci.KEYBOARD_MODIFIER_FLAG_SHIFT | ci.KEYBOARD_MODIFIER_FLAG_SUPER):return True
        if not self.focused():return True
        if e.type==ci.KeyboardEventType.KEY_PRESS:
            self.down.add(k)
            self.taps.add(k)
        return False

    def choose(self,path):
        self.taps.clear()
        self.down.clear()
        if self.op is not None:
            with Usd.EditContext(self.ride.stage,self.ride.stage.GetSessionLayer()):
                self.op.GetAttr().Clear()
            self.op=None
        self.which=None
        if not path.startswith(self.ride.ship+'/OnBoard/'):return
        pose=UsdGeom.Xformable(self.ride.stage.GetPrimAtPath(path))
        m=pose.GetLocalTransformation()
        x,y,z=m.ExtractTranslation()
        v=m.TransformDir(Gf.Vec3d(0,0,-1))
        self.nav.enter(self.cameras[1 if z<2.43 else 2 if z>5.6 else 0])
        self.nav.extended=True
        self.nav.vessel=Gf.Matrix4d(1)
        self.nav.x,self.nav.y=x,y
        self.nav.yaw=math.atan2(v[0],v[1])
        self.nav.pitch=math.asin(v[2])
        self.op=pose.GetOrderedXformOps()[0]
        self.which=path
        self.last=time.monotonic()

    def update(self,path):
        if not self.which:return
        if self.which!=path:
            self.choose(path)
            return
        now=time.monotonic()
        dt=min(.1,now-self.last)
        self.last=now
        if not self.focused():
            self.taps.clear()
            self.down.clear()
            return
        keys=self.down|self.taps
        self.taps.clear()
        if not keys:return
        if 'R' in keys:
            self.choose(path)
            return
        forward=int(bool(keys & {'W','UP'}))-int(bool(keys & {'S','DOWN'}))
        strafe=int(bool(keys & {'D','RIGHT'}))-int(bool(keys & {'A','LEFT'}))
        self.nav.move(dt,forward,strafe,('E' in keys)-('Q' in keys),('U' in keys)-('J' in keys))
        with Usd.EditContext(self.ride.stage,self.ride.stage.GetSessionLayer()):
            self.op.Set(self.nav.camera_matrix())


class Ride:
    def __init__(self,stage,viewport):
        self.stage,self.vp=stage,viewport
        data=stage.GetRootLayer().customLayerData
        self.chapters=json.loads(data['chapters'])
        self.ship=data['yacht']
        self.ride=data['cameraSettings']['boundCamera']
        self.rate=stage.GetTimeCodesPerSecond()
        self.end=stage.GetEndTimeCode()/self.rate
        self.starts=[f/self.rate for _,f in self.chapters]+[self.end]
        self.tl=omni.timeline.get_timeline_interface()
        if hasattr(self.tl,'set_play_every_frame'):self.tl.set_play_every_frame(False)
        else:self.tl.set_fast_mode(False)
        self.tl.set_looping(True)
        self.tl.set_current_time(0.)
        self.vp.camera_path=self.ride
        self.chapter=-1
        self.buttons={}
        self.last=None
        self.captured=set()
        self.panel=ui.Window('AquaFin  |  Signature Model Yacht',width=325,height=315,
             position_x=max(12,ui.Workspace.get_main_window_width()-362),position_y=76)
        self.panel.frame.set_style({
          'Button':{'border_radius':4,'background_color':0xff514336,'font_size':13},
          'Button:hovered':{'background_color':0xff806120},
          'Button:pressed':{'background_color':0xff776014},
          'Button::active':{'background_color':0xff696011},
          'Label':{'font_size':13,'color':0xfff5f6eb}})
        def views(spec):
            with ui.HStack(height=27,spacing=4):
                for label,path in spec:
                    if isinstance(path,int):
                        path=self.ship+'/OnBoard/View_%02d'%path
                    elif not path.startswith('/'):
                        path=self.ship+'/'+path
                    if stage.GetPrimAtPath(path):
                        self.buttons[path]=ui.Button(label,clicked_fn=lambda p=path:self.view(p))
        with self.panel.frame:
            with ui.VStack(spacing=4):
                with ui.HStack(height=26):
                    self.place=ui.Label('Dubai Marina',style={'font_size':15,'color':0xffc8f5a4})
                    self.time=ui.Label('0:00 / 4:54',width=86)
                with ui.HStack(height=28,spacing=4):
                    ui.Button('Previous',clicked_fn=lambda:self.jump(self.chapter-1))
                    self.pause=ui.Button('Pause',clicked_fn=self.toggle)
                    ui.Button('Next',clicked_fn=lambda:self.jump(self.chapter+1))
                    ui.Button('Replay',clicked_fn=lambda:self.jump(0,True))
                views([('Full ride',self.ride),('Stern','SternPoolCam'),('Dolphins','BowLifeCam')])
                views([('Bow',0),('Terrace',1),('Saloon',2),('Helm',4)])
                views([('Cabin',5),('En suite',6),('Twins',7),('Galley',3)])
                views([('Flybridge',8),('Pool',12),('Sky bar',14),('Spa bar',15)])
                views([('Upper helm',9),('Wake',10),('Swim step',13),('Lounge',18)])
                with ui.HStack(height=24,spacing=4):
                    self.tip=ui.Label('Next stop    Bluewaters')
                    self.detail=ui.Button('',width=107,clicked_fn=self.toggle_resolution,
                                          tooltip='Switch between detailed 1080p and smoother 900p playback')
                ui.Label('WASD walk  /  Q E turn  /  U J look  /  R reset',height=19)
        self.set_resolution(sharp=False)
        self.subscribe=None
        self.walk=Onboard(self)
        self.last_wall=time.monotonic()

    def view(self,path):
        self.walk.choose(path)
        self.vp.camera_path=path
        self.last=None

    def toggle(self):
        if self.tl.is_playing():self.tl.pause()
        else:self.tl.play(looping=True)

    def toggle_resolution(self):
        self.set_resolution(sharp=self.vp.resolution[0]!=1920)

    def set_resolution(self,sharp):
        carb.settings.get_settings().set('/rtx/post/dlss/execMode',2 if sharp else 0)
        self.vp.resolution=(1920,1080) if sharp else (1600,900)
        self.detail.text='Detail 1080p' if sharp else 'Smooth 900p'
        self.frame_count=0
        self.last_perf=time.monotonic()

    def jump(self,n,restart=False):
        self.view(self.ride)
        i=n%len(self.chapters)
        self.tl.set_current_time(self.starts[i]+(.01 if i else 0.))
        self.last_wall=time.monotonic()-self.starts[i]
        if restart or not self.tl.is_playing():self.tl.play(looping=True)

    async def capture(self,i):
        try:
            name=self.chapters[i][0].replace(' ','_')
            file=OUT/('Signature_%02d_'%(i+1)+name+'.png')
            if file.exists() and os.environ.get("AF_RIDE_PREVIEWS")!="1":return
            cap=capture_viewport_to_file(self.vp,file_path=str(file))
            await asyncio.wait_for(cap.wait_for_result(),30)
            log('RTX '+file.name)
        except Exception:log(traceback.format_exc())

    def tick(self,event):
        ctx=omni.usd.get_context()
        if ctx.get_stage()!=self.stage:
            self.subscribe=None
            self.walk.close()
            self.panel.visible=False
            return
        t=self.tl.get_current_time()
        if os.environ.get('AF_RIDE_PROFILE')=='1':
            now=time.monotonic()
            self.frame_count+=1
            if now-self.last_perf>5:
                log(('Kit updates/s',tuple(self.vp.resolution),round(self.frame_count/(now-self.last_perf),2)))
                self.last_perf=now
                self.frame_count=0
        i=max(0,min(len(self.chapters)-1,bisect.bisect_right(self.starts,t)-1))
        current=str(self.vp.camera_path)
        self.walk.update(current)
        key=(int(t),current,self.tl.is_playing())
        if key==self.last:return
        self.last=key
        if i!=self.chapter or int(t)%10==0:
            p=self.stage.GetPrimAtPath(self.ship).GetAttribute('xformOp:translate').Get(t*self.rate)
            log((round(time.monotonic()-self.last_wall,2),round(t,2),self.chapters[i][0],current,self.tl.is_playing(),tuple(round(x,2) for x in p)))
        self.chapter=i
        self.time.text=clock(t)+' / '+clock(round(self.end))
        self.pause.text='Pause' if self.tl.is_playing() else 'Resume'
        self.place.text=('%02d   '%(i+1))+self.chapters[i][0]
        self.tip.text='Next stop    '+self.chapters[(i+1)%len(self.chapters)][0]
        for path,button in self.buttons.items():button.name='active' if path==current else ''
        # Record only the rendered stage, never the desktop or any other app.
        offset={0:5,1:14,3:13,4:12,5:17,7:16,10:14}.get(i)
        if offset is not None and current==self.ride and i not in self.captured and offset<=t-self.starts[i]<offset+2:
            self.captured.add(i)
            asyncio.ensure_future(self.capture(i))


async def start():
    try:
        OUT.mkdir(exist_ok=True,parents=True)
        app=omni.kit.app.get_app()
        ctx=omni.usd.get_context()
        for step in range(720):
            await app.next_update_async()
            if step>115 and ctx.get_stage() and get_active_viewport() and not ctx.get_stage_loading_status()[2]:break
        await asyncio.sleep(2)
        # The editor restores its previous window size after processing launch flags.
        # Let it finish resizing before we position the ride panel beside the viewport.
        editor=omni.appwindow.get_default_app_window()
        if editor and not editor.is_maximized() and not editor.is_fullscreen():
            editor.maximize_window()
        log('Opening '+str(FILE))
        ok,problem=await ctx.open_stage_async(str(FILE))
        if not ok:raise RuntimeError(problem)
        opts=carb.settings.get_settings()
        for key in ['grid/enabled','show/lights','show/camera','outline/enabled']:
            opts.set('/app/viewport/'+key,False)
        mask=opts.get('/persistent/app/viewport/displayOptions')
        if isinstance(mask,int):
            opts.set('/persistent/app/viewport/displayOptions',mask & ~((1<<5)|(1<<6)|(1<<8)))
        opts.set('/app/player/useFixedTimeStepping',False)
        opts.set('/app/player/playEveryFrame',False)
        opts.set('/app/player/minFrameRate',8)
        opts.set('/rtx/rendermode','RaytracedLighting')
        opts.set('/rtx/post/motionblur/enabled',False)
        # Keep thin rails stable. These settings belong to this Kit process.
        opts.set('/rtx-transient/dlssg/enabled',False)
        opts.set('/rtx/post/aa/op',3)
        for _ in range(20):await app.next_update_async()
        viewport=get_active_viewport()
        stage=ctx.get_stage()
        stage.SetEditTarget(stage.GetSessionLayer())
        ride=Ride(stage,viewport)
        omni.kit.app._aquafin_signature=ride
        log(('Loaded',len(ride.chapters),len(ride.buttons),str(viewport.camera_path)))
        for _ in range(72):await app.next_update_async()
        ride.subscribe=app.get_update_event_stream().create_subscription_to_pop(ride.tick,name='AquaFin Signature')
        ride.last_wall=time.monotonic()
        start_at=os.environ.get('AF_RIDE_START','1')
        chapter=int(start_at)-1 if start_at.isdigit() else 0
        ride.jump(chapter if 0 <= chapter < len(ride.chapters) else 0,True)
        log('Playback requested')
        await app.next_update_async()
        log(('RTX',tuple(viewport.resolution),'AA',opts.get('/rtx/post/aa/op'),
             'DLSS',opts.get('/rtx/post/dlss/execMode'),'FrameGen',opts.get('/rtx-transient/dlssg/enabled')))
    except Exception:
        log(traceback.format_exc())
        raise

asyncio.ensure_future(start())
