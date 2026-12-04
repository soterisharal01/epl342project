import json, math, sys
sys.path.insert(0,'.')
from zones import rings, dp
def pip(poly,lat,lon):
    c=False; n=len(poly)
    for i in range(n):
        la1,lo1=poly[i]; la2,lo2=poly[(i+1)%n]
        if (lo1>lon)!=(lo2>lon) and lat < la1+(la2-la1)*(lon-lo1)/(lo2-lo1): c=not c
    return c
# coast chains
ways=[[ (round(p['lat'],6),round(p['lon'],6)) for p in e['geometry']] for e in json.load(open('northcoast.json'))['elements']]
chains=[]; pool=ways[:]
while pool:
    cur=pool.pop(0)
    changed=True
    while changed and cur[0]!=cur[-1]:
        changed=False
        for i,w in enumerate(pool):
            if w[0]==cur[-1]: cur+=w[1:]; pool.pop(i); changed=True; break
            if w[-1]==cur[0]: cur=w+cur[1:]; pool.pop(i); changed=True; break
    chains.append(cur)
chains.sort(key=len,reverse=True)
print('chains',[len(c) for c in chains][:5],[c[0]==c[-1] for c in chains][:5])
island=chains[0]
d={e['id']:e for e in json.load(open('zones.json'))['elements']}
nc=rings(d[2514541]); nc.sort(key=len,reverse=True); main=nc[0][:-1]
def build(ring):
    n=len(ring); land=[pip(island,*p) for p in ring]
    # start at a land vertex
    s=next(i for i in range(n) if land[i] and not land[i-1] is None)
    # rotate so ring starts at first land vertex after a sea vertex
    k=next(i for i in range(n) if land[i] and not land[i-1])
    r=ring[k:]+ring[:k]; l=land[k:]+land[:k]
    out=[]; i=0
    while i<n:
        if l[i]: out.append(r[i]); i+=1; continue
        j=i
        while j<n and not l[j]: j+=1
        A=out[-1]; B=r[j%n]
        # nearest coast vertices
        def near(p): return min(range(len(island)-1),key=lambda q:(island[q][0]-p[0])**2+((island[q][1]-p[1])*0.82)**2)
        a,b=near(A),near(B)
        m=len(island)-1
        arc1=[island[(a+t)%m] for t in range(((b-a)%m)+1)]
        arc2=[island[(a-t)%m] for t in range(((a-b)%m)+1)]
        ins=lambda arc: sum(pip(ring,*p) for p in arc[::max(1,len(arc)//200)])/len(arc[::max(1,len(arc)//200)])
        arc=arc1 if ins(arc1)>ins(arc2) else arc2
        print('sea run',i,j,'A',A,'B',B,'arc',len(arc1),len(arc2),'chosen',len(arc))
        out+=arc; i=j
    return out
occ=build(main)
occ=dp(occ+[occ[0]],0.0004)
print('occupied pts',len(occ))
others=[dp(r,0.0004) for r in nc[1:]]
buf=[dp(r,0.0004) for r in rings(d[3263909])]
print([len(b) for b in buf],[len(o) for o in others])
json.dump({'occupied':[occ]+others,'buffer':buf},open('zones_simpl.json','w'))
