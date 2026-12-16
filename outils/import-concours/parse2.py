import re,sys,collections
def norm(s): return re.sub(r'[^A-Z0-9]','',s.upper())
def parse(path):
    blocks=[];cur=None
    for l in open(path):
        l=l.rstrip('\n')
        if l.startswith('## '):
            m=re.match(r'## (\S+) (\S+)(.*)',l)
            cur={'id':m.group(1),'kind':m.group(2),'hdr':m.group(3).strip(),'rows':[]}
            if cur['kind']=='RES':
                mm=re.match(r'(J\d|J\?|F)\s+C(\d+)',cur['hdr']); cur['phase']=mm.group(1); cur['cls']=int(mm.group(2))
            if cur['kind'] in('CAT','FCAT'):
                mm=re.search(r'C(\d+)',cur['hdr']); cur['cls']=int(mm.group(1))
            blocks.append(cur)
        elif l.strip() and cur:
            cur['rows'].append([x.strip() for x in l.split('|')])
    return blocks
def rk(s): return int(re.match(r'\d+',s).group(0))
B=parse(sys.argv[1])
res=[b for b in B if b['kind']=='RES']; cat=[b for b in B if b['kind']=='CAT']; fcat=[b for b in B if b['kind']=='FCAT']
def build(blocks):
    R=collections.defaultdict(dict)
    for b in blocks:
        if b['phase']=='J?': continue
        for r in b['rows']:
            key=(b['phase'],b['cls'])
            if r[0] in R[key] and norm(R[key][r[0]][2])!=norm(r[2]): print('CONFLIT rang',key,r[0],R[key][r[0]][2],'/',r[2])
            R[key][r[0]]=r
    return R
R=build(res)
for b in cat:
    v=collections.Counter()
    for r in b['rows']:
        for ph in ('J1','J2','J3'):
            for x in R.get((ph,b['cls']),{}).values():
                if x[1]==r[0] and norm(x[2])==norm(r[1]): v[ph]+=1
    b['day']=v.most_common(1)[0][0] if v else '?'
C=collections.defaultdict(dict)
for b in cat:
    for r in b['rows']: C[(b['day'],b['cls'])][int(r[0])]=r
# resolve J? blocks
for b in res:
    if b['phase']!='J?': continue
    v=collections.Counter()
    for r in b['rows']:
        for ph in ('J1','J2','J3'):
            c=C.get((ph,b['cls']),{}).get(int(r[1]))
            if c and norm(c[1])==norm(r[2]): v[ph]+=1
    b['phase']=v.most_common(1)[0][0] if v else 'J?'
    print('bloc',b['id'][:10],'J? ->',b['phase'],dict(v))
R=build(res)
issues=[]
for ph in ('J1','J2','J3','F'):
    for c in range(1,11):
        rr=R.get((ph,c),{}); cc=C.get((ph,c),{})
        nums=sorted({rk(k) for k in rr})
        gaps=[k for k in range(1,(max(nums) if nums else 0)+1) if k not in nums]
        notcat=[x[1]+' '+x[2] for x in rr.values() if ph!='F' and cc and (int(x[1]) not in cc or norm(cc[int(x[1])][1])!=norm(x[2]))]
        own=[f"{x[2]}: {x[3]} / cat {cc[int(x[1])][6]}" for x in rr.values() if ph!='F' and int(x[1]) in cc and norm(cc[int(x[1])][1])==norm(x[2]) and norm(cc[int(x[1])][6])!=norm(x[3])]
        uncl=[f"{k} {cc[k][1]}" for k in cc if str(k) not in {x[1] for x in rr.values()}]
        exq=[k for k in rr if not k.isdigit()]
        print(f"{ph} C{c:<2} cat={len(cc):>2} ({min(cc) if cc else '-'}-{max(cc) if cc else '-'}) res={len(rr):>2} rangs 1..{nums[-1] if nums else '-'} trous={gaps} exaequo={exq} hors-cat={notcat} non-classes={uncl}")
        if own: print('     proprio diff:',own)
# finale checks
for c in range(1,11):
    fin=R.get(('F',c),{})
    if not fin: continue
    top=set()
    for ph in ('J1','J2','J3'):
        rr=R.get((ph,c),{})
        for k,x in rr.items():
            if rk(k)<=2: top.add(norm(x[2]))
    fn={norm(x[2]) for x in fin.values()}
    extra=[x[2] for x in fin.values() if norm(x[2]) not in top]
    miss=[n for n in top if n not in fn]
    line=f"FINALE C{c}: {len(fin)} chevaux; pas dans top2 d'une journee: {extra}; top2 absents de la finale: {miss}"
    fc=[b for b in fcat if b['cls']==c]
    if fc:
        d={int(r[0]):r for b in fc for r in b['rows']}
        bad=[x[1]+' '+x[2] for x in fin.values() if int(x[1]) not in d or norm(d[int(x[1])][1])!=norm(x[2])]
        line+=f"; FCAT {len(d)} lignes, ecarts dossard/nom: {bad}"
    print(line)
print('catalogues non rattaches:',[b['id'][:10]+' C'+str(b['cls'])+' '+b['rows'][0][0]+'-'+b['rows'][-1][0] for b in cat if b['day']=='?'])
print('illisibles:',[b['id'] for b in B if b['kind']=='ILLISIBLE'])
