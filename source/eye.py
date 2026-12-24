"""The moving eye at the top of the profile. It draws an eye whose iris is a camera lens, frame by frame, and turns every frame into text.

    pip install numpy opencv-python-headless pillow fonttools brotli
    python source/eye.py

The words come from "eye" in profile.json. If they have not changed, nothing is drawn. Use "python source/eye.py again" to draw it anyway.
"""
import io, json, sys
import cv2, numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from make import DISPLAY, HERE, MONO, OUT, esc, outline, small_font, stop

# ---------------------------------------------------------------- pictures into text
CHARS=" .'`,:;-_~=+^\"!|/\\()<>[]{}*?xvczsnuoLJTYIl17iftrjCOQ0ZXUwmqpdbkhaeAHKNMW#%&8@$B"
SX,SY=5,9                                            # samples inside one character cell
_f=TTFont(MONO); _f.flavor=None; _b=io.BytesIO(); _f.save(_b); PLAIN=_b.getvalue()
def masks(cw,ch,fs):
    S=8; f=ImageFont.truetype(io.BytesIO(PLAIN),int(fs*S)); out=[]
    for c in CHARS:
        im=Image.new('L',(int(cw*S),int(ch*S))); ImageDraw.Draw(im).text((0,int(ch*S*.80)),c,font=f,fill=255,anchor='ls')
        out.append(cv2.resize(np.asarray(im,np.float32)/255,(SX,SY),interpolation=cv2.INTER_AREA))
    return np.stack(out).reshape(len(CHARS),-1)
class Ascii:
    def __init__(s,cols,rows,cw,ch,fs):
        s.c,s.r,s.cw,s.ch,s.fs=cols,rows,cw,ch,fs; s.m=masks(cw,ch,fs); s.prev=None
        s.full=s.m.mean(1).max(); s.b=cv2.GaussianBlur(s.m.reshape(-1,SY,SX).transpose(1,2,0),(3,3),.7).transpose(2,0,1).reshape(len(CHARS),-1)
    def size(s): return s.c*SX,s.r*SY
    def glyphs(s,g,keep=.012):
        """g: grey picture 0..1 at size(); returns index of the best character per cell"""
        cells=g.reshape(s.r,SY,s.c,SX).transpose(0,2,1,3).reshape(-1,SX*SY)
        mean=cells.mean(1,keepdims=True); lift=np.maximum(mean,1e-4)
        want=np.clip(cells*.98,0,1)**.92*np.clip(.52+mean*.62,0,1)
        d=(want**2).sum(1,keepdims=True)-2*want@s.b.T+(s.b**2).sum(1)[None]
        d/=SX*SY; best=d.argmin(1)
        if s.prev is not None:
            i=np.arange(len(best)); stay=d[i,s.prev]-d[i,best]<keep; best=np.where(stay,s.prev,best)
        best=np.where(mean[:,0]<.035,0,best); s.prev=best
        return best.reshape(s.r,s.c),mean.reshape(s.r,s.c)
def rows(idx,ink,cw,ch,y0=0,x0=0,gap=40):
    """One frame as svg text. Characters of one ink share a string, with spaces between them, so a frame needs few elements.
    A long gap starts a new string at its own x, which stops small width differences from adding up."""
    out=[]
    for r in range(idx.shape[0]):
        line=''.join(CHARS[i] for i in idx[r]); y=f'{y0+(r+.8)*ch:.1f}'
        for cl in sorted(set(k for k,c in zip(ink[r],line) if c!=' ')):
            at=[c for c in range(len(line)) if line[c]!=' ' and ink[r][c]==cl]; run=[at[0]]
            for c in at[1:]+[None]:
                if c is None or c-run[-1]>gap:
                    t=[' ']*(run[-1]-run[0]+1)
                    for q in run: t[q-run[0]]=line[q]
                    out.append(f'<text class="{cl}" x="{x0+run[0]*cw:.1f}" y="{y}">{esc("".join(t))}</text>'); run=[]
                run.append(c)
    return ''.join(out)

