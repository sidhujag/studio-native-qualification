import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1])
def gitsha(s):
 b=s.encode()
 return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
for item in [*json.load(open(sys.argv[2])),*json.load(open(sys.argv[3]))]:
 p=root/item["path"]
 s=p.read_text()
 assert gitsha(s)==item["pre"],str(p)
 for old,new in item.get("changes",[]):
  assert s.count(old)==1,(str(p),old[:60])
  s=s.replace(old,new)
 s+=item.get("append","")
 assert gitsha(s)==item["post"],str(p)
 p.write_text(s)
 print("EXACT_OVERLAY",item["path"],item["post"])
