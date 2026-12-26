# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
from modelo import *; from ver import *
from scipy.spatial import cKDTree
m=pickle.load(open('modelo.pkl','rb'))
C0=np.array([0,-18,12.])
def simplificar(L,tol):
    # Douglas-Peucker sin recursión
    n=len(L); keep=np.zeros(n,bool); keep[0]=keep[-1]=True; pila=[(0,n-1)]
    while pila:
        a,b=pila.pop()
        if b-a<2: continue
        d=L[b]-L[a]; q=L[a+1:b]-L[a]; dd=(d*d).sum(); t=np.clip(q@d/dd,0,1) if dd>1e-9 else np.zeros(len(q)); e=np.linalg.norm(q-t[:,None]*d,axis=1); i=int(e.argmax())
        if e[i]>tol: k=a+1+i; keep[k]=True; pila+=[(a,k),(k,b)]
    return L[keep]
def cerrada(L): return np.allclose(L[0],L[-1])
def simplifica(L,tol):
    if cerrada(L) and len(L)>8:
        h=len(L)//2; return np.r_[simplificar(L[:h+1],tol),simplificar(L[h:],tol)[1:]]
    return simplificar(L,tol)
def suaviza_linea(L,n=3):
    c=cerrada(L)
    for _ in range(n):
        if c: Q=L[:-1]; Q=.25*np.roll(Q,1,0)+.5*Q+.25*np.roll(Q,-1,0); L=np.r_[Q,Q[:1]]
        else: L=np.r_[L[:1],.25*L[:-2]+.5*L[1:-1]+.25*L[2:],L[-1:]]
    return L
def partir(L,ok):
    """Se queda con los tramos donde ok es cierto."""
    out=[];a=None
    for i,v in enumerate(ok):
        if v and a is None: a=i
        if (not v or i==len(ok)-1) and a is not None:
            b=i if not v else i+1
            if b-a>4: out.append(L[a:b])
            a=None
    return out
def hacer_pliegues(tol=.35):
    ls=[]
    for k,l in enumerate(('left','right')):
        d=m[l]; T=cKDTree(d['V']); sg=-1 if l=='left' else 1
        for L in isolineas(d['V'],d['F'],d['u'],0):
            if len(L)<12: continue
            L=suaviza_linea(L); j=T.query(L)[1]; n=d['N'][j]; medio=(n[:,0]*sg<-.55)&(np.abs(L[:,0])<16)
            for t in partir(L,~medio):
                if np.linalg.norm(np.diff(t,axis=0),axis=1).sum()>14: ls.append((k,simplifica(t,tol)))
    return ls
def cerebelo():
    ls=[]; c=np.array([0,-60,-33.]); R=np.array([47,27,21.])
    for g in np.arange(-168,100,10.5):
        a=np.radians(g); t=np.linspace(-1,1,37)*1.36; x=np.sin(t); r=np.cos(t)**.62; vermis=1-.16*np.exp(-(x/.13)**2); borde=1-.06*np.exp(-((np.abs(x)-.0)/.05)**2)
        y=np.cos(a+.10*np.sin(6*t))*r*vermis; z=np.sin(a+.10*np.sin(6*t))*r*vermis
        P=c+np.c_[x*R[0],-y*R[1]*np.sign(1),z*R[2]]; ls.append((2,P))
    return ls
def tallo():
    ls=[]
    for g in np.arange(0,360,30):
        a=np.radians(g+12); t=np.linspace(0,1,16); ey=-24-24*t; ez=-20-74*t; r=9.5+8*np.exp(-((t-.24)/.14)**2)-3*t
        ls.append((3,np.c_[np.cos(a)*r*1.05,ey+np.sin(a)*r*.8,ez]))
    return ls
def capas(paso=6.2,h=2.1,eje=1,incl=0.):
    ls=[]
    for k,l in enumerate(('left','right')):
        d=m[l]; V=d['V']+d['N']*(h*np.tanh(d['u']*3))[:,None]; a=np.radians(incl); e=np.zeros(3); e[eje]=1; e=np.array([0,np.cos(a),np.sin(a)]) if eje==1 else np.array([0,np.sin(a),np.cos(a)])
        q=V@e
        for n in np.arange(np.floor(q.min()/paso)*paso+paso/2,q.max(),paso):
            for L in isolineas(V,d['F'],q,n):
                if len(L)>14: ls.append((k,int(round(n/paso-.5)),simplifica(suaviza_linea(L,1),.3)))
    return ls
