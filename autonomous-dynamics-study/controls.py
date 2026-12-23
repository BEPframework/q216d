"""EXPLORATORY follow-up: is the mirror-link gap, or the individuality of the visible output, specific to Q216D?"""
from compare import *
from compare import work
if __name__=="__main__":
    init(); old=json.load(open("compare.json")); drain=[o for o in old if o["cfg"].get("sys")==1][0]["cfg"]["drain"]; lin=[o for o in old if o["cfg"].get("sys")==2][0]["cfg"]["lin"]
    C_=[]
    for g in (40,100):
        C_+=[conf("Q216D ring","ring",g),conf("Q216D ring no switching","ring",g,sw=0),conf("reset ring, phase readout .25","ring",g,sys=1,drain=drain,lin=[-.25,0,0]),conf("reset ring, phase readout .5","ring",g,sys=1,drain=drain,lin=[-.5,0,0]),conf("reset ring, plain readout","ring",g,sys=1,drain=drain)]
        for k in ("ring+mirror","ring+rand"): C_+=[conf(f"Q216D {k}",k,g),conf(f"reset {k}",k,g,sys=1,drain=drain),conf(f"linear {k}",k,g,sys=2,lin=lin)]
    with Pool(2,init) as p: O=p.map(work,[(c,960) for c in C_],chunksize=1)
    json.dump(O,open("controls.json","w"),default=float,indent=1)
    for o in O: print(f"{o['cfg']['name']:32s} g{o['cfg']['g']:4d} prop {o['prop']:.3f} {np.round(o['prop_ci'],3)} corrS {o['corr_S']:.3f} corrM {o['corr_M']:.3f} | output response of neighbours / output sd: {o['mag_neigh']/o['sdM']:.3f} {np.round(np.array(o['mag_neigh_ci'])/o['sdM'],3)}")