# ---------------------------------------------------------------- the eye
W,H=960,360; Y,X=np.mgrid[0:H,0:W].astype(np.float32)
CX,CY=628.,190.; RX,UP,LO=262.,128.,74.; R=112.
ss=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
line=lambda d,w: 1-ss(w*.5,w*.5+1.6,np.abs(d))
rng=np.random.default_rng(7)
def curve(u,p,sk): u=np.clip(u,-1,1); v=u-sk*(1-u*u); return np.clip(1-np.abs(v)**p,0,1)**.86
U=(X-CX)/RX; IN=np.abs(U)<1
TILT=-15*U
def lids(o):
    top=CY+10+TILT-(UP+10)*curve(U,2.15,-.10)*o+(LO-14)*curve(U,2.5,.12)*(1-o)
    low=CY+10+TILT+LO*curve(U,2.5,.12)*(.80+.20*o)
    return top,low
def lashes(o,img):
    # sweeping strokes that follow the lid as it moves
    top,low=lids(o); c=img.copy()
    for k,u in enumerate(np.linspace(-.80,.97,25)):
        x=CX+u*RX; xi=int(np.clip(x,0,W-1)); y=top[0,xi]; L=(30+34*ss(-.7,.9,u))*(.82+.18*np.sin(k*2.4)); a=np.radians(-90+62*u+(1-o)*(118+18*u)*(1 if o<1 else 0))
        pts=[]
        for t in np.linspace(0,1,9):
            b=a+np.radians((-26 if u<.05 else -34)*t*(o*2-1)); pts.append((x+np.cos(a*.5+b*.5)*L*t,y+np.sin(a*.5+b*.5)*L*t))
        for i in range(8):
            w=max(1,int(round(4.2*(1-i/8)))); cv2.line(c,tuple(int(v*8) for v in pts[i]),tuple(int(v*8) for v in pts[i+1]),float(.95-.35*i/8),w,cv2.LINE_AA,3)
    for k,u in enumerate(np.linspace(-.55,.88,15)):
        x=CX+u*RX; y=low[0,int(x)]+2; L=13+9*max(0,u); a=np.radians(90-48*u); cv2.line(c,(int(x*8),int(y*8)),(int((x+np.cos(a)*L)*8),int((y+np.sin(a)*L)*8)),.42,1,cv2.LINE_AA,3)
    return c
