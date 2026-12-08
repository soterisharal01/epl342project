import json,sys,html
src,dst=sys.argv[1],sys.argv[2]
d=json.load(open(src));N=d['data']['nodes'];byid={n['id']:n for n in N}
def ab(n):
  x,y=n['position']['x'],n['position']['y']
  if n.get('parentId'): px,py=ab(byid[n['parentId']]); return px+x,py+y
  return x,y
cells=[];FS=11
def esc(s): return html.escape(s,quote=True)
geo={}
for n in N:
  x,y=ab(n);w,h=n['measured']['width'],n['measured']['height'];t=n['type'];lab=n['data'].get('label','')
  val=esc(lab)
  if t=='Entity':
    w2=max(w,len(lab)*7+20); st='rounded=0;whiteSpace=wrap;html=1;fontStyle=1;'+('shape=ext;double=1;margin=3;' if n['data'].get('type')=='Weak' else '')
  elif t=='Relationship':
    w2=max(w,len(lab)*7+30); st='rhombus;whiteSpace=wrap;html=1;'+('shape=rhombus;double=1;perimeter=rhombusPerimeter;margin=4;' if n['data'].get('isIdentifying') else '')
  elif t=='Attribute':
    ty=n['data'].get('types') or {}
    ty=ty if isinstance(ty,dict) else {}
    w2=max(w,len(lab)*6.5+20); st='ellipse;whiteSpace=wrap;html=1;'
    if ty.get('Multivalued'): st='ellipse;shape=doubleEllipse;whiteSpace=wrap;html=1;'
    if ty.get('Derived'): st+='dashed=1;'
    if ty.get('Partially Unique'): val=esc('<u style="text-decoration-style:dashed">'+html.escape(lab)+'</u>')
    elif ty.get('Unique'): val=esc('<u>'+html.escape(lab)+'</u>')
  else:
    w2=w; st='text;html=1;align=center;verticalAlign=middle;whiteSpace=wrap;fontStyle=2;'
  st+=f'fontSize={FS};'
  cx=x+w/2; x2=cx-w2/2
  geo[n['id']]=(cx,y+h/2)
  cells.append(f'<mxCell id="n{len(cells)}_{n["id"][:8]}" value="{val}" style="{st}" vertex="1" parent="1"><mxGeometry x="{x2:.1f}" y="{y:.1f}" width="{w2:.0f}" height="{h:.0f}" as="geometry"/></mxCell>')
idmap={}
for c,n in zip(cells,N): idmap[n['id']]=c.split('"')[1]
arrow={('Mandatory','One'):'ERmandOne',('Optional','One'):'ERzeroToOne',('Mandatory','Many'):'ERoneToMany',('Optional','Many'):'ERzeroToMany'}
k=0
for e in d['data']['edges']:
  s,t=byid[e['source']],byid[e['target']];k+=1
  st='html=1;endArrow=none;startArrow=none;rounded=0;strokeColor=#666666;'
  pts=''
  if e['type'] in ('Relationship','SelfRelationship') and 'data' in e and e['data'].get('maxCardinality'):
    a=arrow[(e['data']['minCardinality'],e['data']['maxCardinality'])]
    if t['type']=='Entity': st+=f'endArrow={a};endFill=0;endSize=12;'
    else: st+=f'startArrow={a};startFill=0;startSize=12;'
    if e['type']=='SelfRelationship':
      (x1,y1),(x2,y2)=geo[e['source']],geo[e['target']]
      mx,my=(x1+x2)/2,(y1+y2)/2; dx,dy=x2-x1,y2-y1; L=(dx*dx+dy*dy)**.5 or 1
      sg=1 if e['id'].endswith('(1)') else -1
      pts=f'<Array as="points"><mxPoint x="{mx-dy/L*45*sg:.1f}" y="{my+dx/L*45*sg:.1f}"/></Array>'
  cells.append(f'<mxCell id="e{k}" style="{st}" edge="1" parent="1" source="{idmap[e["source"]]}" target="{idmap[e["target"]]}"><mxGeometry relative="1" as="geometry">{pts}</mxGeometry></mxCell>')
# edges first so they are drawn under shapes
V=[c for c in cells if 'vertex="1"' in c];E=[c for c in cells if 'edge="1"' in c]
xml='<mxfile host="app.diagrams.net"><diagram id="er" name="MDMS-Cy ER"><mxGraphModel dx="1000" dy="1000" grid="0" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="1654" pageHeight="1169" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'+''.join(E)+''.join(V)+'</root></mxGraphModel></diagram></mxfile>'
open(dst,'w').write(xml); print(len(V),'shapes',len(E),'edges')
