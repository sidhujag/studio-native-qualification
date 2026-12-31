import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1])
def sha(raw): return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
for filename in sys.argv[2:4]:
    row=json.loads(pathlib.Path(filename).read_text()); path=root/row["path"]; raw=path.read_bytes()
    assert sha(raw)==row["pre"],row["path"]
    if sys.argv[4]=="baseline" and not row["path"].startswith("tests/"):
        continue
    for edit in row["edits"]:
        old,new=edit["old"].encode(),edit["new"].encode()
        assert raw.count(old)==1,(row["path"],old[:100])
        raw=raw.replace(old,new,1)
    assert sha(raw)==row["post"],(row["path"],sha(raw))
    path.write_bytes(raw)
