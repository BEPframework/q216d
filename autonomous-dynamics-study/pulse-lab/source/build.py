from pathlib import Path as P
P('Q216D_Pulse_Lab.html').write_bytes(P('template.txt').read_bytes().replace(b'DATAHERE',P('traces.json').read_bytes()))
