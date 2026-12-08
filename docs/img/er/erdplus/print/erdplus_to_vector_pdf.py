import json,sys,math
from reportlab.lib.pagesizes import A3,landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.pdfbase.pdfmetrics import stringWidth
src,dst=sys.argv[1],sys.argv[2]
d=json.load(open(src));N=d['data']['nodes'];byid={n['id']:n for n in N}
def ab(n):
  x,y=n['position']['x'],n['position']['y']
  if n.get('parentId'): px,py=ab(byid[n['parentId']]); return px+x,py+y
  return x,y
FS=11
S={}
for n in N:
  x,y=ab(n);w,h=n['measured']['width'],n['measured']['height'];t=n['type'];lab=n['data'].get('label','')
  tw=stringWidth(lab,'Helvetica-Bold' if t=='Entity' else 'Helvetica',FS)
  w2=w
  S[n['id']]=dict(cx=x+w/2,cy=y+h/2,w=w2,h=h,t=t,lab=lab,n=n)
xs=[s['cx']-s['w']/2 for s in S.values()]+[s['cx']+s['w']/2 for s in S.values()]
ys=[s['cy']-s['h']/2 for s in S.values()]+[s['cy']+s['h']/2 for s in S.values()]
X0,X1,Y0,Y1=min(xs)-20,max(xs)+20,min(ys)-20,max(ys)+20
PW,PH=landscape(A3); M=8*mm; top=14*mm
sc=min((PW-2*M)/(X1-X0),(PH-M-top)/(Y1-Y0))
ox=(PW-(X1-X0)*sc)/2
def P(x,y): return ox+(x-X0)*sc, PH-top-(y-Y0)*sc
c=canvas.Canvas(dst,pagesize=(PW,PH)); c.setTitle('MDMS-Cy ER (vector)')
c.setFont('Helvetica-Bold',12); c.drawString(M,PH-9*mm,'MDMS-Cy - ER diagram (vector PDF: zoom or print at any size, e.g. A0, without losing quality)')
def boundary(s,ux,uy):
  # distance from center to border along unit dir (ux,uy) in diagram units
  w,h=s['w']/2,s['h']/2
  if s['t']=='Attribute':
    return 1/math.sqrt((ux/w)**2+(uy/h)**2)
  if s['t']=='Relationship':
    return 1/(abs(ux)/w+abs(uy)/h)
  return min(w/abs(ux) if ux else 1e9, h/abs(uy) if uy else 1e9)
def seg(a,b):
  x1,y1=P(*a);x2,y2=P(*b); c.line(x1,y1,x2,y2)
arrow={('Mandatory','One'):(1,1),('Optional','One'):(0,1),('Mandatory','Many'):(1,'M'),('Optional','Many'):(0,'M')}
def marker(px,py,ux,uy,mn,mx):
  # p on entity border, u = direction from entity outward toward the other end
  vx,vy=-uy,ux; k=1.0
  def pt(a,b): return (px+ux*a+vx*b, py+uy*a+vy*b)
  if mx=='M':
    for b in (-7,0,7): seg(pt(12,0),pt(0,b))
  else: seg(pt(6,-7),pt(6,7))
  if mn==1: seg(pt(16,-7),pt(16,7))
  else:
    cx,cy=P(*pt(19,0)); c.setFillColorRGB(1,1,1); c.circle(cx,cy,4*sc,stroke=1,fill=1)
c.setLineWidth(1.0*sc); c.setStrokeColorRGB(.35,.35,.35)
for e in d['data']['edges']:
  a,b=S[e['source']],S[e['target']]
  pts=[(a['cx'],a['cy']),(b['cx'],b['cy'])]
  if e['type']=='SelfRelationship':
    dx,dy=b['cx']-a['cx'],b['cy']-a['cy'];L=math.hypot(dx,dy) or 1;sg=1 if e['id'].endswith('(1)') else -1
    mid=((a['cx']+b['cx'])/2-dy/L*45*sg,(a['cy']+b['cy'])/2+dx/L*45*sg); pts=[pts[0],mid,pts[1]]
  # clip ends to borders
  def clip(s,toward):
    dx,dy=toward[0]-s['cx'],toward[1]-s['cy'];L=math.hypot(dx,dy) or 1;ux,uy=dx/L,dy/L;r=boundary(s,ux,uy)
    return (s['cx']+ux*r,s['cy']+uy*r),(ux,uy)
  p0,_=clip(a,pts[1]); p1,u1=clip(b,pts[-2]); full=[p0]+pts[1:-1]+[p1]
  for i in range(len(full)-1): seg(full[i],full[i+1])
  dd=e.get('data') or {}
  if dd.get('maxCardinality'):
    mn,mx=arrow[(dd['minCardinality'],dd['maxCardinality'])]
    ent,other,(pp,uu)=(b,a,(p1,u1)) if b['t']=='Entity' else (a,b,(p0,clip(a,pts[1])[1]))
    marker(pp[0],pp[1],uu[0],uu[1],mn,mx)
c.setStrokeColorRGB(0,0,0); c.setLineWidth(1.3*sc)
for s in S.values():
  t=s['t'];n=s['n'];x,y=P(s['cx']-s['w']/2,s['cy']+s['h']/2);w,h=s['w']*sc,s['h']*sc;cx,cy=P(s['cx'],s['cy'])
  c.setFillColorRGB(1,1,1)
  if t=='Entity':
    c.rect(x,y,w,h,stroke=1,fill=1)
    if n['data'].get('type')=='Weak': c.rect(x+4*sc,y+4*sc,w-8*sc,h-8*sc,stroke=1,fill=0)
  elif t=='Relationship':
    def dia(i):
      p=c.beginPath();p.moveTo(cx-w/2+i,cy);p.lineTo(cx,cy+h/2-i*h/w);p.lineTo(cx+w/2-i,cy);p.lineTo(cx,cy-h/2+i*h/w);p.close();return p
    c.drawPath(dia(0),stroke=1,fill=1)
    if n['data'].get('isIdentifying'): c.drawPath(dia(9*sc),stroke=1,fill=0)
  elif t=='Attribute':
    c.ellipse(x,y,x+w,y+h,stroke=1,fill=1)
    ty=n['data'].get('types') or {}; ty=ty if isinstance(ty,dict) else {}
    if ty.get('Multivalued'): c.ellipse(x+4*sc,y+4*sc,x+w-4*sc,y+h-4*sc,stroke=1,fill=0)
  c.setFillColorRGB(0,0,0)
  font='Helvetica-Bold' if t=='Entity' else ('Helvetica-Oblique' if t=='Label' else 'Helvetica')
  fit={'Entity':0.92,'Relationship':0.72,'Attribute':0.86}.get(t)
  fs=FS*sc
  if fit: fs=min(fs, fs*fit*w/max(1,stringWidth(s['lab'],font,fs)))
  c.setFont(font,fs); tw=stringWidth(s['lab'],font,fs)
  c.drawCentredString(cx,cy-fs*0.35,s['lab'])
  if t=='Attribute':
    ty=n['data'].get('types') or {}; ty=ty if isinstance(ty,dict) else {}
    if ty.get('Unique') or ty.get('Partially Unique'):
      c.setLineWidth(0.8*sc)
      if ty.get('Partially Unique'): c.setDash(2*sc,1.5*sc)
      c.line(cx-tw/2,cy-fs*0.55,cx+tw/2,cy-fs*0.55); c.setDash(); c.setLineWidth(1.3*sc)
c.save(); print('scale',sc)
