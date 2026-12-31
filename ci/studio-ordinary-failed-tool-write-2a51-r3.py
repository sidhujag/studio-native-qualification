import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1]); packet={**json.loads(pathlib.Path(sys.argv[2]).read_text()),**json.loads(pathlib.Path(sys.argv[3]).read_text())}
def sha(raw): return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
for path,row in packet.items():
    target=root/path; content=target.read_bytes()
    assert sha(content)==row["pre"],path
    if sys.argv[4]=="baseline" and not path.startswith("tests/"):
        continue
    for edit in row["edits"]:
        old,new=edit["old"].encode(),edit["new"].encode()
        assert content.count(old)==1,(path,old[:100])
        content=content.replace(old,new,1)
    assert sha(content)==row["post"],(path,sha(content))
    target.write_bytes(content)
