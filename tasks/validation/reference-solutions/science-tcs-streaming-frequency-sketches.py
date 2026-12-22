def update(state, item):
    b = bytearray(state); i = 2 * int(item); c = b[i] | (b[i+1] << 8); c += 1
    b[i], b[i+1] = c & 255, c >> 8
    return bytes(b)

def query(state, item):
    i = 2 * int(item); return state[i] | (state[i+1] << 8)