NOI=cv2.GaussianBlur(rng.random((H,W)).astype(np.float32),(0,0),2.2); NOI=(NOI-NOI.min())/(NOI.max()-NOI.min())
def scene(o,gx,gy,ap,turn,wave,time):
    """o lid 0..1, g gaze, ap aperture radius, turn focus ring angle, wave radius of the ripple (or <0). Returns light and red mask."""
    top,low=lids(o); hole=ss(-1,1.2,Y-top)*ss(-1,1.2,low-Y)*IN
    ix,iy=CX+gx,CY-6+gy; dx,dy=X-ix,Y-iy; r=np.hypot(dx,dy); th=np.arctan2(dy,dx)
    # white of the eye
    ball=.50-.34*np.clip(np.abs(U),0,1)**1.4-.36*np.exp(-(Y-top)/26.)-.30*ss(R+40,R+2,r)+.10*ss(CY,CY+70,Y)
    # skin: soft light that dies away from the eye, a crease above, a fold below
    away=np.where(Y<top,top-Y,Y-low); away=np.where(IN,away,np.hypot((np.abs(U)-1)*RX,(Y-CY-10-TILT)))
    skin=.16*np.exp(-np.clip(away,0,None)/46)*(1.15-.5*(U*.5+.5))+.03*(NOI>.62)*np.exp(-away/120)
    cu=CY-8+TILT*1.15-(UP+44)*curve(U*.93,2.0,-.12)*(.80+.20*o); crease=line(Y-cu,3.4)*np.clip(1-np.abs(U*.86+.02)**5,0,1)*(np.abs(U)<1.02)*.62
    cl=CY+34+TILT+(LO+20)*curve(U*1.05,2.2,.1); fold=line(Y-cl,2.0)*np.clip(1-((U-.05)/.62)**2,0,1)*(np.abs(U)<.7)*.30
    # the lens
    A=(th+turn)%(2*np.pi); lens=np.zeros_like(X); red=np.zeros_like(X)
    lens+=.95*line(r-(R-2),3.2)                                               # rim
    tick=(np.cos(A*36)>.72)&(r>R*.80)&(r<R*.915); big=(np.cos(A*9)>.985)&(r>R*.74)&(r<R*.915); lens+=.62*tick+.95*big
    lens+=.04*((r>R*.72)&(r<R*.95))
    ring=line(r-R*.695,4.4); red+=ring; lens+=.95*ring
    # nine blades closing around the pupil
    n=9; tw=.55+.9*(1-ap/62.); B=(th+tw+.0)%(2*np.pi/n)-np.pi/n; poly=r*np.cos(B)/np.cos(np.pi/n); inner=r<R*.66
    k=np.floor(((th+tw)%(2*np.pi))/(2*np.pi/n)); pid=ss(ap-1.3,ap+1.3,poly)
    # each blade edge runs from a corner of the hole outwards along the side of the polygon
    a0=k*2*np.pi/n-tw; ex=dx*np.cos(a0+np.pi/n)+dy*np.sin(a0+np.pi/n); ey=-dx*np.sin(a0+np.pi/n)+dy*np.cos(a0+np.pi/n)
    side=ap*np.tan(np.pi/n); m=np.zeros_like(X)
    for j in range(n):
        q=j*2*np.pi/n-tw+np.pi/n; nx=dx*np.cos(q)+dy*np.sin(q); tx=-dx*np.sin(q)+dy*np.cos(q); m=np.maximum(m,line(nx-ap*np.cos(np.pi/n)*1.0,3.4)*(tx>-side*1.0))
    metal=.20+.17*np.cos(th*2-1.0+k*.35)+.07*np.sin(k*2.1)
    glass=metal*pid; lens+=inner*np.maximum(glass*(1-.75*line(0*r,1)*0),.98*m*pid)
    lens=np.where(inner&(pid<.5),.02,lens)
    # light on the glass
    hl=np.exp(-(((dx+40)/21)**2+((dy+42)/14)**2)**2)*1.1+.75*np.exp(-(((dx-44)/9)**2+((dy-44)/6)**2))+.10*ss(R*.99,R*.6,r)*ss(-10,-70,dx*.5+dy)
    lens=np.clip(lens+hl*(r<R*.97),0,1); red*=(hl<.5)
    iris=r<R; body=np.where(iris,lens*(1-.42*np.exp(-(Y-top)/15.)),np.clip(ball,0,1))
    img=skin+crease*(1-hole)+fold*(1-hole); img=img*(1-hole)+body*hole
    lid=line(Y-(top-2.5),9.5*(.72+.4*np.clip(U,-1,1)))*IN; img=np.maximum(img,lid*1.0); img=np.maximum(img,line(Y-low-1,2.6)*IN*.55)
    img=lashes(o,img.astype(np.float32)); redm=red*hole*iris*(1-lid)
    if wave>=0:
        d=np.hypot(X-ix,Y-iy); w=np.exp(-((d-wave)/11)**2)*np.clip(1.25-wave/760,0,1); on=(NOI>.36)*w*(1-hole); img=np.maximum(img,on*.8); redm=np.maximum(redm,(on>.12)&(on*.8>=img-.02))
    return np.clip(img,0,1).astype(np.float32),redm.astype(np.float32),(ix,iy)

# ---------------------------------------------------------------- what it does in 8 seconds
C,Rw,cw,ch=192,40,1280/192,12; FS=1280/192/.6; N=96; FPS=12; D=N/FPS
A=Ascii(C,Rw,cw,ch,FS); PC,PR,PX=96,30,308; AP=Ascii(PC,PR,cw,ch,FS)      # the phone cut keeps the eye and puts the name under it
def ease(t,a,b): t=np.clip((t-a)/(b-a),0,1); return t*t*(3-2*t)
def state(i):
    s=i/FPS                                   # 8 seconds
    gx=-40*(ease(s,1.0,1.25)-ease(s,2.5,2.75))+38*(ease(s,2.5,2.75)-ease(s,3.9,4.2)); gy=-7*(ease(s,1.0,1.25)-ease(s,2.5,2.75))+5*(ease(s,2.5,2.75)-ease(s,3.9,4.2))
    ap=42+3*np.sin(s*2*np.pi/2)*(1-ease(s,3.6,4.2)+ease(s,7,7.6))
    ap+=-9*(ease(s,1.3,1.7)-ease(s,2.3,2.6))+9*(ease(s,2.8,3.2)-ease(s,3.7,4.1))-26*(ease(s,4.3,5.0)-ease(s,5.7,6.9))
    if 5.24<=s<5.42: ap=1.5                   # the shutter
    turn=.9*ease(s,1.2,1.8)-1.7*ease(s,2.7,3.4)+1.6*ease(s,4.3,5.1)-.8*ease(s,6.1,7.2)
    o=1-ease(s,5.55,5.75)+ease(s,5.85,6.15); o=o-.72*(ease(s,.45,.55)-ease(s,.6,.75))
    wave=(s-5.3)*430 if 5.3<=s<7.4 else -1
    return o,gx,gy,max(ap,1.5),turn,wave
