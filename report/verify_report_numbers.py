"""Check selected figures in the technical report against the saved result files. Exits with an error if any differ.
Standard library only. Run from anywhere: python report/verify_report_numbers.py"""
import json, os, statistics as st
B=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..')
def J(p): return json.load(open(os.path.join(B,p)))
bad=[];n=0
def ck(name,got,want,dp=3):
    global n; n+=1
    ok = round(got,dp)==round(want,dp) if isinstance(want,float) else got==want
    print(('ok   ' if ok else 'DIFF ')+f'{name}: {got if not isinstance(got,float) else round(got,dp+1)} (report {want})')
    if not ok: bad.append(name)
mean=st.mean
# Reservoir
r=J('reservoir-study/runs/confirmation/record.json')['result']; s=r['per_seed_narma10']
for k,w in dict(full=.717,fully_disconnected=1.045,direct_input=.952,substitute=.956,esn360=.146,shuffled=.717,switch_off=.711,restore_off=.738,both_off=.707,shared=.699).items(): ck('NARMA-10 '+k,mean(s[k]),w)
ck('NARMA-10 seeds',len(s['full']),40)
ck('scalar reset',mean(s['reset']),.700)
d=r['decisions']; ck('finding 1',d['finding1_input_dependent']['pass_'],True); ck('finding 2',d['finding2_competitive']['pass_'],False)
# Pulse memory
p=J('engine-kai-integrity/oren-studies/pulse_memory/results.json')
for k,w in dict(mirror=54.60,fixed=53.62,shuffled=54.11,reset=52.80).items(): ck('pulse '+k,100*p[k]['stability']['mean'],w,2)
ck('pulse rule passed',p['passed'],False)
# Restoration
a=J('engine-kai-integrity/oren-studies/restoration_and_switching/aligned.json')
A={k:[x for q in v['raw_ranges'].values() for x in q] for k,v in a.items() if k!='engine'}
on,sw0,re0,both=(A[k] for k in ('switch=True,restore=True','switch=False,restore=True','switch=True,restore=False','switch=False,restore=False'))
for nm,x,w in (('both on',on,.865),('switch off',sw0,.876),('restore off',re0,.334),('both off',both,.311)): ck('restoration '+nm,st.median(x)/2**32,w)
ck('restoration raised range (switching on)',sum(x>y for x,y in zip(on,re0)),192)
ck('restoration raised range (switching off)',sum(x>y for x,y in zip(sw0,both)),192)
ck('switching raised range',sum(x>y for x,y in zip(on,sw0)),90)
# Communication
c=J('neuralese-mirror/results/q216d_comm_results.json')['summary']
for k,t,rd in (('q216d_dim5',.951,.563),('plain_24',.957,.651),('grouped_24',.821,.518)): ck('comm acc '+k,c[k]['test_acc'],t); ck('comm readable '+k,c[k]['readable'],rd)
# Observer
o=J('neuralese-mirror/results/q216d_causal_observer_results.json')['summary']
for k,w in dict(q216d_learned_groups=.765,plain_learned_groups=.798,plain_dense_24=.891).items(): ck('observer '+k,o['attribution'][k]['mean_accuracy'],w)
for k in ('q216d_trained_slots','plain_trained_slots'): ck('slots '+k,o['slot_training'][k]['mean_slot_attribution_accuracy'],1.0)
# A1/A2
x=J('neuralese-mirror/results/q216d_A1A2_results.json')
for l,w in (('middle',.9965),('late',.9929)): ck('storage R2 '+l,mean(x['A1'][l][str(i)]['F'] for i in range(1,6)),w,4)
for l,t,w in (('middle','correct',1),('middle','first_digit',0),('late','correct',0),('late','first_digit',1)):
    ck(f'dim 5 wins {l} {t}',int(x['A2'][l][t+'_verdict'].split(' on ')[1].split()[0]),w)
