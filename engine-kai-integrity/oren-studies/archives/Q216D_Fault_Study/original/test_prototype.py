import json, secrets, time, hashlib
from pathlib import Path
from cryptography.exceptions import InvalidTag
from q216d_crypto import *

counts={}
def check(label, condition):
    assert condition, label
    counts[label]=counts.get(label,0)+1

def rejected(label, f):
    try: f()
    except (ValueError, TypeError, InvalidTag): counts[label]=counts.get(label,0)+1
    else: raise AssertionError(label)

master=secrets.token_bytes(32)
state=tuple(range(12))
context=b'replay/session-1/checkpoint-4'
payload=b'Example Q216D replay checkpoint. No real user secrets.'
e=seal(master,state,payload,context)
check('round_trip',open_sealed(master,state,e,context)==payload)
check('fresh_nonce',seal(master,state,payload,context)!=e)
check('deterministic_key',derive_key(master,state,context)==derive_key(master,state,context))
rejected('wrong_master',lambda:open_sealed(secrets.token_bytes(32),state,e,context))
rejected('wrong_context',lambda:open_sealed(master,state,e,context+b'x'))
for i in range(len(e)):
    bad=bytearray(e);bad[i]^=1
    rejected('envelope_byte_tampering',lambda:open_sealed(master,state,bytes(bad),context))
for node in range(12):
    for bit in range(108):
        changed=list(state);changed[node]^=1<<bit
        rejected('each_rocket_bit_bound',lambda:open_sealed(master,changed,e,context))
for d in range(12):
    for dim in range(9):
        zero=active_pair(0,d,dim);one=active_pair(2**108-1,d,dim)
        check('complementary_mapping',zero['representation']+one['representation']==10 and zero['pole']!=one['pole'])
for bad in [[],[-1],[2**108],[True]]:
    rejected('invalid_state',lambda:encode_state(bad))
for n in [0,1,27]:rejected('truncated',lambda:open_sealed(master,state,e[:n],context))
rejected('node_order',lambda:open_sealed(master,tuple(reversed(state)),e,context))
rejected('node_count',lambda:open_sealed(master,state+(0,),e,context))
scaling=[]
for n in [1,12,144,1728,20736]:
    s=fresh_state(n);t=time.perf_counter();cipher=seal(master,s,payload,context)
    check('hierarchy_round_trip',open_sealed(master,s,cipher,context)==payload)
    scaling.append({'thrusters':n,'binary_positions':108*n,'encoded_bytes':len(encode_state(s)),
                    'encrypt_and_decrypt_seconds':time.perf_counter()-t})
# Show that pole-only R5 flips remain encoded although their representation number is unchanged.
check('r5_same_representation',active_pair(0,0,4)['representation']==active_pair(16,0,4)['representation']==5)
check('r5_distinct_encoding',encode_state([0])!=encode_state([16]))
result={'checks':counts,'total_checks':sum(counts.values()),'scaling':scaling,
        'scope':'Functional and negative tests, not cryptanalysis or proof of Q216D superiority.',
        'source_sha256':hashlib.sha256(Path('q216d_crypto.py').read_bytes()).hexdigest()}
Path('results.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