def draw(A,im,red):
    g,m=A.glyphs(np.clip(im*1.06,0,1)); C,Rw=A.c,A.r; rm=red.reshape(Rw,SY,C,SX).mean((1,3)); lum=im.reshape(Rw,SY,C,SX).transpose(0,2,1,3).reshape(Rw,C,-1); top=np.sort(lum,-1)[...,-14:].mean(-1)
    return rows(g,np.where(rm>.13,np.where(top>.42,'r','s'),np.where(top>.72,'a',np.where(top>.36,'b',np.where(top>.17,'c','d')))),cw,ch)
def build(name,W,H,EH,frames,pos,k,glow,texts,corner,rec):
    """W,H picture; k size of the focus brackets. Only one frame exists on screen at a time (display), so it stays light to play."""
    q=corner; loop=f'dur="{D:g}s" repeatCount="indefinite"'
    def extra(i):
        s=i/FPS; near=ease(s,4.2,4.7)*(s<5.5); z=1-.28*near; op=.55+.45*near
        if s>=5.5: z,op=(1.06,.35) if s<5.58 else (1,.55*ease(s,6.4,7.0))
        mix=lambda a,b:round(a+(b-a)*near); m=round(168*k*z); l=round(38*k*z); x,y=round(pos[i][0]),round(pos[i][1])
        o=f'<path d="M{x-m} {y-m+l}V{y-m}h{l}M{x+m-l} {y-m}h{l}v{l}M{x+m} {y+m-l}v{l}h-{l}M{x-m+l} {y+m}h-{l}v-{l}" fill="none" stroke="#{mix(255,220):02x}{mix(255,20):02x}{mix(255,60):02x}" stroke-opacity="{op:.2f}" stroke-width="3"/>' if op>.02 else ''
        return o+f'<circle cx="{rec[0]}" cy="{rec[1]}" r="7" fill="#dc143c"{"" if i%24<12 else " opacity=%s.15%s"%(chr(34),chr(34))}/>'
    frames=[f+extra(i) for i,f in enumerate(frames)]
    def turn(what,on,off,part,at):
        last=at+part*D>D-1e-6; key=f'{int(part*1e7-(0 if part*1e7%1==0 else .5))/1e7:.7f}' if last else f'{part+.00003:.5f}'      # a hair of overlap between frames, none where the loop starts again
        return f'<animate attributeName="{what}" values="{on};{off}" keyTimes="0;{key}" calcMode="discrete" begin="{-(D-at) if at else 0:.6f}s" {loop}/>'
    B=6; film=''.join(f'<g{" display=%snone%s"%(chr(34),chr(34)) if s else ""}>{turn("display","inline","none",B/N,s/FPS)}'+''.join(f'<g{" visibility=%shidden%s"%(chr(34),chr(34)) if i else ""}>{turn("visibility","visible","hidden",1/N,i/FPS)}{frames[i]}</g>' for i in range(s,s+B))+'</g>' for s in range(0,N,B))   # a block of 6 exists for half a second, and one frame in it shows
    head=f'''<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(ABOUT)}">
<!-- words: {esc(WORDS)} -->
<defs><radialGradient id="g" gradientUnits="userSpaceOnUse" cx="{glow[0]}" cy="{glow[1]}" r="{glow[2]}"><stop offset="0" stop-color="#3d0000" stop-opacity=".75"/><stop offset=".55" stop-color="#1c0205" stop-opacity=".8"/><stop offset="1" stop-color="#0d0d0d"/></radialGradient><clipPath id="c"><rect width="{W}" height="{H}" rx="10"/></clipPath></defs>
<style>@font-face{{font-family:J;src:url(data:font/woff2;base64,{FONT}) format("woff2")}}text{{font:700 {FS:.3f}px J,ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;white-space:pre;text-rendering:geometricPrecision}}.a{{fill:#fff}}.b{{fill:#bdbdbd}}.c{{fill:#7a7a7a}}.d{{fill:#474747}}.r{{fill:#ff1f4b}}.s{{fill:#a3081f}}</style>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#0d0d0d"/><rect width="{W}" height="{H}" fill="url(#g)"/>'''
    tail=f'''<path d="M{q} {q+38}V{q}H{q+38}M{W-q-38} {q}H{W-q}V{q+38}M{W-q} {H-q-38}V{H-q}H{W-q-38}M{q+38} {H-q}H{q}V{H-q-38}" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="3"/>
{texts}</g></svg>'''
    for n,svg in((name,head+film+tail),(name.replace('.svg','-still.svg'),head+frames[0]+tail)):
        if n!='hero-phone-still.svg': (OUT/n).write_text(svg,'utf-8',newline='\n'); print('drew',n)

