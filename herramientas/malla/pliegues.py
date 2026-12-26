# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
from base import *
from scipy.sparse.linalg import splu
def subdividir(V,F,dat=()):
    from collections import OrderedDict
    n=len(V); E=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1); u,inv=np.unique(E,axis=0,return_inverse=True); m=len(F); a,b,c=(inv[:m]+n,inv[m:2*m]+n,inv[2*m:]+n)
    V2=np.r_[V,(V[u[:,0]]+V[u[:,1]])/2]; F2=np.r_[np.c_[F[:,0],a,c],np.c_[F[:,1],b,a],np.c_[F[:,2],c,b],np.c_[a,b,c]]
    return V2,F2,[np.r_[d,(d[u[:,0]]+d[u[:,1]])/2] for d in dat]
def cotan(V,F):
    n=len(V); I=[];J=[];W=[]; area=np.zeros(n)
    for k in range(3):
        i,j,o=F[:,k],F[:,(k+1)%3],F[:,(k+2)%3]; a,b=V[i]-V[o],V[j]-V[o]; cr=np.linalg.norm(np.cross(a,b),axis=1); w=.5*np.clip((a*b).sum(1)/np.maximum(cr,1e-9),-5,5)
        I+=[i,j];J+=[j,i];W+=[w,w]; np.add.at(area,o,cr/6)
    L=sparse.coo_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(J))),shape=(n,n)).tocsr(); L=L-sparse.diags(np.asarray(L.sum(1)).ravel())
    return L,area
def pliegues(V,F,u0,onda,pasos=60,r=.45,dt=1.2,semilla=3,ruido=.15,g=0.):
    L,A=cotan(V,F); Mi=sparse.diags(1/A); k=2*np.pi/onda; n=len(V); I=sparse.identity(n,format='csr')
    B=I+(Mi@L)/k**2; S=splu((I*(1-dt*r)+dt*(B@B)).tocsc())
    u=u0/np.abs(u0).max()*.8+np.random.default_rng(semilla).normal(0,ruido,n)
    for _ in range(pasos): u=S.solve(u+dt*(g*u*u-u**3))
    return u
def casco(lado,n=14):
    V,F=malla(lado); P=adyacencia(F,len(V)); W=laplace(V,P,n); c=V.mean(0)
    # recupera el tamaño que quita el suavizado
    e=(np.percentile(V,99.5,0)-np.percentile(V,.5,0))/(np.percentile(W,99.5,0)-np.percentile(W,.5,0)); W=(W-W.mean(0))*e; W+= (np.percentile(V,99.5,0)+np.percentile(V,.5,0))/2-(np.percentile(W,99.5,0)+np.percentile(W,.5,0))/2
    return W,F,laplace(dato(lado,'sulc'),P,1)
