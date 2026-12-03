import sys,json,time,urllib.request,urllib.parse
def query(q):
    for a in range(6):
        for u in ['https://z.overpass-api.de/api/interpreter','https://overpass.openstreetmap.fr/api/interpreter','https://overpass-api.de/api/interpreter']:
            try:
                r=urllib.request.Request(u,data=urllib.parse.urlencode({'data':q}).encode(),headers={'User-Agent':'epl342-mdms-datagen'})
                return json.loads(urllib.request.urlopen(r,timeout=170).read())
            except Exception as e: print('retry',str(e)[:50],file=sys.stderr); time.sleep(8)
if __name__=='__main__':
    d=query(sys.argv[1])
    json.dump(d,open(sys.argv[2],'w'))
    print(len(d['elements']))
