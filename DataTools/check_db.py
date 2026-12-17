import sys,sqlite3,pathlib
p=pathlib.Path(sys.argv[1]);assert p.is_file(),p
with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
    meta=db.execute('SELECT region,source,date FROM meta').fetchone();assert meta[:2]==tuple(sys.argv[2:4]),meta
    assert 'address' in {row[1] for row in db.execute('PRAGMA table_info(places)')}, 'Schema 0.8 address column missing'
    counts=dict(db.execute('SELECT level,count(*) FROM places GROUP BY level'))
    if meta[1]=='OSM': assert all(counts.get(i,0)>0 for i in [0,1,2]),counts
    assert sum(counts.values())>0
    assert db.execute('PRAGMA quick_check').fetchone()[0]=='ok'
    print(meta,counts)
