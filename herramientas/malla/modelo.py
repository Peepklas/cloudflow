# Cloudflow. Copyright (C) 2026 Peepklas. SPDX-License-Identifier: GPL-3.0-or-later
from pliegues import *
import pickle
def normales(V,F):
    n=np.zeros_like(V); f=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    for k in range(3): np.add.at(n,F[:,k],f)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
def armar(onda=13.5,ns=14):
    out={}
    for l in ('left','right'):
        W,F,s=casco(l,ns); W2,F2,(s2,)=subdividir(W,F,[s]); u=pliegues(W2,F2,s2,onda)
        P2=adyacencia(F2,len(W2)); N=laplace(normales(W2,F2),P2,3); N/=np.linalg.norm(N,axis=1,keepdims=True)
        # que las normales miren hacia afuera
        c=np.array([-32 if l=='left' else 32,-18,12.]); N*=np.sign(((W2-c)*N).sum(1).mean())
        out[l]=dict(V=W2,F=F2,u=u,N=N,s=s2)
    pickle.dump(out,open('modelo.pkl','wb')); return out
if __name__=='__main__':
    m=armar()
    for l,d in m.items(): print(l,d['V'].min(0),d['V'].max(0),np.percentile(d['u'],[1,50,99]))
