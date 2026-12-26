# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
from lineas import *
import base64, json, fast_simplification as fs
from scipy.spatial import ConvexHull
CB=np.array([0,-60,-34.]); RB=np.array([47,27,21.])
def ncap(L,c,r): n=(L-c)/r**2; return n/np.linalg.norm(n,axis=1,keepdims=True)
def nhem(k,L):
    d=m[('left','right')[k]]; T=arbol[k]; return d['N'][T.query(L)[1]]
arbol=[cKDTree(m[l]['V']) for l in ('left','right')]
def cer(P): return CB+P*RB
def abanico():
    """Cerebelo: planos que se abren desde el tallo, como una concha."""
    ls=[]; e=np.array([-.80,.12])   # eje (y,z) en la esfera unidad, adelante
    for g in np.arange(-78,84,8.6):
        a=np.radians(g); d=np.array([-np.cos(a),np.sin(a)])*np.array([1,1]); d=np.array([-np.cos(a),np.sin(a)])
        d=np.array([-1*np.cos(a),np.sin(a)]); o=np.array([.80,.12])
        x=np.sin(np.linspace(-1,1,45)*1.5); fila=[]
        for xi in x:
            # punto más lejano del plano dentro del círculo de radio sqrt(1-x²)
            r2=1-xi*xi; b=o@d; c=o@o-r2; D=b*b-c
            if D<0: continue
            t=-b+np.sqrt(D); p=o+t*d; ver=1-.13*np.exp(-(xi/.12)**2); fila.append([xi*1.0,p[0]*ver,p[1]*ver+.018*np.sin(xi*22+g)])
        if len(fila)>8:
            P=np.array(fila); ls.append((2,0,cer(P)))
    return ls
def tubo(t): return -24-24*t, 9.5+8*np.exp(-((t-.24)/.14)**2)-3*t
def tallo_largo():
    ls=[]
    for g in np.arange(0,360,30):
        a=np.radians(g+12); t=np.linspace(0,1,14); ey,r=tubo(t); ls.append((3,0,np.c_[np.cos(a)*r*1.05,ey+np.sin(a)*r*.8,-20-74*t]))
    return ls
def ntallo(L):
    t=(-20-L[:,2])/74; ey,_=tubo(t); n=np.c_[L[:,0],(L[:,1]-ey)*1.25,0*t]; return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
def anillos(paso):
    ls=[]
    for z in np.arange(-26,-92,-paso):
        t=(-20-z)/74; ey,r=tubo(t); a=np.linspace(0,2*np.pi,25); ls.append((3,int(round(z/paso)),np.c_[np.cos(a)*r*1.05,ey+np.sin(a)*r*.8,0*a+z]))
    return ls
def elipses(paso,eje):
    ls=[]; e=CB[eje]; R=RB[eje]
    for v in np.arange(np.floor((e-R)/paso)*paso+paso/2,e+R,paso):
        h=(v-e)/R
        if abs(h)>.97: continue
        r=np.sqrt(1-h*h); a=np.linspace(0,2*np.pi,61); u=np.cos(a)*r; w=np.sin(a)*r; o=.03*np.sin(9*a)
        P=np.zeros((61,3)); P[:,eje]=h; ot=[i for i in range(3) if i!=eje]; P[:,0]=u*(1+o); P[:,ot[1]]=w*(1+o)
        if eje==2: P[:,1]*=1-.13*np.exp(-(P[:,0]/.14)**2)
        ls.append((2,int(round(v/paso-.5)),cer(P)))
    return ls
def normal(k,L): return nhem(k,L) if k<2 else ncap(L,CB,RB) if k==2 else ntallo(L)
def octa(n):
    n=n/np.abs(n).sum(1,keepdims=True); x,y,z=n.T; s=lambda v:np.where(v>=0,1,-1)
    return np.where((z<0)[:,None],np.c_[(1-np.abs(y))*s(x),(1-np.abs(x))*s(y)],np.c_[x,y])
b64=lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def codifica(ls):
    H=[];O=[];D=[];Q=[]
    for k,tag,L in ls:
        M=[L[0]]
        for a,b in zip(L[:-1],L[1:]):
            n=int(np.ceil(np.abs(b-a).max()/12.4)) or 1; M+= [a+(b-a)*i/n for i in range(1,n+1)]
        L=np.array(M); o=np.round(L[0]*20).astype('<i2'); act=o/20.; O.append(o)
        for p in L[1:]: d=np.clip(np.round((p-act)*10),-127,127).astype('i1'); act=act+d/10.; D.append(d)
        Q.append(np.round(octa(normal(k,L))*127).astype('i1')); H.append([k,tag,len(L)])
    return dict(h=b64(np.array(H,'<i2')),o=b64(np.array(O,'<i2')),d=b64(np.array(D,'i1')),q=b64(np.concatenate(Q))), sum(h[2] for h in H)