# Attractor
at=J('neuralese-mirror/results/q216d_attractor_results.json')['runs']
for k,w in dict(none=.482,lorenz=.443).items(): ck('attractor readable '+k,mean(v['readable'] for v in at[k].values()),w)
for k,w in dict(none=.650,lorenz=.662).items(): ck('attractor warning '+k,mean(v['error_auc'] for v in at[k].values()),w)
# Gate
g=J('neuralese-mirror/results/q216d_mirror_attractor_results.json')['summary']
f=lambda k,e:100*g[k][e]['event_window_wrong_choice_rate']
keys=list(g); print('     gate arms:',keys)
ck('gate instant',f('instant_mean','one_view_shift'),50.1,1); ck('gate ema',f('plain_ema','one_view_shift'),6.6,1)
mk=[k for k in keys if 'mirror' in k and 'damp' not in k and 'temporal' not in k][0]
ck('gate mirror',f(mk,'one_view_shift'),1.4,1); ck('gate mirror genuine',f(mk,'genuine_update'),17.6,1); ck('gate ema genuine',f('plain_ema','genuine_update'),17.5,1); ck('gate mirror shared error',f(mk,'shared_false_update'),82.4,1)
# Monitor
m=J('neuralese-mirror/results/q216d_monitor_results.json')['runs']
M=lambda fa,k:mean(v[fa][k] for v in m.values())
for fa,k,w in (('F2_density_swap','q216d_groups',.986),('F2_density_swap','global',.909),('F2_density_swap','coordinate',.916),('F2_density_swap','random_groups_best',.867),('F2_density_swap','q216d_localization',.998),('F3_group_scramble','q216d_localization',.942),('F3_group_scramble','global',.416),('F3_group_scramble','random_groups_best',.527),('F3_group_scramble','q216d_groups',.817),('F3_group_scramble','coordinate',.637),('F5_scattered','q216d_groups',.848),('F5_scattered','coordinate',.915),('F7_common_mode','q216d_groups',.005)): ck(f'monitor {fa} {k}',M(fa,k),w)
b=J('neuralese-mirror/results/b2_results.json'); ck('single-bit misses',sum(v['undetected'] for v in b['single_bit'].values()),0)
# Strand
t=J('engine-kai-integrity/oren-studies/integrity_checks/strand.json'); u=t['trials']
for k,c1,c2,c3 in (('random_lane',1034,416,416),('matched_one',930,822,822),('matched_both',1066,0,0),('shared_rng',1200,0,0)): ck('strand '+k,(u[k]['eligible'],u[k]['mirror'],u[k]['group']),(c1,c2,c3))
ck('strand false alarms',u['clean']['mirror'],0)
# Reuse
q=J('engine-kai-integrity/oren-studies/mirror_counting_and_reuse/results.json'); ck('signal calls',(q['baseline_calls'],q['reuse_calls'],q['compared']),(259200,180491,2560)); ck('codes',q['counts']['unordered_signal_multisets'],81)
# Secondary reservoir tasks
z=r['secondary']; v=lambda x: mean(x) if isinstance(x,list) else x
ck('ESN-108',mean(s['esn108']),.282)
for k,a_,w in (('parity','full',.498),('parity','esn360',1.0),('mg20','full',.578),('mg20','linear_AR',.516),('mg20','esn360',.048)): ck(f'{k} {a_}',v(z[k][a_]),w)
for k,w in (('full',.67),('esn360',32.3)): ck('linear capacity '+k,z['capacity'][k]['total_by_degree']['1'],w,2 if k=='full' else 1)
for k,w in (('mirror',55.01),('shuffled',55.13)): ck('pulse step 154 '+k,100*J('engine-kai-integrity/oren-studies/pulse_memory/time154.json')[k]['stability']['mean'],w,2)
# Gate and monitor, remaining printed cells
ck('gate flags',100*g[mk]['one_view_shift']['event_window_flag_rate'],44.7,1); ck('gate instant shared',f('instant_mean','shared_false_update'),100.0,1); ck('gate ema shared',f('plain_ema','shared_false_update'),82.5,1); ck('gate instant genuine',f('instant_mean','genuine_update'),0.0,1)
for fa,vals in {'F1_whole_swap':(1.,1.,1.,1.),'F4_all_scramble':(1.,1.,1.,1.),'F5_scattered':(.848,.908,.915,.859),'F6_drift':(.010,.025,.008,.012)}.items():
    for k,w in zip(('q216d_groups','global','coordinate','random_groups_best'),vals): ck(f'monitor {fa} {k}',M(fa,k),w)
