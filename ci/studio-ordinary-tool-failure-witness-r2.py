import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1]);x=json.load(open(sys.argv[2]))
p=root/x["path"];body=p.read_text()
def blob(s):
 b=s.encode();return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
assert blob(body)==x["pre"] and body.count(x["marker"])==1
body=body.replace(x["marker"],x["fixture"]+x["marker"])
assert blob(body)=="169e80e9cb9ff243436310137ac8ed489cf872ae"
p.write_text(body)
