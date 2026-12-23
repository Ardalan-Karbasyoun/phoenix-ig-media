"""Original light suspense bed (caper / money-mystery, not horror): soft steady pulse, muted plucks in D minor, light tick, warm pad. No heartbeat, no clashing strings, no booms."""
import numpy as np
from scipy.signal import butter,sosfilt
SR=24000
lp=lambda x,f:sosfilt(butter(2,f,'low',fs=SR,output='sos'),x)
def suspense(dur,drops,seed=5):
    n=int(dur*SR); t=np.arange(n)/SR; r=np.random.default_rng(seed); L={k:np.zeros(n) for k in('kick','bass','pluck','tick','pad')}
    def put(k,at,a,g=1):
        i=int(at*SR)
        if 0<=i<n: a=a[:n-i]; L[k][i:i+len(a)]+=a*g
    q=60/112; x=np.arange(int(.2*SR))/SR; kick=np.sin(2*np.pi*(58*x+4*(1-np.exp(-x*35))))*np.exp(-x*18)
    y=np.arange(int(.04*SR))/SR; tick=np.diff(r.normal(size=len(y)+1))*np.exp(-y*130)
    ch=[(146.83,174.61,220.0),(116.54,146.83,174.61),(98.0,116.54,146.83),(110.0,138.59,164.81)]  # Dm Bb Gm A
    pat=[0,2,1,2,0,2,1,2]
    for b in range(int(dur/q)+1):
        s=b*q; c=ch[(b//4)%4]
        put('kick',s,kick,1 if b%2==0 else .6)
        for k in range(2): put('tick',s+q*(k+.5)/2*1.0,tick,(.6,1)[k])
        for k in range(2):
            z=np.arange(int(.4*SR))/SR; f=c[0]/2; put('bass',s+q*k/2,(np.sin(2*np.pi*f*z)+.4*np.sin(4*np.pi*f*z)+.15*np.sin(6*np.pi*f*z))*np.exp(-z*9)*np.minimum(1,z/.006),(1,.6)[k])
            f=c[pat[(b*2+k)%8]]*2; put('pluck',s+q*k/2,sum(np.sin(2*np.pi*f*h*z)*np.exp(-z*(9+5*h))/h for h in range(1,6))*np.minimum(1,z/.003),(1,.7)[k])
    for b in range(0,int(dur/q)+4,4):
        z=np.arange(int(4.4*q*SR))/SR; e=np.minimum(1,z/.5)*np.minimum(1,(z[-1]-z)/.4); put('pad',b*q,sum(np.sin(2*np.pi*f*(1+d)*z) for f in ch[(b//4)%4] for d in(-.002,.002))*e)
    for k in L: L[k]/=np.abs(L[k]).max()+1e-9
    m=.5*L['kick']+.5*L['bass']+.55*L['pluck']+.13*L['tick']+.22*L['pad']; g=np.ones(n)
    for a,e in drops: g*=1-.6*np.clip((t-a)/.06,0,1)*np.clip((e-t)/.05,0,1)
    m=lp(m*g,6000)*np.minimum(1,t/.05)*(.8+.2*t/dur); return (m/np.abs(m).max()).astype('f4')