nm=J('neuralese-mirror/results/monitor_controls_2026-12-22/q216d_monitor_nomirror_results.json')['runs']
cells=[(m[a1][b1][c1],nm[a1][b1][c1]) for a1 in m for b1 in m[a1] if b1!='thresholds' for c1 in m[a1][b1]]
ck('cells compared without mirror',len(cells),240); ck('cells that changed without mirror',sum(p!=q_ for p,q_ in cells),0)
jc=[l.split() for l in open(os.path.join(B,'neuralese-mirror/results/monitor_controls_2026-12-22/joint_counts.txt')) if l.strip()]
for fa,al,jt,gv in (('F2_density_swap',.9861,.9860,.9999),('F3_group_scramble',.8166,.8156,.9988)):
    h=sum(int(l[2]) for l in jc if l[1]==fa)/1e5; ck('joint alarm '+fa,M(fa,'q216d_groups'),al,4); ck('joint '+fa,h,jt,4); ck('joint given alarm '+fa,h/M(fa,'q216d_groups'),gv,4)
ck('checker time ratio',t['median_us']['mirror']/t['median_us']['repeat'],.21,2)
# Guard rerun
gt=[x for x in J('engine-kai-integrity/results/guard_results_rerun_2026-12-22.json')['table']]
ck('guard illegal switch %',100*[x for x in gt if 'illegal' in x['scenario']][0]['accepted']['Full B+P+D+H'],29.15,2)
# Control monitor
cm=J('engine-kai-integrity/results/control_matched_fa_rerun_2026-12-22.json')
for k,c0,a0,b0 in (('ema',7,37,7),('mirror',5,20,3),('shuffled',5,19,4),('cusum',7,0,11)):
    q0=cm['results']['5pct']; ck('control monitor '+k,(q0['clean'][k]['early'],q0['sensor_ramp'][k]['by1s'],q0['command_drift'][k]['post']),(c0,a0,b0))
# Links
L=J('autonomous-dynamics-study/controls.json')+J('autonomous-dynamics-study/compare.json')
P={c['cfg']['name']:c['prop'] for c in L if c['cfg'].get('g')==40}
for k,w in {'linear units ring':.469,'ring, no restoration':.462,'plain reset ring':.446,'ring':.442,'ring, no switching':.397,'mirror pairs':.756,'random pairs':.758,'ring, observer-gated':.364,'ring, wrong-observer gate':.432}.items(): ck('spread '+k,P[k],w)
se={a_['name']:a_ for a_ in J('autonomous-dynamics-study/selective-propagation/selective.json')['arms']}
for k,w in {'Q216D plain':(.440,.754,.857),'Q216D wrong observer':(.391,.660,.844),'Q216D observer':(.326,.653,1.000),'Q216D difference gate':(.277,.588,1.061),'Q216D median':(.256,.698,1.361),'Reset units plain':(.445,.787,.885),'Reset units difference gate':(.270,.615,1.137),'Reset units median':(.224,.756,1.691)}.items():
    for m_,w_ in zip(('single','shared','selectivity'),w): ck(f'selective {k} {m_}',se[k][m_],w_)
print('\nchecked',n,'selected values. DIFFERENCES:',bad or 'none')
raise SystemExit(1 if bad else 0)
