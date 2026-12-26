# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
import numpy as np, nibabel as nib, os, nilearn
from scipy import sparse
D=os.path.join(os.path.dirname(nilearn.__file__),'datasets','data','fsaverage5')
def gii(n): return nib.load(f'{D}/{n}.gii.gz')
def malla(lado, tipo='pial'):
    g=gii(f'{tipo}_{lado}'); return np.asarray(g.darrays[0].data,float), np.asarray(g.darrays[1].data,int)
def dato(lado,n): return np.asarray(gii(f'{n}_{lado}').darrays[0].data,float)
def adyacencia(F,n):
    i=np.r_[F[:,0],F[:,1],F[:,2]]; j=np.r_[F[:,1],F[:,2],F[:,0]]
    A=sparse.coo_matrix((np.ones(len(i)*2),(np.r_[i,j],np.r_[j,i])),shape=(n,n)).tocsr(); A.data[:]=1
    return sparse.diags(1/np.asarray(A.sum(1)).ravel())@A
def suavizar(V,P,n,lam=.5,mu=-.53):
    for _ in range(n): V=V+lam*(P@V-V); V=V+mu*(P@V-V)
    return V
def laplace(V,P,n,lam=.5):
    for _ in range(n): V=V+lam*(P@V-V)
    return V
def isolineas(V,F,s,nivel):
    """Corta los triángulos donde s cruza el nivel y une los pedazos en líneas."""
    s=s-nivel; s=np.where(s==0,1e-9,s); seg=[]
    from collections import defaultdict
    pts={}; vec=defaultdict(list)
    def p(a,b):
        k=(min(a,b),max(a,b))
        if k not in pts: t=s[a]/(s[a]-s[b]); pts[k]=V[a]+t*(V[b]-V[a])
        return k
    for f in F:
        neg=[v for v in f if s[v]<0]; pos=[v for v in f if s[v]>0]
        if not neg or not pos: continue
        solo,otros=(neg[0],pos) if len(neg)==1 else (pos[0],neg)
        k1=p(solo,otros[0]); k2=p(solo,otros[1]); vec[k1].append(k2); vec[k2].append(k1)
    usados=set(); lineas=[]
    for ini in sorted(vec,key=lambda k:len(vec[k])):
        if ini in usados: continue
        L=[ini]; usados.add(ini); act=ini
        while True:
            sig=[k for k in vec[act] if k not in usados]
            if not sig: break
            act=sig[0]; usados.add(act); L.append(act)
        cerrada=len(L)>2 and ini in vec[L[-1]]
        if cerrada: L.append(ini)
        lineas.append(np.array([pts[k] for k in L]))
    return lineas
