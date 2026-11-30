"""Intentionally smelly example for testing the command-line interface."""
class TooManyResponsibilities:
    def alpha(self): pass
    def beta(self): pass
    def gamma(self): pass
    def delta(self): pass

def process(a, b, c, d, e, f):
    total = a + b + c
    total += d
    total += e
    total += f
    return total
