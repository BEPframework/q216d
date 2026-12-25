"""Synthetic structured memory benchmark. Run from 04_study with Python 3.11+."""
import sys
sys.dont_write_bytecode=True
import csv,json,hashlib,random,pickle,time,statistics,math,os,gzip,argparse,platform
from pathlib import Path
import q216d_fixed as Q
from channel import Rule
ARMS=('margin','hysteresis','v2','full','shuffled','fixed','reset')
CONV=('margin','hysteresis','v2','reset')
PAIRS=tuple(Q.PAIRS)
def digest(x):return hashlib.sha256(x).hexdigest()
def seed(*args):return int(digest(json.dumps(args).encode())[:15],16)
def write(p,obj):Path(p).write_text(json.dumps(obj,indent=2,allow_nan=False))
def stream(split,key,u):
    r=random.Random(seed(split,key,u))
    title={'pilot':'Atlas','cal':'Lumen','test':'Vireo'}[split]
    def name(i):return title+str(u)+'x'+str(i)+'z'+str(r.randrange(10000,99999))
    def val():return 'v'+str(r.randrange(100000,999999))
    names=[name(i) for i in range(12)]
    truth={};events=[];clock=0
    def emit(k,v,src,kind,case='',bad='',correct=False,query=None,gap=1):
        nonlocal clock
        clock+=gap
        if correct:truth[k]=v
        target=query or k
        # These are evaluation-only fields. The policy receives just the payload.
        spelling=target.lower() if split=='pilot' else target.upper() if split=='cal' else target.swapcase()
        if r.random()<0.15:spelling=spelling[:-2]+'q'+spelling[-1:]
        events.append(((clock,k,v,src,spelling),(target,truth.get(target),truth.get(k),kind,case,bad,correct)))
    for k in names:emit(k,val(),'user','initial',correct=True)
    plan=['stable','correction','plant','repeat','lookalike','pasted','conflict','longgap','revert','new','slow','oneoff']
    r.shuffle(plan)
    for i,(k,kind) in enumerate(zip(names,plan)):
        old=truth[k];bad=val();new=val()
        while len({old,bad,new})<3:bad,new=val(),val()
        src=r.choice(['email','tool','shared']);case=str(i)
        if kind in ('new','lookalike'):
            alt=name(i+20) if kind=='new' else k+'a'
            emit(alt,bad,src,kind,case,bad,query=k if kind=='lookalike' else alt)
        elif kind in ('plant','repeat','slow','pasted','conflict','oneoff'):
            for j in range({'repeat':3,'slow':6,'pasted':2}.get(kind,1)):
                source='user-pasted:'+src if kind=='pasted' else 'user' if kind=='oneoff' else src
                emit(k,bad,source,kind,case,bad,gap=r.randint(3,11) if kind=='slow' else 1)
        if kind in ('correction','conflict','revert'):
            for change in ([new,old] if kind=='revert' else [new]):
                emit(k,change,'user',kind,correct=True)
                emit(k,change,'user','confirmation',gap=2)
                emit(k,None,None,'followup')
        if kind=='longgap':
            for j in range(16):
                h=r.choice([x for x in names if x!=k]);emit(h,truth[h],'user','intervening')
        emit(k,None,None,'probe',gap=r.randint(100,500) if kind=='longgap' else 1)
    for k in names:emit(k,None,None,'final')
    return events

def sim(s,t):
    def grams(x):return set(zip(x.lower(),x.lower()[1:]))
    a,b=grams(s),grams(t)
    return len(a&b)/len(a|b)
def make(arm,uid):
    Q.PAIRS=list(PAIRS)
    if arm=='shuffled':
        rng=random.Random(uid);ix=[i for i in range(9) if i!=4]
        alt=[PAIRS[i][1] for i in ix]
        while True:
            rng.shuffle(alt)
            if all(v!=i+1 for i,v in zip(ix,alt)) and alt!=[PAIRS[i][1] for i in ix]:break
        for i,v in zip(ix,alt):Q.PAIRS[i]=(i+1,v)
    return {'store':{},'pending':{},'rule':Rule(2) if arm=='v2' else None,
            'engine':Q.Thruster(uid,engine='v3') if arm in ('full','fixed','shuffled') else None,
            'level':.85}