if __name__=='__main__':
    me=json.loads((HERE/'profile.json').read_text('utf-8'))['eye']; above,below,name=me['above'],me['below'],me['name']; WORDS=json.dumps(me,ensure_ascii=False,sort_keys=True).replace('--','- -')
    old=OUT/'hero.svg'
    if old.exists() and f'<!-- words: {esc(WORDS)} -->' in old.read_text('utf-8') and 'again' not in sys.argv: print('the eye already shows these words'); sys.exit()
    for t in(above,below):
        if len(t)>34: stop(f'"{t}" is too long for the eye. 34 letters fit.')
    if len(name)!=2: stop('"name" needs two words, one for each line.')
    ABOUT=f'{" ".join(name)}, {above}. {below[:1].upper()+below[1:]}. An eye made of text, with a camera lens for an iris, looks around, focuses and takes a picture.'; FONT=small_font(CHARS)
    big=[]; pos=[]; small=[]; at=[]; cut=lambda q:cv2.resize(q[:,PX:PX+640].astype(np.float32),(480,270),interpolation=cv2.INTER_AREA)
    for i in range(N):
        o,gx,gy,ap,turn,wave=state(i); im,red,(ix,iy)=scene(o,gx,gy,ap,turn,wave,i/FPS)
        if i==int(5.3*FPS): im=np.clip(1-im,0,1)*.85*np.exp(-(np.hypot((X-ix)/250,(Y-iy)/190))**4); red*=0      # one bright frame when it fires
        big.append(draw(A,im,red)); pos.append((ix*4/3,iy*4/3)); small.append(draw(AP,cut(im),cut(red))); at.append((ix-PX,iy))
    T=lambda f,t,z,x,y,c,o='':f'<path d="{outline(f,t,z,x,y)[0]}" fill="{c}"{o}/>'; edge=' stroke="#0d0d0d" stroke-width="10" stroke-linejoin="round" paint-order="stroke"'
    fit=lambda t,z,room:min(z,z*room/outline(DISPLAY,t,z,0,0)[1]); z=min(fit(w,118,436) for w in name); one=' '.join(name)
    build('hero.svg',1280,480,480,big,pos,1,(838,250,640),T(DISPLAY,name[0],z,54,206,'#fff',edge)+T(DISPLAY,name[1],z,54,318,'#fff',edge)+T(MONO,above,21.5,58,92,'#bdbdbd')+T(MONO,below,21.5,58,370,'#ff3b5c'),28,(1216,62))
    build('hero-phone.svg',640,560,360,small,at,.75,(320,190,460),T(MONO,above,25,46,388,'#bdbdbd')+T(DISPLAY,one,fit(one,74,550),43,468,'#fff')+T(MONO,below,25,46,522,'#ff3b5c'),20,(584,54))
