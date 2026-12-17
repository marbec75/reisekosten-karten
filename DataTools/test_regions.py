import tempfile, pathlib, sqlite3, subprocess, sys
from build_regions import create, add, finish, classify, address
with tempfile.TemporaryDirectory() as tmp:
    dbpath=pathlib.Path(tmp)/'BW_OSM.sqlite'
    db=create(dbpath,'BW','OSM')
    firm={'name':'Test Autohaus','shop':'car','addr:street':'Teststraße','addr:housenumber':'18','addr:postcode':'73240','addr:city':'Wendlingen'}
    assert classify(firm)==('Test Autohaus','Einsatzort',0)
    assert address(firm)=='Teststraße 18, 73240 Wendlingen'
    assert classify({'addr:street':'Teststraße','addr:housenumber':'18','addr:postcode':'73240','addr:city':'Wendlingen'})==('Teststraße 18, 73240 Wendlingen','Prüfen',1)
    add(db,'Test Autohaus','Einsatzort',48.7,9.3,0,address(firm))
    add(db,'Teststraße 18, 73240 Wendlingen','Prüfen',48.7,9.3,1,address(firm))
    add(db,'Wendlingen','Prüfen',48.7,9.3,2)
    finish(db)
    subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name('check_db.py')),str(dbpath),'BW','OSM'],check=True)
    with sqlite3.connect(dbpath) as read:
        result=read.execute('SELECT name,kind,lat,lon,level,address FROM places WHERE lat BETWEEN ? AND ? AND lon BETWEEN ? AND ? AND level=? ORDER BY ((lat-?)*(lat-?)+(lon-?)*(lon-?)*0.45) LIMIT 40',(48.69,48.71,9.29,9.31,0,48.7,48.7,9.3,9.3)).fetchall()
        assert result[0][-1]==address(firm)
    # invalid schema from 0.7 must not be accepted as 0.8
    legacy=pathlib.Path(tmp)/'legacy.sqlite'
    with sqlite3.connect(legacy) as db:
        db.execute('create table meta(region,source,date)');db.execute("insert into meta values('BW','OSM','2026-12-17')")
        db.execute('create table places(name,kind,lat,lon,level)')
    reject=subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name('check_db.py')),str(legacy),'BW','OSM'],capture_output=True)
    assert reject.returncode!=0
print('Synthetic SQLite address, query, metadata and old schema rejection: OK')
# Optional real osmium parser smoke test on generated tiny XML.
try:
    import osmium
except ImportError:
    print('osmium missing; parser smoke test not executed')
else:
    with tempfile.TemporaryDirectory() as tmp:
        f=pathlib.Path(tmp)/'synthetic.osm'
        f.write_text('''<?xml version="1.0" encoding="UTF-8"?>
<osm version="0.6" generator="ReisekostenTest">
<node id="1" lat="48.700000" lon="9.300000"><tag k="name" v="Test Autohaus"/><tag k="shop" v="car"/><tag k="addr:street" v="Teststraße"/><tag k="addr:housenumber" v="18"/><tag k="addr:postcode" v="73240"/><tag k="addr:city" v="Wendlingen"/></node>
<node id="2" lat="48.700100" lon="9.300100"><tag k="addr:street" v="Teststraße"/><tag k="addr:housenumber" v="20"/><tag k="addr:postcode" v="73240"/><tag k="addr:city" v="Wendlingen"/></node>
<node id="3" lat="48.700200" lon="9.300200"><tag k="name" v="Teststadt"/><tag k="place" v="town"/></node>
<way id="4"><nd ref="1"/><nd ref="2"/><tag k="name" v="Teststraße"/><tag k="highway" v="residential"/></way></osm>''',encoding='utf-8')
        out=pathlib.Path(tmp)/'out.sqlite'
        subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name('build_regions.py')),'--region','BW','--pbf',str(f),'--out',str(out)],check=True)
        subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name('check_db.py')),str(out),'BW','OSM'],check=True)
        with sqlite3.connect(out) as db:
            assert db.execute("SELECT address FROM places WHERE name='Test Autohaus'").fetchone()[0]=='Teststraße 18, 73240 Wendlingen'
    print('OSM parser fixture: OK')
