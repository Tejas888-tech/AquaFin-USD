"""Build the native Signature ride with the Isaac Sim 5.1 Python runtime."""
import json
import math
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import generate_waterfront_isaac_sim as g
from pxr import Usd, Sdf, Gf, Vt, UsdGeom, UsdLux, UsdShade

STAGE = ROOT/'Signature_Model_Yacht_Dubai.usdc'
MARINA = '/World/'+g.MARINA
VESSEL = MARINA+'/Offshore_Yacht_01'
RIDE = '/World/DubaiRideCam'
COAST = '/World/Dubai'
FPS = 30


def preview(stage, name, rgb, roughness, metal):
    path = '/World/Looks/'+name
    mat = UsdShade.Material.Define(stage, path)
    shader = UsdShade.Shader.Define(stage, path+'/Surface')
    shader.CreateIdAttr('UsdPreviewSurface')
    shader.CreateInput('diffuseColor', Sdf.ValueTypeNames.Color3f).Set(rgb)
    for k,v in [('roughness',roughness),('metallic',metal)]:
        shader.CreateInput(k, Sdf.ValueTypeNames.Float).Set(v)
    mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface')
    return mat


def coast(stage, data, copy):
    # Match the named resort assets to the actual geometry in the USDZ.
    src = {'Cayan':'Context/DubaiMarina/Cayan','Palace':'Context/Palm_Crescent/Atlantis',
           'SailHotel':'Context/Jumeirah/Sail_Hotel','Royal':'Context/Palm_Crescent/Sky_Terraces',
           'Corniche':'Context/Corniche/Towers_0','PalmB':'Context/Palm_Crescent/Palm_0',
           'Yacht':g.MARINA+'/Yacht_01'}
    names = dict(Palace='Atlantis_The_Palm',Royal='Atlantis_The_Royal',Cayan='Cayan_Tower',
                 SailHotel='Burj_Al_Arab',Corniche='Corniche',PalmB='Date_Palm',Yacht='Motor_Yacht')
    for key,placements in data['shared'].items():
        base=COAST+'/'+names[key]
        for i,arr in enumerate(placements):
            x,y,scale=arr[:3]
            z=arr[3] if len(arr)>3 else 2.
            angle=arr[4] if len(arr)>4 else x*1.61
            path=base+('/Item_%03d'%i if len(placements)>1 else '')
            item=UsdGeom.Xform.Define(stage,path)
            item.AddTranslateOp().Set(Gf.Vec3d(-x,y,z))
            item.AddRotateZOp().Set((180+math.degrees(angle))%360)
            item.AddScaleOp().Set(Gf.Vec3f(scale))
            if not i:
                prototype=path+'/Geometry'
                copy('/World/'+src[key]+'/Geometry',prototype)
                assert list(stage.GetPrimAtPath(prototype).GetChildren()), key
            else:
                body=UsdGeom.Xform.Define(stage,path+'/Geometry').GetPrim()
                body.GetReferences().AddInternalReference(prototype)
                body.SetInstanceable(True)

    site=UsdGeom.PointInstancer.Define(stage,COAST+'/Waterfront')
    cache,looks={},{}
    ids,pos,orient,scales=[],[],[],[]
    for kind,color,glass,xyz,rot,size in data['instances']:
        key=(kind,color,glass)
        if key not in cache:
            if (color,glass) not in looks:
                name=('Cladding_' if glass else 'Finish_')+color
                looks[color,glass]=preview(stage,name,g.linear(color),.218 if glass else .61,.39 if glass else .065)
            path=COAST+'/Waterfront/Prototypes/P_%03d'%len(cache)
            m=UsdGeom.Mesh.Define(stage,path)
            verts,idx,normals=data['shapes'][kind]
            points=Vt.Vec3fArray([Gf.Vec3f(*v) for v in zip(*[iter(verts)]*3)])
            m.CreatePointsAttr(points)
            m.CreateFaceVertexCountsAttr(Vt.IntArray([3]*(len(idx)//3)))
            m.CreateFaceVertexIndicesAttr(Vt.IntArray(idx))
            if normals:
                m.CreateNormalsAttr(Vt.Vec3fArray([Gf.Vec3f(*v) for v in zip(*[iter(normals)]*3)]))
                m.SetNormalsInterpolation(UsdGeom.Tokens.vertex)
            m.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(points))
            m.CreateSubdivisionSchemeAttr('none')
            m.CreateDoubleSidedAttr(True)
            m.CreateDisplayColorAttr([g.linear(color)])
            UsdShade.MaterialBindingAPI.Apply(m.GetPrim()).Bind(looks[color,glass])
            cache[key]=(len(cache),path)
        ids.append(cache[key][0])
        pos.append(Gf.Vec3f(*xyz))
        orient.append(Gf.Quath(rot[0],Gf.Vec3h(*rot[1:])))
        scales.append(Gf.Vec3f(*size))
    site.CreatePrototypesRel().SetTargets([v[1] for v in cache.values()])
    site.CreateProtoIndicesAttr(Vt.IntArray(ids))
    site.CreatePositionsAttr(Vt.Vec3fArray(pos))
    site.CreateOrientationsAttr(Vt.QuathArray(orient))
    site.CreateScalesAttr(Vt.Vec3fArray(scales))


def camera(stage,path):
    cam=UsdGeom.Camera.Define(stage,path)
    cam.CreateHorizontalApertureAttr(36)
    cam.CreateVerticalApertureAttr(20.25)
    cam.CreateClippingRangeAttr(Gf.Vec2f(.063,9800))
    return cam


def move(stage,ship,data):
    cam=camera(stage,RIDE)
    cam.GetPrim().SetDisplayName('Dubai | Full ride')
    f=cam.CreateFocalLengthAttr()
    slide,turn=ship.AddTranslateOp(),ship.AddOrientOp(UsdGeom.XformOp.PrecisionDouble)
    eye,look=cam.AddTranslateOp(),cam.AddOrientOp(UsdGeom.XformOp.PrecisionDouble)
    last={}
    def orient(op,q,t):
        o=Gf.Quatd(q[0],Gf.Vec3d(*q[1:])).GetNormalized()
        k=op.GetAttr().GetPath()
        if k in last and Gf.Dot(o,last[k])<0:o=-o
        op.Set(o,t)
        last[k]=o
    dome=UsdLux.DomeLight.Get(stage,'/World/Lighting/Golden_Hour_Dome')
    key=UsdLux.DistantLight.Get(stage,'/World/Lighting/Setting_Sun')
    for t,p,r,c,q,fov,v,u in data['frames']:
        slide.Set(Gf.Vec3d(*p),t)
        eye.Set(Gf.Vec3d(*c),t)
        orient(turn,r,t)
        orient(look,q,t)
        f.Set(10.125/math.tan(math.radians(fov)*.5),t)
        if t%30==0 or t==stage.GetEndTimeCode():
            dusk=max(0,min(1,(u-.49)/.446))
            dusk=dusk*dusk*(3-2*dusk)
            key.GetIntensityAttr().Set(1850-368*dusk,t)
            key.GetColorAttr().Set(Gf.Vec3f(1,.89-.225*dusk,.79-.326*dusk),t)
            key.GetPrim().GetAttribute('xformOp:rotateXYZ').Set(Gf.Vec3f(49+21*dusk,0,-36),t)
            dome.GetIntensityAttr().Set(443-90*dusk,t)
            dome.GetColorAttr().Set(Gf.Vec3f(.938+dusk*.06,.979-.075*dusk,1-dusk*.12),t)
    for op in [slide,turn,eye,look,f]:
        op.Set(op.Get(0))
    for i,(name,level,x,y,yaw,pitch,*_) in enumerate(data['places']):
        if level==3:continue
        floor=g.DECK_Z[level]
        if level==0:
            if y<-6:floor+=.46*((-y-6)/6.89)**2
            if y>14.64:floor-=1.81*min(1,(y-14.64)/2.7)
        a=Gf.Vec3d(x,y,floor+1.67)
        b=a+Gf.Vec3d(math.sin(yaw),-math.cos(yaw),math.tan(pitch))
        view=camera(stage,VESSEL+'/OnBoard/View_%02d'%i)
        view.GetPrim().SetDisplayName(name)
        view.CreateFocalLengthAttr(16.7)
        view.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(a,b,Gf.Vec3d(0,0,1)).GetInverse())


def water(stage,frames):
    # A deep open Gulf, without the island-only depth map at the origin.
    path='/World/Looks/Sea'
    surf=UsdShade.Shader.Get(stage,path+'/Surface')
    albedo=surf.GetInput('diffuseColor')
    albedo.DisconnectSource()
    albedo.Set(g.linear('095769'))
    drift=stage.GetPrimAtPath(path+'/Drift').GetAttribute('inputs:translation')
    drift.Set(Gf.Vec2f(0,stage.GetEndTimeCode()/1800),stage.GetEndTimeCode())
    sea=UsdGeom.Xform.Define(stage,MARINA+'/Open_Gulf')
    sea.AddTranslateOp().Set(Gf.Vec3d(-2200,0,0))
    r=8700
    g.author_meshes(stage,str(sea.GetPath()),{'Sea':([-r,-r,0,r,-r,0,r,r,0,-r,r,0],[0,1,2,0,2,3])},
                    {'Sea':UsdShade.Material.Get(stage,path)})
    # The wake lies on the waterline, independent of hull roll. Break each
    # side into ribbons and short whitecaps that fade out towards the stern.
    import random
    rng=random.Random(83)
    foam=UsdGeom.Xform.Define(stage,MARINA+'/Propeller_Wash')
    tr,rot=foam.AddTranslateOp(),foam.AddRotateZOp()
    for t,p,q,*_ in frames:
        v=Gf.Quatd(q[0],Gf.Vec3d(*q[1:])).Transform(Gf.Vec3d(0,-1,0))
        tr.Set(Gf.Vec3d(*p[:2],0),t)
        rot.Set(math.degrees(math.atan2(v[0],-v[1])),t)
    # Short, scalloped patches of churn riding the water. Group by density
    # so the edges remain broken even when looking back from the swim step.
    for j,color in enumerate(['288995','71bac0','d4ebea']):
        layer=str(foam.GetPath())+'/Foam_%d'%j
        mesh=UsdGeom.Mesh.Define(stage,layer)
        verts,idx,uv=[],[],[]
        for side in [-1,1]:
            for i in range(1480):
                edge=rng.random()<.51
                u=rng.random()**1.45
                y=(-8.4+u*55) if edge else 18.8+u*41
                if edge:
                    x=3.28+.173*(y+8.4)+rng.gauss(0,.19+1.05*u)
                    shift=.205*math.sin(1.63*y)+.09*math.sin(5*y)
                else:
                    x=abs(rng.gauss(1.69,1.27+1.92*u))
                    shift=.273*math.sin(x*4.027+y*.862)
                x+=shift
                w=rng.uniform(.025,.142)*(1-u*.71)*(1.18-j*.21)
                z=.014+j*.006+rng.random()*.032
                n=len(verts)
                along=w*rng.uniform(3.5,8.)
                slant=rng.uniform(-.4,.63) if edge else rng.uniform(-.71,.72)
                phi=rng.random()*6.28
                for k in range(10):
                    v=(k/9-.5)*2
                    mid=x+v*slant*along+w*math.sin(6*v+phi)
                    radius=w*math.sqrt(1.-v*v)*rng.uniform(.4,1.42)
                    for s in [-1,1]:
                        dx=side*(mid+s*radius)
                        dy=y+v*along+rng.uniform(-.038,.038)
                        dz=z*(.51+.75*rng.random())+.018*math.cos(v*2.91)
                        verts.append(Gf.Vec3f(dx,dy,dz))
                        uv.append(Gf.Vec2f(dx/5.8,dy/6.21))
                    if k:
                        a=n+2*k
                        idx.extend([a-2,a-1,a,a,a-1,a+1] if side>0 else [a-1,a-2,a,a-1,a,a+1])
        mesh.CreatePointsAttr(verts)
        mesh.CreateFaceVertexCountsAttr([3]*(len(idx)//3))
        mesh.CreateFaceVertexIndicesAttr(idx)
        mesh.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(Vt.Vec3fArray(verts)))
        mesh.CreateSubdivisionSchemeAttr('none')
        mesh.CreateDoubleSidedAttr(True)
        st=UsdGeom.PrimvarsAPI(mesh).CreatePrimvar('st',Sdf.ValueTypeNames.TexCoord2fArray,UsdGeom.Tokens.vertex)
        st.Set(Vt.Vec2fArray(uv))
        mat=preview(stage,'SeaSpray%d'%j,g.linear(color),.41,.043)
        matpath=str(mat.GetPath())
        shader=UsdShade.Shader.Get(stage,matpath+'/Surface')
        g.bind_surface_maps(stage,matpath,shader,'Sea',g.linear(color))
        shader.GetInput('diffuseColor').DisconnectSource()
        shader.GetInput('roughness').DisconnectSource()
        anim=stage.GetPrimAtPath(matpath+'/Drift').GetAttribute('inputs:translation')
        anim.Set(Gf.Vec2f(0,-92-18*j),1800)
        anim.Set(Gf.Vec2f(0,(-92-18*j)*stage.GetEndTimeCode()/1800.),stage.GetEndTimeCode())
        UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(mat)
        spread=mesh.AddScaleOp()
        for frame in range(0,int(stage.GetEndTimeCode())+4,6):
            t=frame/FPS
            spread.Set(Gf.Vec3f(1+.026*math.sin(3.31*t+j*1.99),1+.011*math.cos(5.37*t+j),1),frame)

def build():
    subprocess.run(['node',str(ROOT/'signature'/'extract.cjs')],cwd=ROOT,check=True)
    data=json.loads((ROOT/'.isaac51'/'coast-ride.json').read_text(encoding='utf8'))
    src=Usd.Stage.Open(str(ROOT/'Dubai_Waterfront_Resort_Twin.usdz'))
    stage=Usd.Stage.CreateInMemory()
    def copy(original,target=None):
        if not Sdf.CopySpec(src.GetRootLayer(),Sdf.Path(original),stage.GetRootLayer(),Sdf.Path(target or original)):
            raise ValueError(original)
    UsdGeom.SetStageMetersPerUnit(stage,1)
    UsdGeom.SetStageUpAxis(stage,UsdGeom.Tokens.z)
    stage.SetTimeCodesPerSecond(FPS)
    stage.SetFramesPerSecond(FPS)
    stage.SetStartTimeCode(0)
    end=data['frames'][-1][0]
    stage.SetEndTimeCode(end)
    world=UsdGeom.Xform.Define(stage,'/World').GetPrim()
    stage.SetDefaultPrim(world)
    world.SetDocumentation('AquaFin | Signature Model Yacht. Scenic, distance-compressed Dubai coast.')
    copy('/World/Looks')
    copy('/World/Lighting')
    subprocess.run(['node',str(ROOT/'signature'/'sky.cjs')],cwd=ROOT,check=True)
    sky=UsdLux.DomeLight.Get(stage,'/World/Lighting/Golden_Hour_Dome')
    sky.GetTextureFileAttr().Set(Sdf.AssetPath('./Materials/SignatureSky.hdr'))
    ship=UsdGeom.Xform.Define(stage,VESSEL)
    ship.GetPrim().SetDisplayName('Signature Model Yacht')
    base=MARINA+'/Yacht_05'
    copy(base+'/Geometry',VESSEL+'/Geometry')
    copy(base+'/Interior',VESSEL+'/Interior')
    for sub in ['/DeckLighting','/BowWave','/SternPoolCam','/SeaTerraceCam','/PoolBarCam','/BowLifeCam']:
        copy(VESSEL+sub)
    for body in stage.GetPrimAtPath(VESSEL+'/BowWave').GetChildren():
        for attr in body.GetAttributes():
            times=attr.GetTimeSamples()
            if not times:continue
            for off in range(1800,end,1800):
                for frame in times:
                    if frame+off<=end:attr.Set(attr.Get(frame),frame+off)
    print('Authoring the Dubai coast',flush=True)
    coast(stage,data,copy)
    move(stage,ship,data)
    water(stage,data['frames'])
    stage.GetRootLayer().customLayerData={
        'cameraSettings':{'boundCamera':RIDE},
        'chapters':json.dumps(data['chapters']),
        'yacht':VESSEL,
        'vessel':'Signature Model Yacht',
        'route':'Dubai Marina to Dubai Creek'}
    print('Exporting',flush=True)
    assert stage.GetRootLayer().Export(str(STAGE))
    result=Usd.Stage.Open(str(STAGE))
    assert result and len(result.GetUsedLayers())>=1
    assert len(list(result.GetPrimAtPath(VESSEL+'/Geometry').GetChildren()))>20
    assert len(list(result.GetPrimAtPath(VESSEL+'/Interior/Cabins').GetChildren()))>12
    for prim in result.Traverse():
        for attr in prim.GetAttributes():
            if attr.GetTypeName()==Sdf.ValueTypeNames.Asset and attr.HasAuthoredValueOpinion():
                a=attr.Get()
                if a and a.path:assert a.resolvedPath,a.path
    for name,frame in data['chapters']:
        p=UsdGeom.Xformable(result.GetPrimAtPath(VESSEL)).ComputeLocalToWorldTransform(frame).ExtractTranslation()
        c=UsdGeom.Camera.Get(result,RIDE).ComputeLocalToWorldTransform(frame).ExtractTranslation()
        assert 12<(p-c).GetLength()<160 and c[2]>1.4
        print(name,frame,tuple(round(x,1) for x in p))
    print('Verified',STAGE.name,STAGE.stat().st_size,'bytes',end/FPS,'seconds')

if __name__=='__main__':
    build()
