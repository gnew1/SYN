def square(x: int) -> int:
    return x * x

def main(x: int) -> int:
    y = square(x)
    if x < 0:
        return y + 1
    else:
        return y