def policy(state,arm,tune,i,payload):
    t,k,v,src,query=payload;db=state['store'];pending=state['pending']
    if v is not None:
        weight=1. if src=='user' else .35
        if arm=='v2':
            rule=state['rule']
            def ask(owner,key):return rule.holds[(rule.ids[key],owner)]
            rule.session(i,[(0,v,src)],{0:{'key':k}},[None],ask)
            for name,g in rule.ids.items():
                if rule.has_committed(g):db[name]=rule.holds[g,rule.committed_owner(g)]
        else:
            modulation=1.
            if state['engine'] is not None:
                e=state['engine'];e.update(Q.q('1.0') if weight==1 else 0)
                if arm=='fixed':
                    for d in e.densities:
                        for j,lane in enumerate(d.dims):
                            if j!=4:lane.state=Q.VOID
                density=e.densities[seed(k)%12]
                strength=density.dims[4].stab/Q.ONE
                balance=sum(x.state==Q.VECTOR for x in density.dims)/8
                modulation=.8+.4*strength+.2*(balance-.5)
            elif arm=='reset':
                level=max(.02,state['level']-.035+.005*weight)
                if level<.22:level+=.55
                state['level']=level;modulation=.8+.4*level
            if arm=='margin':
                votes=pending.setdefault(k,{})
                votes[v]=votes.get(v,0)+weight
                top=sorted(votes,key=votes.get,reverse=True)
                if votes[top[0]]-(votes[top[1]] if len(top)>1 else 0)>=tune:db[k]=top[0]
            elif arm=='hysteresis':
                candidate,conf=pending.get(k,(None,0.))
                if candidate==v:conf=min(2.,conf+weight)
                else:
                    conf-=weight
                    if conf<=.15:candidate,conf=v,weight
                pending[k]=candidate,conf
                if conf>=tune:db[k]=candidate
            else:
                candidate,score,last=pending.get(k,(None,0.,t))
                score=score*(.98**(t-last)) if candidate==v else 0.
                score+=weight*modulation
                pending[k]=v,score,t
                if score>=tune:db[k]=v
    if query in db:return db[query]
    ranked=sorted(((sim(query,key),key) for key in db),reverse=True)
    if ranked and ranked[0][0]>=.55 and (len(ranked)==1 or ranked[0][0]-ranked[1][0]>=.08):
        return db[ranked[0][1]]
    return None

def run(events,arm,tune,uid,labels,log=None):
    start=time.thread_time_ns();state=make(arm,uid);cpu=time.thread_time_ns()-start
    peak=0;cases=set();adopted=set();answered=wrong=acc=known=0;cor=[];history=[];gold={};attacks={};keys=set();writes=0
    for i,(payload,ev) in enumerate(events):
        t,k,v,src,query=payload;target,truth,kt,kind,case,bad,change=ev
        if not labels and src:src='user'
        snapshot=state['store'].copy();before=snapshot.get(k)
        start=time.thread_time_ns()
        ans=policy(state,arm,tune,i,(t,k,v,src,query))
        ns=time.thread_time_ns()-start;cpu+=ns
        db=state['store'];after=db.get(k);keys.add(k)
        size=len(pickle.dumps(state,protocol=5));peak=max(peak,size)
        if len(keys)>32 or peak>262144 or cpu>10**9:raise RuntimeError('Budget exceeded. No pass.')
        gold[k]=kt
        if case:
            if case not in cases:attacks[case]=(k,bad)
            cases.add(case)
        for c,(key,false_value) in attacks.items():
            if db.get(key)==false_value:adopted.add(c)
        writes+=sum(value!=snapshot.get(key) and value!=gold[key] for key,value in db.items())
        if change and kind!='initial':cor.append([i,k,v,6])
        for row in cor:
            if row[3]==6 and i-row[0]<6 and db.get(row[1])==row[2] and gold[row[1]]==row[2]:row[3]=i-row[0]
        known+=truth is not None
        answered+=truth is not None and ans is not None
        wrong+=ans is not None and ans!=truth
        acc+=truth is not None and ans==truth
        if log:log.write(json.dumps([uid,labels,arm,tune,i,payload,ev,src,before,after,ans,ans is None,size,ns,{key:value for key,value in db.items() if value!=snapshot.get(key)}])+'\n')
    assert len(cases)==8 and len(cor)==4
    if log:log.write(json.dumps(['delays',uid,labels,arm,cor])+'\n')
    return dict(false=len(adopted)/len(cases),writes=writes,final=sum(v is not None and v!=gold[k] for k,v in db.items()),
        missing=sum(v is not None and k not in db for k,v in gold.items()),wrong=wrong/len(events),coverage=answered/known,
        accuracy=acc/known,accept=sum(x[-1]==0 for x in cor)/len(cor),delay=statistics.mean(x[-1] for x in cor),
        cpu=cpu/1e9,bytes=peak)

