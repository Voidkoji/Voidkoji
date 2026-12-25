"""The train window. A student looks out at the town of voidkoji.github.io under a red sun, and station boards show where the journey goes.

    pip install numpy opencv-python-headless pillow fonttools brotli
    python source/train.py

The three stations come from "train" in profile.json: the one behind, the one where the train stands now, and the one ahead.
If they have not changed, nothing is drawn. Use "python source/train.py again" to draw it anyway.
"""
import json, sys
import cv2, numpy as np
from letters import FS, STYLE, SX, SY, Ascii, ch, cw, film, write
from make import DISPLAY, HERE, MONO, OUT, describe, esc, outline, stop

ART=str(HERE/'art')+'/'
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
pic=lambda n:cv2.imread(ART+n+'.webp',cv2.IMREAD_UNCHANGED).astype(np.float32)/255

# ---------------------------------------------------------------- the ride: stand, leave, stop at the next station, pass the old one slowly, come back
ALL=8400                                             # length of the loop line in pixels of the drawing
SPAN=ALL/23                                          # distance between two masts
KEYS=((0,0),(2.6,0),(4.1,1),(5.3,1),(7.0,0),(11.0,0),(12.4,1),(12.8,1),(13.6,.28),(14.5,.28),(15.3,1),(15.5,1),(17.0,0)); D=17.0
DT=1/240; _t=np.arange(0,D,DT); _v=np.zeros_like(_t)
for (a,x),(b,y) in zip(KEYS,KEYS[1:]): q=(_t>=a)&(_t<b); _v[q]=x+(y-x)*ss(a,b,_t[q])
_v*=ALL/(_v.sum()*DT); _p=np.cumsum(_v)*DT
def swing():                                         # the hanging straps lean back when the train pulls and forward when it brakes
    acc=np.gradient(_v,DT); th=w=0.; out=np.zeros_like(_t)
    for _ in range(3):
        for i in range(len(_t)): w+=(-23*th-2.1*w-acc[i]/150)*DT; th+=w*DT; out[i]=th
    return out
_s=swing()
at=lambda q,t:float(np.interp(t,_t,q))
def clock():                                         # twelve pictures a second while things move, fewer while the train stands
    t,out=0.,[]
    while t<D-1e-6: out.append(round(t,5)); t+=1/12 if 2.6<=t<7.9 or t>=11 else 1/6 if t>=7.9 else 1/4 if t>=.9 else 1/12
    return out

# ---------------------------------------------------------------- the view
def houses(h,seed=5,share=.5):
    """The houses as flat planes and clean edges, with some windows lit: light, red, cover. The stains and small things of the painting would only be noise in text."""
    m,l=pic('mid-a'),pic('mid-l'); k=m.shape[0]/h; a=m[...,3]; lum=m[...,:3].mean(-1); G=cv2.bilateralFilter(l[...,1],9,.12,7)*a; B=cv2.bilateralFilter(l[...,0],9,.08,7)*a
    pane=((m[...,0]-m[...,2]>.09)&(lum<.36)&(a>.5)).astype(np.uint8); n,lab,st,_=cv2.connectedComponentsWithStats(cv2.morphologyEx(pane,cv2.MORPH_CLOSE,np.ones((9,9),np.uint8)),connectivity=4); rng=np.random.default_rng(seed); win=np.zeros_like(a); dark=win.copy()
    for x,y,w,q,ar in st[1:]:
        if 22<w<90 and 26<q<84 and ar>.5*w*q: (win if rng.random()<share else dark)[y:y+q,x:x+w]=1
    tone=cv2.GaussianBlur(np.where(G>.62,.46,np.where(G>.12,.17,np.where(B>.5,.035,0))).astype(np.float32),(0,0),1.5)
    s=cv2.GaussianBlur(G+.6*B,(0,0),k*.55); e=np.hypot(cv2.Sobel(s,cv2.CV_32F,1,0),1.25*cv2.Sobel(s,cv2.CV_32F,0,1)); e=np.clip(e/np.percentile(e[a>.5],98)-.30,0,1); w=int(k*2.6)|1; roof=np.clip(a-np.roll(a,w,0),0,1)*a
    im=np.clip(tone+.50*e+.75*roof,0,1)*(1-dark); im=np.maximum(im,np.clip(cv2.dilate(dark,np.ones((w,w)))-dark,0,1)*.42); im=im*(1-win)+win; f=lambda v:cv2.resize(v.astype(np.float32),(int(round(a.shape[1]/k)),h),interpolation=cv2.INTER_AREA)
    return [np.concatenate([q,q],1) for q in(f(im*a),f(win*a),f(a))]