def poli(nv=250):
    V=[];F=[];K=[]
    def une(v,f,k):
        n=sum(map(len,V)); V.append(v); F.append(f+n); K.extend([k]*len(f))
    for k,l in enumerate(('left','right')):
        W,Fa,_=casco(l,12); S,_=malla(l,'sphere'); S=S/100
        ix=lejanos(W,nv,int(W[:,1].argmax())); h=ConvexHull(S[ix]); f=h.simplices.copy(); s=S[ix]
        n=np.cross(s[f[:,1]]-s[f[:,0]],s[f[:,2]]-s[f[:,0]]); m=(n*s[f].mean(1)).sum(1)<0; f[m]=f[m][:,::-1]
        # gira lados cuando el otro diagonal es más corto, para que los triángulos queden parejos
        v=W[ix]
        for _ in range(8):
            E={}; cambios=0
            for q,(a,b,c) in enumerate(f):
                for x,y,z in ((a,b,c),(b,c,a),(c,a,b)): E.setdefault((min(x,y),max(x,y)),[]).append((q,x,y,z))
            tocadas=set()
            for (x,y),l2 in E.items():
                if len(l2)!=2: continue
                (q1,a,b,c),(q2,_,_,d)=l2
                if q1 in tocadas or q2 in tocadas or (min(c,d),max(c,d)) in E: continue
                L1,L2=np.linalg.norm(v[a]-v[b]),np.linalg.norm(v[c]-v[d])
                if L2<L1*.92:
                    n1=np.cross(v[d]-v[a],v[c]-v[a]); n2=np.cross(v[b]-v[d],v[c]-v[d]); n0=np.cross(v[b]-v[a],v[c]-v[a])
                    if n1@n0>0 and n2@n0>0: f[q1]=[a,d,c]; f[q2]=[d,b,c]; tocadas|={q1,q2}; cambios+=1
            if not cambios: break
        vol=np.einsum('ij,ij->i',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]])).sum()
        if vol<0: f=f[:,::-1]
        une(v,f,k)
    r=np.random.default_rng(5); i=np.arange(60)+.5; ph=np.arccos(1-2*i/60); th=np.pi*(1+5**.5)*i; S=np.c_[np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)]; h=ConvexHull(S); f=h.simplices.copy()
    c=S[f].mean(1); nn=np.cross(S[f[:,1]]-S[f[:,0]],S[f[:,2]]-S[f[:,0]]); mal=(nn*c).sum(1)<0; f[mal]=f[mal][:,::-1]; S2=S.copy(); S2[:,1]*=1-.13*np.exp(-(S[:,0]/.2)**2); une(cer(S2),f,2)
    v=[];f=[]; ts=np.linspace(0,1,7)
    for j,t in enumerate(ts):
        ey,r=tubo(t); a=np.linspace(0,2*np.pi,8)[:-1]+j*.45; v+=list(np.c_[np.cos(a)*r*1.05,ey+np.sin(a)*r*.8,0*a-20-74*t])
    for j in range(6):
        for i in range(7): a,b,c_,d=j*7+i,j*7+(i+1)%7,(j+1)*7+i,(j+1)*7+(i+1)%7; f+=[[a,c_,b],[b,c_,d]]
    une(np.array(v),np.array(f),3)
    V=np.concatenate(V);F=np.concatenate(F);K=np.array(K)
    # todas las caras mirando hacia afuera
    cen=[np.array([-31,-18,12.]),np.array([31,-18,12.]),CB,None]
    for k in range(3):
        j=K==k; n=np.cross(V[F[j,1]]-V[F[j,0]],V[F[j,2]]-V[F[j,0]]); s=((V[F[j]].mean(1)-cen[k])*n).sum(1); print('parte',k,'caras',j.sum(),'al revés',(s<0).mean().round(3))
        if (s<0).mean()>.5: F[j]=F[j][:,::-1]
    j=K==3; n=np.cross(V[F[j,1]]-V[F[j,0]],V[F[j,2]]-V[F[j,0]]); s=(ntallo(V[F[j]].mean(1))*n).sum(1)
    if (s<0).mean()>.5: F[j]=F[j][:,::-1]
    return V,F,K
