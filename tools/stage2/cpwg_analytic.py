import math

def agm(a,b):
    for _ in range(100):
        a,b = 0.5*(a+b), math.sqrt(a*b)
        if abs(a-b) < 1e-15: break
    return a

def Kratio(k):
    # K(k)/K(k')
    return agm(1.0, math.sqrt(max(0.0,1-k*k))) / agm(1.0, k)   # check below

def K(k):
    return math.pi/(2*agm(1.0, math.sqrt(max(0.0,1-k*k))))
def Kp(k):
    return math.pi/(2*agm(1.0, k))

def cpwg(w,g,h=1.6,er=4.3):
    a=w/2; b=w/2+g
    k=a/b
    kp=math.sqrt(max(0,1-k*k))
    k1=math.tanh(math.pi*a/(2*h))/math.tanh(math.pi*b/(2*h))
    k1p=math.sqrt(max(0,1-k1*k1))
    R = (K(kp)/K(k)) * (K(k1)/K(k1p))
    eeff = (1+er*R)/(1+R)
    denom = K(k)/K(kp) + K(k1)/K(k1p)
    Z0 = 60*math.pi/(math.sqrt(eeff)*denom)
    return Z0, eeff

if __name__=="__main__":
    for w,g in [(1.0,0.25),(1.0,0.2),(0.8,0.2),(1.5,0.3),(0.3,0.2),(0.5,0.2),(0.3,0.3),(0.4,0.4),(0.5,0.5),(0.6,0.5),(0.8,0.5),(1.0,0.5),(1.2,0.5),(0.9,0.3),(1.0,0.4)]:
        Z,ee=cpwg(w,g)
        print(f"w={w:.2f} g={g:.2f} -> Z0={Z:.1f} ohm eeff={ee:.2f}")