class View:
    def __init__(s,W,H,sun,R,town,cloud,cx,ground,who,tall,straps,win,wires,shift):      # shift: where the town stands, so that the sun is clear at both stops
        s.shift=shift; s.W,s.H,s.sun,s.R,s.g,s.straps,s.win,s.wires=W,H,sun,R,ground,straps,win,wires; Y,X=np.mgrid[0:H,0:W].astype(np.float32); s.X,s.Y=X,Y; d=np.hypot(X-sun[0],Y-sun[1])
        disc=ss(R+1.2,R-1.2,d); glow=.15*np.exp(-np.clip(d-R,0,None)/42)*(d>R); im=(.012+glow)*(1-disc)+disc*(1-.66*ss(sun[1]-R*.9,sun[1]+R*.95,Y)); red=np.maximum(disc,(glow>.03)*1.)
        for y,a,b,th in((-.42,-1.35,-.15,4.5),(-.10,.10,1.40,5.5),(.14,-1.55,-.45,4)):                       # thin bars of cloud across the sun
            c=sun[0]+R*(a+b)/2; hw=R*(b-a)/2; q=np.clip(1-((X-c)/hw)**2,0,1)**.5*th; bar=ss(1,0,np.abs(Y-sun[1]-R*y)-q+.5)*(q>0); im*=1-bar*.98
        i=pic('cloud-bank'); i=cv2.resize(i,(int(i.shape[1]*cloud/i.shape[0]),cloud),interpolation=cv2.INTER_AREA); i=np.concatenate([i,i],1)[:,cx:cx+W]; top=int(sun[1]-R*.12); a=np.zeros((H,W),np.float32); L=a.copy(); n=min(cloud,H-top); a[top:top+n]=i[:n,:,3]; L[top:top+n]=i[:n,:,1]; a[top+n:]=1
        near=np.exp(-((X-sun[0])/(R*1.9))**2); rim=np.clip(a-np.roll(a,3,0),0,1); puff=np.clip(L-cv2.GaussianBlur(L,(0,0),9)+.1,0,1); im=im*(1-a)+a*np.clip(.015+(.8*puff*L)*(.35+.65*near)+rim*(.42+.55*near),0,1); red=red*(1-a)+a*(near>.40)*np.clip(rim*3+(puff>.16),0,1); s.sky,s.skyred=im,red
        s.town=houses(town); s.tile=s.town[0].shape[1]//2; s.top=ground-town+2
        # the student, lit by the lamp inside the train: white shirt, dark hair with a rim, red bag strap
        i=pic('student-summer'); w=int(336*tall/760); i=cv2.resize(i,(w,tall),interpolation=cv2.INTER_AREA); h=min(tall,H-who[1]); x=who[0]-w//2; M=np.zeros((H,W),np.float32); C=np.zeros((H,W,3),np.float32); M[who[1]:who[1]+h,x:x+w]=i[:h,:,3]; C[who[1]:who[1]+h,x:x+w]=i[:h,:,:3]*i[:h,:,3:]; side=1 if sun[0]>who[0] else -1
        lum=C.mean(-1); warm=np.clip((C[...,2]-C[...,0])*2.2-.35,0,1); g=cv2.GaussianBlur(lum,(0,0),1.1); e=np.clip(np.hypot(cv2.Sobel(g,cv2.CV_32F,1,0),cv2.Sobel(g,cv2.CV_32F,0,1))*1.1-.12,0,1); edge=lambda q:np.clip(M-q,0,1); rim=edge(np.roll(M,-6*side,1)); hair=(lum<.33)*np.clip((lum-.085)*3.4,0,.62)*(warm<.1)
        s.man=M; s.manlight=np.clip(np.maximum.reduce([np.clip(lum*.62-.05,0,1)*(lum>.33)*(1-.55*e),hair,rim,edge(np.roll(M,5,0))*.95,edge(np.roll(M,5*side,1))*.85,warm*.8]),0,1)*M; s.manred=np.maximum(rim,warm*(lum>.2))*M
        c=M.reshape(H//SY,SY,W//SX,SX).mean((1,3))>.30; s.cells=c; s.free=1-np.repeat(np.repeat(c,SY,0),SX,1).astype(np.float32)
        b=pic('bits')[...,3]; s.birds=[cv2.resize(b[:240,k*256:k*256+256],(34,32),interpolation=cv2.INTER_AREA) for k in(1,2,3,2)]
    def track(s,p,v):
        """masts and wires beside the track, smeared by speed"""
        W,H=s.W,s.H; n=max(1,min(7,int(abs(v)/12*.22/5)+1)); post=np.zeros((H,W),np.float32); wire=post.copy(); T=s.wires
        for k in range(n):
            q=p+v/12*.22*k/n; a=np.zeros((H,W),np.uint8); b=a.copy(); x=-(q%SPAN)+SPAN*.62-SPAN
            while x<W+SPAN:
                cv2.rectangle(a,(int(x-2),T-22),(int(x+2),s.g+6),255,-1); cv2.line(a,(int(x),T+20),(int(x-40),T),255,2,cv2.LINE_AA); t=np.linspace(0,1,30); cv2.polylines(b,[np.stack([(x-40+t*SPAN)*16,(T-2+26*(1-(2*t-1)**2))*16],1).astype(np.int32)],False,255,1,cv2.LINE_AA,4); cv2.line(b,(int(x-40),T+34),(int(x-40+SPAN),T+34),255,1,cv2.LINE_AA)
                for u in(.17,.34,.5,.66,.83): cv2.line(b,(int(x-40+u*SPAN),int(T-2+26*(1-(2*u-1)**2))),(int(x-40+u*SPAN),T+34),130,1,cv2.LINE_AA)
                x+=SPAN
            post+=a/255.; wire+=b/255.
        return post/n,wire/n
    def frame(s,t):
        p,v,th=at(_p,t),at(_v,t),at(_s,t); im,red=s.sky.copy(),s.skyred.copy(); W,H=s.W,s.H
        for k,(dx,dy) in enumerate(((0,0),(-46,17),(-78,-5))):                                             # three crows cross the sky once in every loop
            x=int(-40+(W+160)*t/D+dx); y=int(s.wires+44+dy+4*np.sin(t*1.9+k)); b=s.birds[int(t*6+k*1.7)%4]; x0,x1=max(0,x),min(W,x+34)
            if x1>x0: q=b[:,x0-x:x1-x]; S=(slice(y,y+32),slice(x0,x1)); on=red[S]>.5; im[S]=im[S]*(1-q)+q*np.where(on,0,.8); red[S]*=1-q
        o=int(p*2*s.tile/ALL+s.shift)%s.tile; l,r,a=[q[:,o:o+W] for q in s.town]; y0=max(0,s.top); h=min(l.shape[0]-(y0-s.top),H-y0); l,r,a=[q[y0-s.top:y0-s.top+h] for q in(l,r,a)]; S=slice(y0,y0+h); im[S]=im[S]*(1-a)+l; red[S]=red[S]*(1-a)+r
        a,b=s.track(p,v); im=im*(1-a)+a*.42; red=red*(a<.4); im=np.maximum(im*(1-b*.6),b*.62); red=red*(b<.35)
        x0,y0,x1,y1=s.win; R=20; dx=np.maximum(np.maximum(x0+R-s.X,s.X-x1+R),0); dy=np.maximum(np.maximum(y0+R-s.Y,s.Y-y1+R),0); out=np.where((s.X<x0)|(s.X>x1)|(s.Y<y0)|(s.Y>y1),99,np.hypot(dx,dy)-R); inside=ss(1,-1,out); im*=inside; red*=inside
        c=np.zeros((H,W),np.uint8); hole=c.copy()
        for i,x in enumerate(s.straps):
            q=th*(1+.07*np.sin(i*2.1)); X=x+np.sin(q)*44; Y=3+np.cos(q)*44; cv2.line(c,(int(x),3),(int(X),int(Y)),120,3,cv2.LINE_AA); e=(int(X+np.sin(q)*13),int(Y+13)); cv2.ellipse(hole,e,(15,14),0,0,360,255,-1); cv2.ellipse(c,e,(13,12),0,0,360,150,4,cv2.LINE_AA)
        h=np.maximum(hole,c)/255.; im=im*(1-h)+c/255.*.95; red=red*(1-(h>.3)); return im*s.free,red*s.free

# ---------------------------------------------------------------- the finished picture
def build(name,view,W,H,EH,board,size,strip):
    """W,H picture; EH height of the window part; board x,y,w,h of a board when the train stands; strip draws the line under the window"""
    A=Ascii(view.W//SX,view.H//SY,cw,ch,FS); T=clock(); bx,by,bw,bh=board; k=4/3; x0,y0,x1,y1=[round(q*k) for q in view.win]; levels=(.70,.38,.17)
    stands=(0.,None,None); here=0.; ahead=at(_p,9.); behind=at(_p,14.05)+(W/2-bw/2-bx)/k
    coach=lambda x,y:f'<rect x="{x}" y="{y}" width="27" height="15" rx="4" fill="#fff"/>'+''.join(f'<rect x="{x+4+i*7}" y="{y+4}" width="5" height="5" fill="#0d0d0d"/>' for i in range(3)); defs=f'<g id="t">{coach(-29,0)}{coach(1,0)}</g>'
    for n,(title,note) in enumerate(STOPS):
        z=min(size,size*(bw-52)/outline(DISPLAY,title,size,0,0)[1]); defs+=f'<g id="b{n}"><path d="M52 {bh}V{y1-by}M{bw-52} {bh}V{y1-by}" stroke="#5a0008" stroke-width="11"/><rect width="{bw}" height="{bh}" rx="8" fill="#0d0d0d" stroke="#dc143c" stroke-width="4"/><path d="{outline(DISPLAY,title,z,26,bh*.53)[0]}" fill="#fff"/>'+(f'<text class="n" x="28" y="{bh*.83:.0f}">{esc(note)}</text>' if n<2 else '')+'</g>'
    frames=[]
    for t in T:
        im,red=view.frame(t); s=write(A,im,red,levels,.30); p=at(_p,t); b=''
        for n,pos in((0,behind),(1,here),(1,here+ALL),(2,ahead)):
            x=round((pos-p)*k+bx)
            if -bw-10<x<W+10:
                b+=f'<use href="#b{n}" x="{x}" y="{by}"/>'
                if n==2:
                    note=STOPS[2][1]; shown=note[:max(0,int((t-7.5)*11))]; blink=t<7.5 or shown==note and int(t*2.4)%2==0; b+=f'<text class="n" x="{x+28}" y="{by+bh*.83:.0f}">{esc(shown)}</text>'+('' if blink else f'<rect x="{x+31+len(shown)*NOTE*.6:.0f}" y="{by+bh*.83-NOTE*.8:.0f}" width="{NOTE*.55:.0f}" height="{NOTE}" fill="#dc143c"/>')
        frames.append(s+(f'<g clip-path="url(#w)">{b}</g>' if b else '')+strip(None,p,(here,ahead,behind)))
    body=film(frames,T,D); man=Ascii(view.W//SX,view.H//SY,cw,ch,FS); m=write(man,view.manlight,view.manred,levels,.30); cover=''
    for r,row in enumerate(view.cells):
        c=np.flatnonzero(row)
        if len(c): cover+=f'M{c[0]*cw:.1f} {r*ch:.0f}h{(c[-1]-c[0]+1)*cw:.1f}v{ch:.0f}h-{(c[-1]-c[0]+1)*cw:.1f}z'
    words=''.join(a+b for a,b in STOPS); g=view.sun; head=f'''<svg xmlns="http://www.w3.org/2000/svg" xml:space="preserve" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{esc(ABOUT)}">
<!-- words: {esc(WORDS)} -->
<defs><radialGradient id="g" gradientUnits="userSpaceOnUse" cx="{g[0]*k:.0f}" cy="{g[1]*k:.0f}" r="{W*.55:.0f}"><stop offset="0" stop-color="#3d0000" stop-opacity=".7"/><stop offset="1" stop-color="#0d0d0d"/></radialGradient><clipPath id="c"><rect width="{W}" height="{H}" rx="10"/></clipPath><clipPath id="w"><rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="26"/></clipPath>{defs}</defs>
<style>{STYLE(words)}.n{{font-size:{NOTE}px;fill:#bdbdbd}}</style>
<g clip-path="url(#c)"><rect width="{W}" height="{H}" fill="#0d0d0d"/><rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="26" fill="url(#g)"/>'''
    tail=f'<rect x="{x0}" y="{y0}" width="{x1-x0}" height="{y1-y0}" rx="26" fill="none" stroke="#fff" stroke-opacity=".6" stroke-width="3"/><path d="{cover}" fill="#0d0d0d"/>{m}{strip(STOPS,None,None)}</g></svg>\n'
    for n,s in((name,head+body+tail),(name.replace('.svg','-still.svg'),head+frames[0]+tail)):
        if n!='train-phone-still.svg': (OUT/n).write_text(s,'utf-8',newline='\n'); print('drew',n,len(s)//1024,'KB',len(T),'pictures')
def wide(stops,p,where):
    X=(120,520,920); y=478
    if stops: return f'<path d="M0 {y}H1280" stroke="#8b0000" stroke-width="5"/>'+''.join(f'<circle cx="{x}" cy="{y}" r="10" fill="{"#dc143c" if n<2 else "#0d0d0d"}" stroke="#dc143c" stroke-width="4"/>{label(a,x-11,y+45,24,"#fff")}{label(b,x-11,y+73,19.5,"#bdbdbd")}' for n,(x,(a,b)) in enumerate(zip(X,stops)))
    h,a,b=where; q=[(h,X[1]),(a,X[2]),(a+(b-a)*.5,1360),(a+(b-a)*.5+1,-90),(b,X[0]),(ALL,X[1])]; x=np.interp(p,[i[0] for i in q],[i[1] for i in q]); return f'<use href="#t" x="{x:.0f}" y="{y-34}"/>'
def tall(stops,p,where):
    Y=(398,454,510); x=48
    if stops: return f'<path d="M{x} 372V560" stroke="#8b0000" stroke-width="5"/>'+''.join(f'<circle cx="{x}" cy="{y}" r="9" fill="{"#dc143c" if n<2 else "#0d0d0d"}" stroke="#dc143c" stroke-width="4"/>{label(a,x+34,y-1,23,"#fff")}{label(b,x+34,y+22,18.5,"#bdbdbd")}' for n,(y,(a,b)) in enumerate(zip(Y,stops)))
    h,a,b=where; q=[(h,Y[1]),(a,Y[2]),(a+(b-a)*.5,610),(a+(b-a)*.5+1,330),(b,Y[0]),(ALL,Y[1])]; y=np.interp(p,[i[0] for i in q],[i[1] for i in q]); return f'<use href="#t" transform="translate({x-19} {y:.0f}) rotate(90)"/>' if y>352 else ''
label=lambda t,x,y,z,c:f'<path d="{outline(MONO,t,z,x,y)[0]}" fill="{c}"/>'

if __name__=='__main__':
    me=json.loads((HERE/'profile.json').read_text('utf-8'))['train']; WORDS=json.dumps(me,ensure_ascii=False).replace('--','- -')
    STOPS=[(i['station'],i['what']) for i in me]
    ABOUT='A student with a camera bag looks out of a train window at a town under a red sun. Station boards pass. '+' '.join(f'{a}: {b}'+('' if b[-1:] in '.?!' else '.') for a,b in STOPS); describe('train.svg',ABOUT); old=OUT/'train.svg'
    if old.exists() and f'<!-- words: {esc(WORDS)} -->' in old.read_text('utf-8') and 'again' not in sys.argv: print('the train already shows these stations'); sys.exit()
    if len(STOPS)!=3: stop('"train" needs three stations: the one behind, the one now, and the one ahead.')
    for a,b in STOPS:
        if len(a)>18: stop(f'the station name "{a}" is too long. 18 letters fit.')
        if len(b)>22: stop(f'"{b}" is too long for a station board. 22 letters fit.')
    NOTE=26; build('train.svg',View(960,324,(556,128),92,232,150,560,304,(806,88),560,(66,206,346,486,626,930),(10,16,950,300),38,529),1280,576,432,(66,112,462,172),62,wide)
    NOTE=22; build('train-phone.svg',View(480,270,(262,112),74,190,120,470,250,(378,86),440,(52,162,272,452),(8,14,472,246),34,625),640,566,360,(26,152,336,138),46,tall)
