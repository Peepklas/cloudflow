#!/usr/bin/env python3
# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
"""El logo en cromo: cada corriente es un tubo y su nota una esfera, con el reflejo de un estudio. Necesita numpy y opencv-python.

    python3 herramientas/cromo.py                  escribe app/icono.js, el ícono de la app instalada
    python3 herramientas/cromo.py logo.png 1024    lo deja en una imagen, del tamaño que se pida
"""
import base64, math, sys
from pathlib import Path
import cv2
import numpy as np

def ss(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def forma(N, grosor=19, bola=30, esc=1.27, arcos=((166,34,304),(110,50,320),(54,66,336))):
    y,x=np.mgrid[0:N,0:N].astype(np.float32); x=(x+.5)/N*512; y=(y+.5)/N*512
    x=(x-256)/esc+264-14; y=(y-256)/esc+256
    H=np.full((N,N),-1e3,np.float32)
    def une(h,k=7):               # unión suave, para que la esfera nazca del tubo
        nonlocal H
        m=np.maximum(H,h); d=np.abs(H-h); H=m+np.where(d<k,(k-d)**2/(4*k),0)*(np.minimum(H,h)>-900)
    cx,cy=264,256
    for r,a0,a1 in arcos:
        dx,dy=x-cx,y-cy; ang=np.degrees(np.arctan2(dy,dx))%360; rad=np.hypot(dx,dy)
        d=np.abs(rad-r)
        # va de a0 a a1 en el sentido de los grados
        fuera=~((ang>=a0)&(ang<=a1))
        p0=(cx+r*math.cos(math.radians(a0)),cy+r*math.sin(math.radians(a0))); p1=(cx+r*math.cos(math.radians(a1)),cy+r*math.sin(math.radians(a1)))
        d=np.where(fuera,np.minimum(np.hypot(x-p0[0],y-p0[1]),np.hypot(x-p1[0],y-p1[1])),d)
        b=bola if r>60 else bola-2
        h=np.where(d<grosor,np.sqrt(np.maximum(grosor**2-d**2,0)),-1e3)
        e=np.hypot(x-p1[0],y-p1[1]); hb=np.where(e<b,np.sqrt(np.maximum(b**2-e**2,0)),-1e3)
        une(h); une(hb)
    return x,y,H,N/512*esc
def entorno(rx,ry,rz,tono):
    """Lo que refleja: techo claro con dos luces, un horizonte oscuro y el piso que vuelve a aclarar."""
    e=ry                                   # arriba 1, abajo -1
    c=np.interp(e,[-1,-.75,-.42,-.16,-.03,.015,.10,.34,.62,.85,1],[.30,.50,.84,.60,.30,.055,.16,.52,.86,.99,1.0])
    c=c+.55*np.exp(-((rx+.55)/.16)**2)*ss(-.05,.35,e)      # ventana a la izquierda
    c=c-.30*np.exp(-((rx-.62)/.20)**2)*ss(-.6,.2,e)*(1-ss(.5,.9,e))
    c=np.clip(c,0,1.25)
    base=np.array([1,1,1.])[None,None]
    col=c[...,None]*base
    col=col*(1-tono*np.array([.13,.055,0.])*ss(-.2,.8,-np.abs(e-.35)+.6)[...,None])        # un velo frío en las medias tintas
    return col
def dibuja(N=512, S=3, **k):
    tono=k.pop('tono',1.); M=N*S; x,y,H,px=forma(M,**k); esc=px
    dentro=H>0
    h=np.where(dentro,H,0)*esc
    h=cv2.GaussianBlur(h,(0,0),.55*S)
    gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)/8
    n=np.dstack([-gx,-gy,np.ones_like(h)]); n/=np.linalg.norm(n,axis=2,keepdims=True)
    # inclina un poco la cámara, así el horizonte no cae justo al medio del tubo
    rx=2*n[...,2]*n[...,0]; ry=-(2*n[...,2]*n[...,1]); rz=2*n[...,2]**2-1
    a=.30; ry,rz=ry*math.cos(a)+rz*math.sin(a),rz*math.cos(a)-ry*math.sin(a)
    c=entorno(rx,ry,rz,tono)
    borde=1-n[...,2]; c=c*(1-.55*ss(.55,1.,borde))[...,None]             # el canto se oscurece y separa del fondo
    # luz general de arriba a la izquierda, y brillos
    g=(1.06-.24*(y/512))[...,None]; c=c*g
    luz=np.array([-.38,-.55,.74]); luz/=np.linalg.norm(luz); b=np.clip((n@luz),0,1)**60; c=c+b[...,None]*.7
    c=np.clip(c,0,1)
    al=dentro.astype(np.float32); al=cv2.GaussianBlur(al,(0,0),.35*S)
    pre=np.dstack([c*al[...,None],al]); pre=cv2.resize(pre.astype(np.float32),(N,N),interpolation=cv2.INTER_AREA)
    # contorno oscuro muy fino: se lee también sobre un fondo claro
    A=pre[...,3]; som=np.clip(cv2.GaussianBlur(cv2.dilate(A,np.ones((3,3))),(0,0),N/512*2.2)*.62,0,1); som=som*(1-A)
    out=np.dstack([pre[...,:3]+som[...,None]*np.array([.07,.07,.09]),A+som])
    col=np.where(out[...,3:]>1e-4,out[...,:3]/np.maximum(out[...,3:],1e-4),0)
    return (np.clip(np.dstack([col[...,::-1],out[...,3]]),0,1)*255+.5).astype(np.uint8)


if __name__=='__main__':
    a=sys.argv[1:]; im=dibuja(int(a[1]) if a[1:] else 256, S=6 if not a[1:] or int(a[1])<=512 else 3)
    if a: cv2.imwrite(a[0],im); print("Logo en",a[0])
    else:
        sale=Path(__file__).resolve().parent.parent/"app/icono.js"; png=cv2.imencode('.png',im,[cv2.IMWRITE_PNG_COMPRESSION,9])[1].tobytes(); cab=sale.read_text(encoding="utf-8").split("window.ICONO")[0]
        sale.write_text(cab+"window.ICONO = 'data:image/png;base64,"+base64.b64encode(png).decode()+"';\n",encoding="utf-8"); print("Ícono en",sale)
