import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1]); packet=json.loads(pathlib.Path(sys.argv[2]).read_text())
def sha(raw): return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
for key in ("test", "source") if sys.argv[3]=="candidate" else ("test",):
    row=packet[key]; path=root/row["path"]; content=path.read_bytes()
    assert sha(content)==row["pre"],row["path"]
    for edit in row["edits"]:
        old,new=edit["old"].encode(),edit["new"].encode()
        assert content.count(old)==1,(row["path"],old[:100])
        content=content.replace(old,new,1)
    assert sha(content)==row["post"],(row["path"],sha(content))
    path.write_bytes(content)
