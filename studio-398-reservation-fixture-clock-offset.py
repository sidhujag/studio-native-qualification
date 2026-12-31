

# Synthetic qualification only: the exact stock guarded and unguarded methods
# remain untouched. Raise only the exterior Apps wall clock after archive setup.
from types import SimpleNamespace as _ClockNamespace
from studio import cloud_apps as _clock_apps
_original_reservation_fixture=Knowledge._exact_native_reservations

def _offset_reservation_fixture(self):
    w=self.w
    offset=0
    invoke=self.invoke
    self.enterContext(patch.object(_clock_apps,"time",_ClockNamespace(time=lambda:w.now+offset)))
    def observed(index,name,request=None,**args):
        nonlocal offset
        if name!="claim" or request!="native-reservation-0003":
            return invoke(index,name,request,**args)
        with w.db() as db:
            saved=json.loads(db.execute("SELECT result FROM org_peer_writes WHERE operation=%s",(request,)).fetchone()[0])
        assert saved["state"]=="claimed" and saved["until"]==w.now+45,saved
        offset=46
        sampled=int(_clock_apps.time.time())
        result=invoke(index,name,request,**args)
        print("RESERVATION_SYNTHETIC_CLOCK",json.dumps(dict(request=request,frozen=w.now,exterior=w.now+offset,
            effective=sampled,direct=saved,native=result["data"]),sort_keys=True),flush=True)
        return result
    self.enterContext(patch.object(self,"invoke",observed))
    return _original_reservation_fixture(self)

Knowledge._exact_native_reservations=_offset_reservation_fixture
