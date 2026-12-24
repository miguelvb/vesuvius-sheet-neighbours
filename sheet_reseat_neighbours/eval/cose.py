"""Rebuild the links between grid neighbours from the stored phases, as stitch() does while the model runs."""
import numpy as np

import sheet_split as S


def cose(p,z):
    """Rebuild the links of every cube and add the missing ones between neighbouring cubes."""
    idx=z['idx'];cen=z['lineas'][:,40].astype(np.float32);g,v=p['g'],p['v'];sh=v.shape;I=np.arange(v.size).reshape(sh);a0=0;E=[];suma=np.zeros(v.size,complex);tr={}
    for b in np.unique(np.floor((g[v][:,::-1]+S.STEP/2)/S.STEP).astype(int),axis=0):
        lo=(b*S.STEP-S.SIDE//2)[::-1].astype(np.float32);q=g-lo;u=v&((q>=S.MARGIN)&(q<S.SIDE-S.MARGIN)).all(-1);k=int(u.sum())
        if k<4 or not np.array_equal(idx[a0:a0+k],I[u]):
            continue   # empty cube: the program did not store it
        f=np.full(sh,np.nan,np.float32);f[u]=cen[a0:a0+k];a0+=k;m=u&np.isfinite(f);suma[I[m]]+=np.exp(2j*np.pi*f[m])
        for A,B in((np.s_[:-1],np.s_[1:]),(np.s_[:,:-1],np.s_[:,1:])):
            w=np.isfinite(f[A])&np.isfinite(f[B]);E.append((I[A][w],I[B][w],(f[B]-f[A])[w]))
    assert a0==len(idx),f'cubes rebuilt wrongly: {a0} of {len(idx)}'
    ya=set();N=v.size
    for i,j,_ in E:ya.update((i*N+j).tolist())
    fr=np.angle(suma)/2/np.pi;hay=np.abs(suma)>0;nu=0
    for A,B in((np.s_[:-1],np.s_[1:]),(np.s_[:,:-1],np.s_[:,1:])):
        i,j=I[A].ravel(),I[B].ravel();w=hay[i]&hay[j];i,j=i[w],j[w];w=~np.isin(i*N+j,np.fromiter(ya,int));i,j=i[w],j[w];d=fr[j]-fr[i];E.append((i,j,(d-np.round(d)).astype(np.float32)));nu+=len(i)
    p['edges']=E;return nu

