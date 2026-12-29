"""Water and material authoring for the moving Signature yacht only."""
from pathlib import Path
import math
import sys

# Isaac Sim's stand-alone Kit Python ships these libraries in pip_archive.
if sys.platform == "win32" and Path(sys.executable).parents[1].name.lower() == "kit":
    bundles = (Path(sys.executable).parents[2]/"extscache").glob("omni.kit.pip_archive*/pip_prebundle")
    bundle = next((d for d in bundles if (d/"numpy").exists() and (d/"PIL").exists()), None)
    if bundle:
        sys.path.append(str(bundle))

import numpy as np
from PIL import Image
from pxr import UsdGeom, UsdShade, Gf, Sdf, Vt

OUT = Path(__file__).resolve().parents[1]/"Materials"
TYPE = Sdf.ValueTypeNames
WAVE_TILE = 104.0
WIDTH, LENGTH, BOW = 40., 80., -14.


def write_map(name, field):
    pixels = np.rint(np.clip(field, 0., 1.)*255.).astype(np.uint8)
    Image.fromarray(pixels).save(OUT/name, compress_level=3)


def waves():
    """A periodic slope field. Different wave trains have different fetches."""
    n = 2048
    rng = np.random.default_rng(991)
    k = np.fft.fftfreq(n, d=WAVE_TILE/n)
    u, v = np.fft.rfftfreq(n, d=WAVE_TILE/n)[None,:], k[:,None]
    r = np.maximum(.0001, np.hypot(u,v))
    wave = np.zeros((n,n//2+1), dtype=np.complex128)
    for wavelength,heading,width,amplitude in [(13.,.32,.46,.47),(3.4,.55,.52,.84),
                                               (1.05,-.21,.54,.78),(.39,.88,.37,.39)]:
        align = (np.cos(heading)*u+np.sin(heading)*v)/r
        envelope = np.exp(-.5*(np.log(r*wavelength)/width)**2)
        density = envelope*(.08+.92*align**6)/r**2
        white = np.fft.rfft2(rng.standard_normal((n,n)))
        wave += amplitude*white*density
    wave[0,0] = 0.
    wave[:,n//2] = 0.
    wave[n//2,:] = 0.
    x = np.fft.irfft2(1j*u*wave).astype('f')
    y = np.fft.irfft2(1j*v*wave).astype('f')
    # A small, bounded slope gives broad highlights at glancing angles.
    amp = .074/np.sqrt(np.mean(x*x+y*y))
    x *= -amp
    y *= amp
    inv = (1.+x*x+y*y)**(-.5)
    write_map("SignatureGulfNormal.png", .5+.5*np.stack((x*inv,y*inv,inv),axis=-1))


def fade(a, b, x):
    t = np.clip((x-a)/(b-a),0.,1.)
    return t*t*(3.-2.*t)


def noise(x,y,seed):
    """Smooth, periodic noise sampled in metres."""
    table = np.random.default_rng(seed).standard_normal((256,256)).astype('f')
    a,b = np.floor(x).astype('i'),np.floor(y).astype('i')
    u,v = fade(0.,1.,x-a),fade(0.,1.,y-b)
    return ((1.-v)*((1.-u)*table[b%256,a%256]+u*table[b%256,(a+1)%256])
           + v*((1.-u)*table[(b+1)%256,a%256]+u*table[(b+1)%256,(a+1)%256]))


def foam_maps():
    # Colour the wake from trapped air density and advect micro-ripples separately.
    n = 1536
    x = ((np.arange(n,dtype='f')+.5)/n-.5)[None,:]*WIDTH
    mask = np.zeros((n*2,n),dtype='f')
    for i in range(0,2*n,128):
        y = (1.-(np.arange(i,i+128,dtype='f')[:,None]+.5)/(2*n))*LENGTH+BOW
        d = np.abs(x)
        run = np.maximum(y+12.6,0.)
        # Follow the hull to the waterline, then fan out in two divergent waves.
        chine = np.interp(y,[-13.,-11.,-9.,-5.,2.,7.,13.,18.,66.],
                          [.22,1.89,2.68,3.03,3.23,3.99,4.13,4.2,9.4])
        swell = noise(.54*x,.33*y,1)
        rip = noise(1.7*x,.86*y,2)
        fine = noise(5.7*x,3.9*y,3)
        lace = noise(13.*x,10.*y,9)
        shear = .46*swell+.31*rip+.17*fine+.11*lace
        edge = d-chine
        jet = edge-(.1+.017*run)*shear
        bow = np.exp(-((jet-.07)/(.17+.009*run))**2)*fade(-12.6,-9.5,y)*(1.-fade(17.,47.,y))
        wedge = d-2.54-.187*(y+9.)-(.16+.022*run)*shear
        curl = np.exp(-(wedge/(.135+.021*run))**2)*fade(-9.,-2.,y)*(1.-fade(12.,62.,y))
        echo = np.exp(-((wedge+.035*run)/(.07+.009*run))**2)*fade(-4.,8.,y)*(1.-fade(18.,53.,y))
        aft = np.maximum(0.,y-18.)
        vortex = (d-1.69-.026*aft-.40*swell-.17*rip)/(.78+.083*aft)
        prop = np.exp(-vortex*vortex)*fade(17.6,21.,y)*(1.-fade(22.,65.,y))
        trail = np.exp(-(d/(3.7+.099*aft))**2)*fade(18.,21.,y)*(1.-fade(21.,65.,y))
        froth = .93*bow+.78*curl+.44*echo+.81*prop+.28*trail
        filaments = np.exp(-6.7*(.63*rip+.45*fine+.27*lace+.52*swell)**2)
        strength = np.clip(froth*(.47+.38*filaments+.24*fine+.21*rip+.16*lace+.14*swell),0.,.94)
        # Leave the outline clear of all four UV boundaries at every mip.
        mask[i:i+128] = strength*(1.-fade(17.,19.5,d))*fade(-13.5,-12.5,y)*(1.-fade(59.,65.,y))
    white = fade(.20,.86,mask)
    write_map("SignatureWakeMask.png",np.stack((.013+.87*white,.195+.73*white,.26+.7*white),axis=-1))
    luma = np.zeros((768,768),dtype='f')
    for f,w,seed in [(8,.24,5),(16,.17,6),(32,.14,7),(64,.11,8),(128,.08,9)]:
        # Integer frequencies align across the repeat seam.
        rng = np.random.default_rng(seed)
        phase = np.fft.rfft2(rng.standard_normal((768,768)))
        band = np.hypot(np.fft.fftfreq(768)[:,None]*768,np.fft.rfftfreq(768)[None,:]*768)
        field = np.fft.irfft2(phase*np.exp(-((band/f-1)/.49)**2))
        luma += w*field/field.std()
    factor = fade(-.8,.63,luma)
    gx = .13*(np.roll(factor,1,axis=1)-np.roll(factor,-1,axis=1))
    gy = .13*(np.roll(factor,-1,axis=0)-np.roll(factor,1,axis=0))
    write_map("SignatureSpindrift.png",.5+.5*np.stack((gx,gy,np.sqrt(1-gx*gx-gy*gy)),axis=-1))
    return mask

def shader(stage, path, name, shader_id):
    node = UsdShade.Shader.Define(stage,path+"/"+name)
    node.CreateIdAttr(shader_id)
    return node


def texture(stage,path,name,filename,uv,wrap):
    tex = shader(stage,path,name,"UsdUVTexture")
    tex.CreateInput('file',TYPE.Asset).Set(Sdf.AssetPath('./Materials/'+filename))
    tex.CreateInput('st',TYPE.Float2).ConnectToSource(uv)
    tex.CreateInput('sourceColorSpace',TYPE.Token).Set('raw')
    for key in ('wrapS','wrapT'):
        tex.CreateInput(key,TYPE.Token).Set(wrap)
    return tex


def finish_mesh(stage, path, vertices, faces, uv, material):
    mesh = UsdGeom.Mesh.Define(stage,path)
    pts = Vt.Vec3fArray.FromNumpy(np.asarray(vertices,dtype='f'))
    mesh.CreatePointsAttr(pts)
    mesh.CreateFaceVertexCountsAttr(Vt.IntArray([3]*(len(faces)//3)))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray(faces))
    mesh.CreateExtentAttr(UsdGeom.PointBased.ComputeExtent(pts))
    mesh.CreateSubdivisionSchemeAttr('none')
    mesh.CreateDoubleSidedAttr(False)
    mesh.CreateNormalsAttr([Gf.Vec3f(0,0,1)])
    mesh.SetNormalsInterpolation(UsdGeom.Tokens.constant)
    st = UsdGeom.PrimvarsAPI(mesh).CreatePrimvar('st',TYPE.TexCoord2fArray,UsdGeom.Tokens.vertex)
    st.Set(Vt.Vec2fArray.FromNumpy(np.asarray(uv,dtype='f')))
    UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim()).Bind(material)


def gulf(stage, marina, rgb):
    waves()
    path = '/World/Looks/Sea'
    surf = UsdShade.Shader.Get(stage,path+'/Surface')
    base = surf.GetInput('diffuseColor')
    base.DisconnectSource()
    base.Set(rgb)
    surf.GetInput('metallic').Set(0.)
    surf.CreateInput('ior',TYPE.Float).Set(1.333)
    rough = surf.GetInput('roughness')
    rough.DisconnectSource()
    rough.Set(.225)
    n = UsdShade.Shader.Get(stage,path+'/NormalMap')
    n.GetInput('file').Set(Sdf.AssetPath('./Materials/SignatureGulfNormal.png'))
    n.GetInput('scale').Set(Gf.Vec4f(2,2,2,1))
    n.GetInput('bias').Set(Gf.Vec4f(-1,-1,-1,0))
    drift = UsdShade.Shader.Get(stage,path+'/Drift').GetInput('translation').GetAttr()
    drift.Clear()
    drift.Set(Gf.Vec2f(0,0))
    drift.Set(Gf.Vec2f(0,0),0)
    drift.Set(Gf.Vec2f(1.,-1.),stage.GetEndTimeCode())

    # Keep the horizon continuous. Gently bend texture coordinates over
    # the sailing channel to break up the parallel bands of a tiled plane.
    plane = UsdGeom.Xform.Define(stage,marina+'/Open_Gulf')
    plane.AddTranslateOp().Set(Gf.Vec3d(-2200.,0.,0.))
    xs = [-8700]+list(range(-2800,2801,20))+[8700]
    ys = [-8700]+list(range(-800,801,20))+[8700]
    verts,indices,uv = [],[],[]
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):
            a = len(verts)
            verts.append((x,y,0.))
            u = x+4.2*math.sin(.029*y+.016*x)+2.1*math.sin(.035*x-.012*y)
            v = y+4.8*math.sin(.023*x+.013*y)+2.7*math.sin(.033*y-.026*x)
            uv.append((u/WAVE_TILE,v/WAVE_TILE))
            if i and j:
                b = a-len(xs)
                indices.extend((b-1,b,a,b-1,a,a-1))
    finish_mesh(stage,str(plane.GetPath())+'/Sea',verts,indices,uv,UsdShade.Material.Get(stage,path))


def crests(stage, path, field, mat):
    """Clip a continuous elevation field at the foam edge, with no alpha card."""
    # Average 4 x 4 texels before triangulating so tiny flecks don't strobe
    # when the yacht occupies only a few hundred pixels on the screen.
    h,w = field.shape
    z = field[::-1].reshape(h//4,4,w//4,4).mean(axis=(1,3))
    ny,nx = z.shape
    ids = np.arange(nx*ny,dtype=np.int32).reshape(ny,nx)[:-1,:-1].ravel()
    cells = ids[:,None] + np.array([[0,1,nx, nx,1,nx+1]],np.int32)
    tri = cells.reshape(-1,3)
    field = z.ravel()
    coverage = field[tri]
    threshold = .293
    keep = coverage>threshold
    count = keep.sum(axis=1)
    # Store each grid vertex and crossing once. Shared edges meet precisely.
    y,x = np.indices(z.shape)
    uv = np.stack(((x.ravel()+.5)/nx,(y.ravel()+.5)/ny),axis=1)
    v = np.column_stack((uv,field))
    faces = [tri[count==3]]
    points = [v]
    start = len(v)
    for case in (1,2):
        which = count==case
        # Rotate (without changing winding) to put the lone inside or outside
        # vertex at the first corner, then intersect both adjacent edges.
        lone = np.argmax(keep[which] if case==1 else ~keep[which],axis=1)
        abc = np.take_along_axis(tri[which],(lone[:,None]+np.arange(3))%3,axis=1)
        a,b,c = abc.T
        edges = np.concatenate([abc[:,[0,1]],abc[:,[0,2]]])
        edges.sort(axis=1)
        unique,index = np.unique(edges,axis=0,return_inverse=True)
        l,r = v[unique[:,0]],v[unique[:,1]]
        u = ((threshold-l[:,2])/(r[:,2]-l[:,2])).clip(.055,.945)
        points.append(l+(r-l)*u[:,None])
        d,e = (start+index).reshape(2,-1)
        if case==1:
            faces.append(np.column_stack((a,d,e)))
        else:
            faces.extend([np.column_stack((d,b,c)),np.column_stack((d,c,e))])
        start += len(unique)
    used, idx = np.unique(np.concatenate(faces).ravel(),return_inverse=True)
    u,v,bubbles = np.concatenate(points)[used].T
    # Raised, aerated crests. All faces are above z=0, including at full roll.
    xyz = np.column_stack(((u-.5)*WIDTH,BOW+v*LENGTH,.017+.039*bubbles))
    finish_mesh(stage,path,xyz,idx.astype('i').tolist(),np.column_stack((u,v)),mat)


def wake(stage, marina, frames):
    density = foam_maps()
    plume = UsdGeom.Xform.Define(stage,marina+'/Propeller_Wash')
    origin,turn = plume.AddTranslateOp(),plume.AddRotateZOp()
    prev = None
    for t,p,q,*_ in frames:
        bow = Gf.Quatd(q[0],Gf.Vec3d(*q[1:])).Transform(Gf.Vec3d(0,-1,0))
        heading = math.degrees(math.atan2(bow[0],-bow[1]))
        if prev is not None:
            heading = prev+math.remainder(heading-prev,360.)
        origin.Set(Gf.Vec3d(p[0],p[1],0.),t)
        turn.Set(heading,t)
        prev = heading
    path = '/World/Looks/PropWash'
    mat = UsdShade.Material.Define(stage,path)
    surface = shader(stage,path,'Surface','UsdPreviewSurface')
    surface.CreateInput('roughness',TYPE.Float).Set(.48)
    surface.CreateInput('metallic',TYPE.Float).Set(0.)
    surface.CreateInput('ior',TYPE.Float).Set(1.333)
    st = shader(stage,path,'Coordinates','UsdPrimvarReader_float2')
    st.CreateInput('varname',TYPE.String).Set('st')
    uv = st.CreateOutput('result',TYPE.Float2)
    mask = texture(stage,path,'FoamCoverage','SignatureWakeMask.png',uv,'clamp')
    surface.CreateInput('diffuseColor',TYPE.Color3f).ConnectToSource(mask.CreateOutput('rgb',TYPE.Float3))
    current = shader(stage,path,'FoamFlow','UsdTransform2d')
    current.CreateInput('in',TYPE.Float2).ConnectToSource(uv)
    current.CreateInput('scale',TYPE.Float2).Set(Gf.Vec2f(4.,4.))
    advect = current.CreateInput('translation',TYPE.Float2)
    advect.Set(Gf.Vec2f(0,0))
    advect.Set(Gf.Vec2f(0,0),0)
    advect.Set(Gf.Vec2f(0,-108.),stage.GetEndTimeCode())
    normals = texture(stage,path,'FoamNormal','SignatureSpindrift.png',current.CreateOutput('result',TYPE.Float2),'repeat')
    normals.CreateInput('scale',TYPE.Float4).Set(Gf.Vec4f(2,2,2,1))
    normals.CreateInput('bias',TYPE.Float4).Set(Gf.Vec4f(-1,-1,-1,0))
    surface.CreateInput('normal',TYPE.Normal3f).ConnectToSource(normals.CreateOutput('rgb',TYPE.Float3))
    mat.CreateSurfaceOutput().ConnectToSource(surface.ConnectableAPI(),'surface')
    crests(stage,str(plume.GetPath())+'/Whitewater',density,mat)


def finish_materials(stage):
    # Dielectric glass and gelcoat should not have a metallic mirror lobe.
    # Keep metal on the rail fittings and preserve the cabin glazing opacity.
    for name, rough, metal in [
        ('MarineGlass',.155,0.),('PoolGlass',.118,0.),('MarineSteel',.285,.74),
        ('PearlHull',.235,.035),('ReefGlass',.213,.085),('LagoonPane',.223,.095),
        ('LagoonShade',.217,.105),('SatinRail',.413,.49),('Glint',.245,.24)]:
        s = UsdShade.Shader.Get(stage,'/World/Looks/'+name+'/Surface')
        if s:
            s.GetInput('roughness').Set(rough)
            s.GetInput('metallic').Set(metal)
    for name, r in [('PoolRipple',.165),('Lagoon',.175)]:
        s = UsdShade.Shader.Get(stage,'/World/Looks/'+name+'/Surface')
        if s:
            s.GetInput('metallic').Set(0.)
            s.CreateInput('ior',TYPE.Float).Set(1.333)
            rough = s.GetInput('roughness')
            rough.DisconnectSource()
            rough.Set(r)
    for prim in stage.GetPrimAtPath('/World/Looks').GetChildren():
        if prim.GetName().startswith('Cladding_'):
            s = UsdShade.Shader.Get(stage,str(prim.GetPath())+'/Surface')
            s.GetInput('roughness').Set(.263)
            s.GetInput('metallic').Set(.155)


def clean_faces(stage, path):
    """Remove coincident triangles and collapsed caps, keeping UV seams intact."""
    removed = 0
    for prim in stage.GetPrimAtPath(path).GetChildren():
        if not prim.IsA(UsdGeom.Mesh):
            continue
        mesh = UsdGeom.Mesh(prim)
        ix = np.asarray(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
        triangles = np.asarray(mesh.GetPointsAttr().Get())[ix]
        edges = triangles[:,1:]-triangles[:,:1]
        area = np.linalg.norm(np.cross(edges[:,0],edges[:,1]),axis=1)
        # Quantize only for comparison. Retain original authored positions.
        q = np.rint(triangles.astype('d')*1e5).astype('i8').reshape(-1,3)
        ids = np.unique(q,axis=0,return_inverse=True)[1].reshape(-1,3)
        kept = np.unique(np.sort(ids,axis=1),axis=0,return_index=True)[1]
        kept = np.sort(kept[area[kept]>1e-10])
        if len(kept)==len(ix):
            continue
        removed += len(ix)-len(kept)
        corners = (3*kept[:,None]+np.arange(3)).ravel()
        for var in UsdGeom.PrimvarsAPI(prim).GetPrimvars():
            if var.GetInterpolation()!=UsdGeom.Tokens.faceVarying:
                continue
            if var.IsIndexed():
                var.SetIndices(Vt.IntArray.FromNumpy(np.asarray(var.GetIndices())[corners]))
            else:
                assert var.GetPrimvarName()=='st'
                var.Set(Vt.Vec2fArray.FromNumpy(np.asarray(var.Get())[corners]))
        if mesh.GetNormalsInterpolation()==UsdGeom.Tokens.faceVarying:
            mesh.GetNormalsAttr().Set(Vt.Vec3fArray.FromNumpy(np.asarray(mesh.GetNormalsAttr().Get())[corners]))
        mesh.GetFaceVertexCountsAttr().Set(Vt.IntArray([3]*len(kept)))
        mesh.GetFaceVertexIndicesAttr().Set(Vt.IntArray.FromNumpy(ix[kept].ravel()))
    return removed
