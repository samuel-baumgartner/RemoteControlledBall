"""Outward-bounded interval arithmetic for the R8 route and its length derivative."""
from math import acos, cos, inf, nextafter, pi, sin, sqrt, tan


def down(x):
    return nextafter(nextafter(x,-inf),-inf)


def up(x):
    return nextafter(nextafter(x,inf),inf)


class Interval:
    def __init__(self, lo, hi=None):
        self.lo = float(lo)
        self.hi = float(lo if hi is None else hi)

    @staticmethod
    def lift(a):
        return a if isinstance(a,Interval) else Interval(a)

    def __add__(self,b):
        b=self.lift(b)
        return Interval(down(self.lo+b.lo),up(self.hi+b.hi))

    __radd__=__add__

    def __neg__(self):
        return Interval(-self.hi,-self.lo)

    def __sub__(self,b):
        return self+-self.lift(b)

    def __rsub__(self,b):
        return self.lift(b)+-self

    def __mul__(self,b):
        b=self.lift(b)
        values=(self.lo*b.lo,self.lo*b.hi,self.hi*b.lo,self.hi*b.hi)
        return Interval(down(min(values)),up(max(values)))

    __rmul__=__mul__

    def __truediv__(self,b):
        b=self.lift(b)
        if b.lo<=0<=b.hi:
            raise ValueError("interval divisor contains zero")
        return self*Interval(down(1./b.hi),up(1./b.lo))

    def size(self):
        return max(abs(self.lo),abs(self.hi))

    def sqr(self):
        lo=0. if self.lo<=0<=self.hi else min(self.lo**2,self.hi**2)
        return Interval(down(lo),up(self.size()**2))

    def sqrt(self):
        if self.lo<=0:
            raise ValueError("interval norm reaches zero")
        return Interval(down(sqrt(self.lo)),up(sqrt(self.hi)))

    def acos(self):
        if not (-1.<self.lo<=self.hi<1.):
            raise ValueError("interval angle reaches a singular tangent")
        return Interval(down(acos(self.hi)),up(acos(self.lo)))

    def sin(self):
        if not (-pi/2<self.lo<=self.hi<pi/2):
            raise ValueError("nonmonotone sin interval")
        return Interval(down(sin(self.lo)),up(sin(self.hi)))

    def cos(self):
        if not (-pi<self.lo<=self.hi<pi):
            raise ValueError("nonmonotone cos interval")
        lo=min(cos(self.lo),cos(self.hi))
        hi=1. if self.lo<=0<=self.hi else max(cos(self.lo),cos(self.hi))
        return Interval(down(lo),up(hi))

    def tan(self):
        if not (-pi/2<self.lo<=self.hi<pi/2):
            raise ValueError("interval tan reaches pole")
        return Interval(down(tan(self.lo)),up(tan(self.hi)))


class Jet:
    def __init__(self,v,d=0.):
        self.v=Interval.lift(v)
        self.d=Interval.lift(d)

    @staticmethod
    def lift(a):
        return a if isinstance(a,Jet) else Jet(a)

    def __add__(self,b):
        b=self.lift(b)
        return Jet(self.v+b.v,self.d+b.d)

    __radd__=__add__

    def __neg__(self):
        return Jet(-self.v,-self.d)

    def __sub__(self,b):
        return self+-self.lift(b)

    def __rsub__(self,b):
        return self.lift(b)+-self

    def __mul__(self,b):
        b=self.lift(b)
        return Jet(self.v*b.v,self.d*b.v+self.v*b.d)

    __rmul__=__mul__

    def __truediv__(self,b):
        b=self.lift(b)
        return Jet(self.v/b.v,(self.d-(self.v/b.v)*b.d)/b.v)

    def sqr(self):
        return Jet(self.v.sqr(),2*self.v*self.d)

    def sqrt(self):
        root=self.v.sqrt()
        return Jet(root,self.d/(2*root))

    def acos(self):
        return Jet(self.v.acos(),-self.d/(1-self.v.sqr()).sqrt())

    def sin(self):
        return Jet(self.v.sin(),self.d*self.v.cos())

    def cos(self):
        return Jet(self.v.cos(),-self.d*self.v.sin())

    def tan(self):
        value=self.v.tan()
        return Jet(value,(1+value.sqr())*self.d)
