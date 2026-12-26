# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
import numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
def rot(az,el):
    a,e=np.radians(az),np.radians(el)
    # mira desde: az=0 frente (+y), 90 lado izquierdo; cámara ortográfica: x' derecha, y' arriba, z' hacia quien mira
    f=np.array([-np.sin(a)*np.cos(e),np.cos(a)*np.cos(e),np.sin(e)]); r=np.array([-np.cos(a),-np.sin(a),0]); u=np.cross(f,r)*-1
    u=np.cross(r,f); u=u if u[2]>=0 else -u
    return np.array([r,u,f])
def dibuja(ax,lineas,az,el,fondo='#17102b',color=(1,1,1),lw=.9,extra=None):
    R=rot(az,el); segs=[];al=[]
    C=np.array([0,-18,14.])
    for L in lineas:
        P=(L-C)@R.T; s=np.stack([P[:-1,:2],P[1:,:2]],1); z=(P[:-1,2]+P[1:,2])/2; segs.append(s); al.append(z)
    s=np.concatenate(segs); z=np.concatenate(al); a=np.clip((z+70)/140,0,1); a=.06+.86*a**2.2
    o=np.argsort(z); ax.add_collection(LineCollection(s[o],colors=np.c_[np.tile(color,(len(o),1)),a[o]],linewidths=lw)); ax.set_xlim(-100,100); ax.set_ylim(-80,80); ax.set_aspect('equal'); ax.set_facecolor(fondo); ax.set_xticks([]); ax.set_yticks([])
def tira(modelos,archivo,vistas=((90,5),(130,18),(180,88),(20,10))):
    f,ax=plt.subplots(len(modelos),len(vistas),figsize=(5*len(vistas),4*len(modelos)),squeeze=False)
    for i,(n,l) in enumerate(modelos):
        for j,v in enumerate(vistas): dibuja(ax[i][j],l,*v)
        ax[i][0].set_title(f'{n}: {len(l)} líneas, {sum(map(len,l))} puntos',fontsize=10)
    plt.tight_layout(); plt.savefig(archivo,dpi=60); plt.close()
