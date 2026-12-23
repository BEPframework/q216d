"""Research prototype: Q216D state-bound encryption, not a new cipher.
State is public context. Never use a state vector or a password as the master key.
"""
import hashlib
import secrets
import struct
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

VERSION = b'Q216D-state-bound-v1'
PAIRS = 108

def fresh_state(thrusters=12):
    if type(thrusters) is not int or not 1 <= thrusters <= 20736:
        raise ValueError('thrusters must be 1..20736')
    return tuple(secrets.randbits(PAIRS) for _ in range(thrusters))

def encode_state(state):
    if not isinstance(state, (tuple, list)) or not 1 <= len(state) <= 20736:
        raise ValueError('invalid state container')
    out = bytearray(VERSION + struct.pack('>I', len(state)))
    for value in state:
        if type(value) is not int or not 0 <= value < 2**PAIRS:
            raise ValueError('each thruster must contain exactly 108 binary positions')
        out.extend(value.to_bytes(14, 'big'))
    return bytes(out)

def active_pair(value, density, dimension):
    if not 0 <= density < 12 or not 0 <= dimension < 9:
        raise ValueError('invalid position')
    vector = (value >> (density * 9 + dimension)) & 1
    return {'pole': 'VECTOR' if vector else 'VOID',
            'representation': 9-dimension if vector else dimension+1}

def derive_key(master, state, context):
    if not isinstance(master, bytes) or len(master) != 32:
        raise ValueError('requires a 32-byte cryptographically random master secret')
    if not isinstance(context, bytes):
        raise TypeError('context must be bytes')
    digest = hashlib.sha256(encode_state(state)).digest()
    info = VERSION + struct.pack('>Q', len(context)) + context
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=digest, info=info).derive(master)

def seal(master, state, plaintext, context=b''):
    """Returns 12-byte random nonce followed by AES-GCM ciphertext and tag.
    State and context must be retained separately for decryption.
    Random nonces have a collision probability; this is not a high-volume service.
    """
    key = derive_key(master, state, context)
    nonce = secrets.token_bytes(12)
    return nonce + AESGCM(key).encrypt(nonce, plaintext, VERSION + context)

def open_sealed(master, state, envelope, context=b''):
    if len(envelope) < 28:
        raise ValueError('truncated envelope')
    key = derive_key(master, state, context)
    return AESGCM(key).decrypt(envelope[:12], envelope[12:], VERSION + context)
