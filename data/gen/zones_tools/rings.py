import json, math
def rings(rel):
    ways=[[ (round(p['lat'],6),round(p['lon'],6)) for p in m['geometry']] for m in rel['members'] if m['type']=='way' and m['role'] in('outer','') and m.get('geometry')]
    out=[]; pool=[w[:] for w in ways]
    while pool:
        cur=pool.pop(0)
        while cur[0]!=cur[-1]:
            for i,w in enumerate(pool):
                if w[0]==cur[-1]: cur+=w[1:]; pool.pop(i); break
                if w[-1]==cur[-1]: cur+=w[::-1][1:]; pool.pop(i); break
                if w[-1]==cur[0]: cur=w[:-1]+cur; pool.pop(i); break
                if w[0]==cur[0]: cur=w[::-1][:-1]+cur; pool.pop(i); break
            else: break
        out.append(cur)
    return out
def dp(pts,tol):
    if len(pts)<3: return pts
    a,b=pts[0],pts[-1]; kl=math.cos(math.radians(35))
    best,idx=0,0
    for i in range(1,len(pts)-1):
        p=pts[i]; dx,dy=(b[1]-a[1])*kl,b[0]-a[0]; L=dx*dx+dy*dy
        t=0 if L==0 else max(0,min(1,(((p[1]-a[1])*kl)*dx+(p[0]-a[0])*dy)/L))
        d=math.hypot((p[1]-a[1])*kl-t*dx,(p[0]-a[0])-t*dy)
        if d>best: best,idx=d,i
    if best>tol: return dp(pts[:idx+1],tol)[:-1]+dp(pts[idx:],tol)
    return [a,b]
if __name__=='__main__':
    d={e['id']:e for e in json.load(open('zones.json'))['elements']}
    for k,e in d.items():
        rs=rings(e)
        print(k,e['tags'].get('name:en'),[(len(r),r[0]==r[-1],round(min(p[0] for p in r),3),round(max(p[0] for p in r),3),round(min(p[1] for p in r),3),round(max(p[1] for p in r),3)) for r in rs])
