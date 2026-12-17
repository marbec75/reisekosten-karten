#!/usr/bin/env python3
"""Build regional OSM SQLite packages from public extracts. No personal data input.
Optional Overture GeoJSON is converted into a SEPARATE database (licenses stay separate).
"""
import argparse, sqlite3, pathlib, datetime, urllib.request, tempfile, math, json, os
REGIONS={'BW':'baden-wuerttemberg','BY':'bayern','BE':'berlin','BB':'brandenburg','HB':'bremen','HH':'hamburg','HE':'hessen','MV':'mecklenburg-vorpommern','NI':'niedersachsen','NW':'nordrhein-westfalen','RP':'rheinland-pfalz','SL':'saarland','SN':'sachsen','ST':'sachsen-anhalt','SH':'schleswig-holstein','TH':'thueringen'}
def create(path,region,source):
    p=pathlib.Path(path);p.parent.mkdir(parents=True,exist_ok=True);p.unlink(missing_ok=True)
    db=sqlite3.connect(p);db.executescript('CREATE TABLE meta(region TEXT, source TEXT, date TEXT); CREATE TABLE places(name TEXT NOT NULL, kind TEXT NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL, level INTEGER NOT NULL, address TEXT);')
    db.execute('INSERT INTO meta VALUES (?,?,?)',(region,source,datetime.date.today().isoformat()));return db
def finish(db):
    db.execute('CREATE INDEX lat_idx ON places(level,lat,lon)');db.commit();n=db.execute('SELECT count(*) FROM places').fetchone()[0];db.close();
    if n==0: raise RuntimeError('Empty regional package')
    print('Rows:',n)
def add(db,name,kind,lat,lon,level,address=None):
    if name and len(name)<=150 and math.isfinite(lat) and math.isfinite(lon) and abs(lat)<=90 and abs(lon)<=180: db.execute('INSERT INTO places VALUES(?,?,?,?,?,?)',(name,kind,lat,lon,level,address))
def address(t):
    street=t.get('addr:street') or t.get('addr:place')
    if not street:return None
    line=' '.join(x for x in (street,t.get('addr:housenumber')) if x)
    city=' '.join(x for x in (t.get('addr:postcode'),t.get('addr:city') or t.get('addr:town') or t.get('addr:village')) if x)
    return ', '.join(x for x in (line,city) if x)
def classify(t):
    name=t.get('name') or t.get('brand');a=t.get('amenity');s=t.get('shop');h=t.get('highway');p=t.get('place');office=t.get('office')
    if a in ('fuel','charging_station'): return name or ('Tankstelle' if a=='fuel' else 'Ladestation'),'Tankstelle',0
    if a in ('restaurant','cafe','fast_food'): return name,'Pause',0
    if name and (s in ('car','car_repair','motorcycle','car_parts','tyres') or a=='vehicle_inspection'):return name,'Einsatzort',0
    if name and (s or office or t.get('craft') or t.get('industrial') or a in ('car_rental','vehicle_inspection','parking') or t.get('building') in ('commercial','industrial','retail')): return name,'Prüfen',0
    if name and p in ('city','town','village','hamlet','suburb','quarter','neighbourhood'):return name,'Prüfen',2
    if t.get('addr:street') and t.get('addr:housenumber'):return address(t),'Prüfen',1
    if name and h and h not in ('footway','path','cycleway','steps'):return name,'Prüfen',1
    return None

def osm_build(args):
    import osmium
    out=pathlib.Path(args.out);db=create(out,args.region,'OSM')
    class Handler(osmium.SimpleHandler):
        def node(self,n):
            c=classify(n.tags)
            if c and c[0] and n.location.valid(): add(db,c[0],c[1],n.location.lat,n.location.lon,c[2],address(n.tags))
        def way(self,w):
            c=classify(w.tags)
            if not c or not c[0]:return
            pts=[(n.lat,n.lon) for n in w.nodes if n.location.valid()]
            if not pts:return
            if c[2]==1 and w.tags.get('highway'):
                for i,(lat,lon) in enumerate(pts):
                    if i==0: add(db,c[0],c[1],lat,lon,1);continue
                    a,b=pts[i-1];steps=max(1,min(1000,int(math.hypot((lat-a)*111000,(lon-b)*75000)/100)+1))
                    for j in range(1,steps+1):add(db,c[0],c[1],a+(lat-a)*j/steps,b+(lon-b)*j/steps,1)
            else:add(db,c[0],c[1],sum(p[0] for p in pts)/len(pts),sum(p[1] for p in pts)/len(pts),c[2],address(w.tags))
    with tempfile.TemporaryDirectory() as tmp:
        p=args.pbf
        if not p:
            p=pathlib.Path(tmp)/'region.osm.pbf';slug=REGIONS[args.region];url=f'https://download.geofabrik.de/europe/germany/{slug}/{slug}-latest.osm.pbf';print('Downloading',url,flush=True)
            with urllib.request.urlopen(url,timeout=120) as r,open(p,'wb') as f:
                n=0;last=0;total=int(r.headers.get('Content-Length') or 0)
                while chunk:=r.read(1024*1024):
                    f.write(chunk);n+=len(chunk)
                    if n-last>=25*1024*1024:
                        print(f'Download: {n//1024//1024} / {total//1024//1024 if total else "?"} MiB',flush=True);last=n
                if total and n!=total:raise RuntimeError('Unvollständiger PBF-Download')
            print('Converting OSM data …',flush=True)
        Handler().apply_file(str(p),locations=True,idx='sparse_file_array,'+str(pathlib.Path(tmp)/'nodes.idx'))
    print('Creating SQLite index …',flush=True)
    finish(db)
def overture_build(args):
    db=create(args.out,args.region,'Overture')
    with open(args.geojson,encoding='utf-8') as f: data=json.load(f)
    for feature in data['features']:
        g=feature.get('geometry') or {};p=feature.get('properties') or {};names=p.get('names') or {};name=names.get('primary') if isinstance(names,dict) else None
        if g.get('type')!='Point' or not name:continue
        cats=p.get('categories') or {};cat=str(cats.get('primary','') if isinstance(cats,dict) else cats).lower();kind='Tankstelle' if any(x in cat for x in ('gas_station','fuel','charging_station')) else ('Pause' if any(x in cat for x in ('restaurant','cafe')) else 'Prüfen')
        lon,lat=g['coordinates'][:2];add(db,name,kind,lat,lon,0)
    finish(db)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--region',choices=REGIONS,required=True);p.add_argument('--out',required=True);p.add_argument('--pbf');p.add_argument('--geojson');a=p.parse_args();overture_build(a) if a.geojson else osm_build(a)
