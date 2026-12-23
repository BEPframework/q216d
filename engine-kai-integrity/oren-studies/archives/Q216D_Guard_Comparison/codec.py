"""Lossless 15-byte encoding of 96 binary poles and 12 observer trits."""
def encode(v):
    if len(v)!=108 or any(type(z)!=int or not 0<=z< (3 if i%9==4 else 2) for i,z in enumerate(v)):
        raise ValueError('invalid switch sequence')
    poles=sum(z<<j for j,z in enumerate(z for i,z in enumerate(v) if i%9!=4))
    obs=sum(v[9*i+4]*3**i for i in range(12))
    return (poles | obs<<96).to_bytes(15,'big')

def decode(buf):
    if not isinstance(buf,bytes) or len(buf)!=15:raise ValueError('expected 15 bytes')
    x=int.from_bytes(buf,'big')
    obs=x>>96
    if obs>=3**12:raise ValueError('invalid observer code')
    v=[]
    for i in range(108):
        if i%9==4:
            obs,z=divmod(obs,3)
        else:
            z=x&1
            x>>=1
        v.append(z)
    return v

if __name__=='__main__':
    for a in range(3**12):
        buf=(a<<96 | (1<<(a%96))).to_bytes(15,'big')
        assert encode(decode(buf))==buf
    for b in [b'',bytes(16),(3**12<<96).to_bytes(15,'big'),bytes([255])*15]:
        try:decode(b)
        except ValueError:continue
        raise AssertionError('bad input accepted')
    print('531441 observer combinations round-tripped, four malformed inputs rejected')
