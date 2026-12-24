"""Turns drawings into text: every spot gets the letter with the closest shape, and one of six inks. Used by eye.py and train.py."""
import io
import cv2, numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont
from make import FALLBACK, MONO, esc, small_font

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

cw,ch=1280/192,12; FS=cw/.6                          # size of a character cell in the finished picture
STYLE=lambda extra='':f'@font-face{{font-family:J;src:url(data:font/woff2;base64,{small_font(CHARS+extra)}) format("woff2")}}text{{font:700 {FS:.3f}px {FALLBACK};white-space:pre;text-rendering:geometricPrecision}}.a{{fill:#fff}}.b{{fill:#bdbdbd}}.c{{fill:#7a7a7a}}.d{{fill:#474747}}.r{{fill:#ff1f4b}}.s{{fill:#a3081f}}'

def write(A,im,red,levels=(.72,.36,.17),share=.13,gain=1):
    """light 0..1 and a red mask -> one frame of text"""
    g,m=A.glyphs(np.clip(im*gain,0,1)); C,R=A.c,A.r; rm=red.reshape(R,SY,C,SX).mean((1,3)); lum=im.reshape(R,SY,C,SX).transpose(0,2,1,3).reshape(R,C,-1); top=np.sort(lum,-1)[...,-14:].mean(-1); t=levels
    return rows(g,np.where(rm>share,np.where(top>.42,'r','s'),np.where(top>t[0],'a',np.where(top>t[1],'b',np.where(top>t[2],'c','d')))),cw,ch)

def film(frames,starts,D,B=6):
    """Plays the frames, each from its start until the next one. Frames sit in blocks of B: only one block exists on screen, and one frame in it shows, so it stays light to play."""
    ends=list(starts[1:])+[D]; loop=f'dur="{D:g}s" repeatCount="indefinite"'
    def turn(what,on,off,a,b):
        part=(b-a)/D; last=b>D-1e-6; key=f'{int(part*1e7-(0 if part*1e7%1==0 else .5))/1e7:.7f}' if last else f'{part+.0004/D:.6f}'      # a hair of overlap between frames, none where the loop starts again
        return f'<animate attributeName="{what}" values="{on};{off}" keyTimes="0;{key}" calcMode="discrete" begin="{-(D-a) if a else 0:.6f}s" {loop}/>'
    out=''
    for s in range(0,len(frames),B):
        e=min(s+B,len(frames)); hide=' display="none"' if s else ''
        out+=f'<g{hide}>{turn("display","inline","none",starts[s],ends[e-1])}'+''.join(f'<g{" visibility=%shidden%s"%(chr(34),chr(34)) if i else ""}>{turn("visibility","visible","hidden",starts[i],ends[i])}{frames[i]}</g>' for i in range(s,e))+'</g>'
    return out
