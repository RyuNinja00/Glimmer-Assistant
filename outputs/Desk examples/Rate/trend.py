def rate(g0,g1,hours):
    if hours <= 0:
        return None
    return (g1-g0)/hours*24
