import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1]);d=json.load(open(sys.argv[2]));mode=sys.argv[3]
def gitsha(s):
 b=s.encode()
 return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
p=root/'tests/test_agent_decisions.py';text=p.read_text()
assert gitsha(text)==d["fixture"] and text.count(d["marker"])==1
text=text.replace(d["marker"],d["fixture_text"]+d["marker"])
p.write_text(text)
print("EXACT_FIXTURE",gitsha(text))
p=root/'studio/agent_recall.py';text=p.read_text()
assert gitsha(text)==d["source"] and text.count(d["old"])==1
if mode=="candidate":
 text=text.replace(d["old"],d["next"]);p.write_text(text)
print("EXACT_RECALL",gitsha(text),mode)
