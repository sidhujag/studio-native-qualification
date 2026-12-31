import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1]); row=json.loads(pathlib.Path(sys.argv[2]).read_text()); path=root/row["path"]
def sha(raw): return hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
raw=path.read_bytes(); assert sha(raw)==row["pre"]
mark=row["marker"].encode(); assert raw.count(mark)==1
raw=raw.replace(mark,row["fixture"].encode()+mark,1); assert sha(raw)==row["post"]
path.write_bytes(raw)