def lejanos(P,n,ini=0):
    s=[ini]; d=np.linalg.norm(P-P[ini],axis=1)
    while len(s)<n: i=int(d.argmax()); s.append(i); d=np.minimum(d,np.linalg.norm(P-P[i],axis=1))
    return np.array(s)
def sitios(n=520):
    P=[];N=[];K=[]
    for k,l in enumerate(('left','right')):
        d=m[l]; sg=-1 if k==0 else 1; ok=(d['u']>.35)&(d['N'][:,0]*sg>-.15)&(d['V'][:,2]>-34)&(d['N'][:,2]>-.55); P.append(d['V'][ok]);N.append(d['N'][ok]);K+= [k]*ok.sum()
    P=np.concatenate(P);N=np.concatenate(N); i=lejanos(P,n,int(np.argmin(np.linalg.norm(P-np.array([-62,-5,20.]),axis=1)))); return P[i],N[i]
def puntos(n=3300):
    P=[];N=[];U=[]
    r=np.random.default_rng(2)
    for k,l in enumerate(('left','right')):
        d=m[l]; sg=-1 if k==0 else 1; ok=~((d['N'][:,0]*sg<-.5)&(np.abs(d['V'][:,0])<14)); P.append(d['V'][ok]);N.append(d['N'][ok]);U.append(d['u'][ok])
    P=np.concatenate(P);N=np.concatenate(N);U=np.concatenate(U); j=r.choice(len(P),20000,replace=False); i=j[lejanos(P[j],n)]
    ex=np.concatenate([L[::2] for _,_,L in abanico()]); et=np.concatenate([L[::1] for _,_,L in tallo_largo()])
    return np.r_[P[i],ex,et],np.r_[N[i],ncap(ex,CB,RB),ntallo(et)],np.r_[U[i],0*ex[:,0]+.4,0*et[:,0]+.4],np.r_[(P[i][:,0]>0).astype(int),0*ex[:,0]+2,0*et[:,0]+3].astype(int)
if __name__=='__main__':
    pl=[(k,0,L) for k,L in hacer_pliegues(.4)]+[(k,t,simplifica(L,.35)) for k,t,L in abanico()+tallo_largo()]
    cz=[(k,t,simplifica(L,.45)) for k,t,L in capas(eje=2,paso=5.2)]+[(k,t,simplifica(L,.4)) for k,t,L in elipses(5.2,2)+anillos(5.2)]
    cy=[(k,t,simplifica(L,.45)) for k,t,L in capas(paso=6.2)]+[(k,t,simplifica(L,.4)) for k,t,L in elipses(6.2,1)+anillos(6.2)]
    out={}
    for n,ls in (('pliegues',pl),('capas',cz),('cortes',cy)): out[n],np_=codifica(ls); print(n,len(ls),'líneas',np_,'puntos',sum(map(len,out[n].values())),'letras')
    V,F,K=poli(); out['malla']=dict(v=b64(np.round(V*20).astype('<i2')),f=b64(F.astype('<i2')),k=b64(K.astype('i1'))); print('malla',len(V),len(F),sum(map(len,out['malla'].values())))
    P,N=sitios(); out['sitios']=dict(p=b64(np.round(P*20).astype('<i2')),q=b64(np.round(octa(N)*127).astype('i1'))); print('sitios',len(P),sum(map(len,out['sitios'].values())))
    P,N,U,K=puntos(); out['puntos']=dict(p=b64(np.round(P*20).astype('<i2')),q=b64(np.round(octa(N)*127).astype('i1')),u=b64(np.round(np.clip(U,-1,1)*127).astype('i1')),k=b64(K.astype('i1'))); print('puntos',len(P),sum(map(len,out['puntos'].values())))
    cab='''// Cerebros hechos de líneas, para el mapa. Archivo generado: no se edita a mano.
// La superficie de base es fsaverage5, de FreeSurfer (The General Hospital Corporation, Boston). Los pliegues, las capas, los cortes y la malla se calcularon a partir de ella.
// Su licencia va completa en licencia-freesurfer.txt, y tiene que acompañar a este archivo si se copia.
'''
    SALE=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','app','cerebros.js')
    open(SALE,'w',encoding='utf-8').write(cab+'window.Cerebros='+json.dumps(out,separators=(',',':'))+";\ndispatchEvent(new Event('cerebros'));\n"); print('archivo',os.path.getsize(SALE))
