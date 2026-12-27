"""Isolated synthetic V21 signed capacity comparison, independent worker lanes."""
import argparse
import heapq
import json
import multiprocessing as mp
import os
import time
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor, FIRST_COMPLETED, wait
from pathlib import Path
from random import Random
from contextlib import contextmanager
from tempfile import TemporaryDirectory

from studio import pg_workspace, pg_org, sdk, cloud_assembly
from studio.pg_store import Pool
from tests.native_pg_fixture import SOURCES, native_workspace
from scripts import bench_native_signed as b

PROCESSES=8
THREADS=4

@contextmanager
def lock_audit(metrics):
    # No SQL added to an actual lock acquisition, nor any production edit.
    # Timings include the existing SQL round trip, not solely lock wait.
    orig_workspace=pg_workspace._lock
    orig_fence=pg_org.fence
    orig_audience=pg_org.event_audience
    orig_exchange=cloud_assembly.exchange
    orig_scope=pg_workspace.Workspace.org_database
    local=metrics.local
    def label(packet):
        data=packet.get("data") or {}
        action=packet.get("action","unknown")
        sub=data.get("action","") if isinstance(data,dict) else ""
        return str(action)+(":"+str(sub) if sub else "")
    def exchange(service,packet):
        prior=getattr(local,"audit_action",None)
        local.audit_action=label(packet)
        try: return orig_exchange(service,packet)
        finally: local.audit_action=prior
    def timed(family,mode,invoke,*,nested=False):
        t=time.perf_counter()
        ok=False
        try:
            result=invoke()
            ok=True
            return result
        finally:
            end=time.perf_counter()
            rec=getattr(local,"record",None)
            if rec is not None:
                rec.setdefault("lock_audit",[]).append(dict(
                    family=family,mode=mode,action=getattr(local,"audit_action",None) or "other",
                    acquire_rpc=end-t,acquired=end,ok=ok,nested=nested))
    def workspace(pg,write):
        return timed("workspace","exclusive" if write else "shared",lambda:orig_workspace(pg,write))
    def fence(pg,family,*keys,shared=False):
        return timed("scope:"+family,"shared" if shared else "exclusive",
                     lambda:orig_fence(pg,family,*keys,shared=shared))
    def audience(pg,*actors,shared=False):
        # Contains the scope:events probe; separately labeled nonadditive.
        return timed("audience_total","shared" if shared else "exclusive",
                     lambda:orig_audience(pg,*actors,shared=shared),nested=True)
    @contextmanager
    def scope(self,*args,**kwargs):
        rec=getattr(local,"record",None)
        before=len(rec.get("lock_audit",[])) if rec is not None else 0
        borrowed=getattr(self.pool.local,"connection",None) is not None
        try:
            with orig_scope(self,*args,**kwargs) as db: yield db
        finally:
            if rec is not None and not borrowed:
                end=time.perf_counter()
                for row in rec.get("lock_audit",[])[before:]:
                    if row["ok"]:
                        row.setdefault("until_outer_scope_exit",max(0,end-row["acquired"]))
    pg_workspace._lock=workspace
    pg_org.fence=fence
    pg_org.event_audience=audience
    cloud_assembly.exchange=exchange
    pg_workspace.Workspace.org_database=scope
    try: yield
    finally:
        pg_workspace._lock=orig_workspace
        pg_org.fence=orig_fence
        pg_org.event_audience=orig_audience
        cloud_assembly.exchange=orig_exchange
        pg_workspace.Workspace.org_database=orig_scope

def audit_summary(rows):
    grouped=defaultdict(list)
    by_family=defaultdict(list)
    for row in rows:
        for lock in row.get("lock_audit",[]):
            grouped[(lock["family"],lock["mode"],lock["action"])].append(lock)
            by_family[(lock["family"],lock["mode"])].append(lock)
    def summarize(group):
        return dict(acquisitions=len(group),errors=sum(not r["ok"] for r in group),
          total_acquire_rpc_s=round(sum(r["acquire_rpc"] for r in group),3),
          acquire_rpc=b.quantiles([r["acquire_rpc"] for r in group]),
          until_outer_scope_exit=b.quantiles([r["until_outer_scope_exit"] for r in group if "until_outer_scope_exit" in r]))
    return dict(by_family=[dict(family=k[0],mode=k[1],**summarize(v))
        for k,v in sorted(by_family.items(),key=lambda item:-sum(r["acquire_rpc"] for r in item[1]))],
      by_action=[dict(family=k[0],mode=k[1],action=k[2],**summarize(v))
        for k,v in sorted(grouped.items(),key=lambda item:-sum(r["acquire_rpc"] for r in item[1]))])

def schedule(n, rounds, rate):
    rng=Random(733)
    period=60/rate
    result=[]
    for cycle in range(rounds):
        order=list(range(n))
        rng.shuffle(order)
        for offset,i in enumerate(order):
            result.append((cycle*period+offset*period/n,i,rng.choice(b.MIX)))
    return result

def worker(rank,spec,plan,ready,go,start,outdir):
    pool=Pool(spec["dsn"],schema=spec["schema"],shared=True)
    try:
        pool.fixture_dsn=spec["dsn"]
        pool._connections.resize(min_size=0,max_size=spec["pool_max"])
        workspace=pg_workspace.Workspace(pool,SOURCES)
        assert workspace.record_namespace==spec["namespace"]
        fleet=b.Fleet(workspace,Path(spec["root"]),len(spec["actors"]))
        fleet.actors=[b.Actor(sdk.Client(Path(path),fleet.send) if i%PROCESSES==rank else None,member,target,serial)
                      for i,(path,member,target,serial) in enumerate(spec["actors"])]
        fleet.public_notes={key:tuple(value) for key,value in spec["public"].items()}
        fleet.private_note_ids=set(spec["private"])
        fleet.tool_id=spec["tool"]
        by_actor=defaultdict(deque)
        for ordinal,(offset,actor,kind) in enumerate(plan):
            if actor%PROCESSES==rank:
                by_actor[actor].append((offset,ordinal,actor,kind))
        todo=[jobs.popleft() for jobs in by_actor.values()]
        heapq.heapify(todo)
        metrics=b.Metrics()
        dispatch=[]
        pending={}
        with metrics.hooks(),lock_audit(metrics),metrics.sample_server(pool),ThreadPoolExecutor(max_workers=THREADS) as executor:
            ready.put(rank)
            assert go.wait(300)
            t0=start.value
            def collect():
                for future in tuple(pending):
                    if future.done():
                        actor=pending.pop(future)
                        future.result()
                        if by_actor[actor]:
                            heapq.heappush(todo,by_actor[actor].popleft())
            while todo or pending:
                collect()
                if not todo and not pending: break
                if not todo or len(pending)>=THREADS:
                    wait(tuple(pending),return_when=FIRST_COMPLETED)
                    continue
                offset,ordinal,actor,kind=todo[0]
                due=t0+offset
                delay=due-time.perf_counter()
                if delay>0:
                    if pending: wait(tuple(pending),timeout=delay,return_when=FIRST_COMPLETED)
                    else: time.sleep(delay)
                    continue
                heapq.heappop(todo)
                if not len(dispatch)%20: b.disk_guard(fleet.root)
                pending[executor.submit(metrics.execute,due,actor,kind,
                    lambda i=actor,k=kind:fleet.actor_action(i,k))]=actor
                dispatch.append((ordinal,time.perf_counter()))
            end=time.perf_counter()
        result=dict(rank=rank,end=end,dispatch=dispatch,records=metrics.results,
                    serials={i:fleet.actors[i].serial for i in range(rank,fleet.n,PROCESSES)},
                    details=metrics.result(t0,end))
        path=Path(outdir)/f"{rank}.json"
        tmp=path.with_suffix(".tmp")
        tmp.write_text(json.dumps(result))
        os.replace(tmp,path)
    finally:
        pool.close()

def measured(fleet,rounds,rate,pool_max,outdir):
    with fleet.workspace.pool.connection() as pg:
        schema,=pg.execute("SELECT current_schema()").fetchone()
    spec=dict(dsn=fleet.workspace.pool.fixture_dsn,schema=schema,namespace=fleet.workspace.record_namespace,
              root=str(fleet.root),actors=[(str(a.client.path),a.member,a.target,a.serial) for a in fleet.actors],
              public=fleet.public_notes,private=fleet.private_note_ids,tool=fleet.tool_id,pool_max=pool_max)
    plan=schedule(fleet.n,rounds,rate)
    ctx=mp.get_context("spawn")
    ready=ctx.Queue()
    go=ctx.Event()
    start=ctx.Value("d",0)
    children=[ctx.Process(target=worker,args=(i,spec,plan,ready,go,start,outdir)) for i in range(PROCESSES)]
    try:
        for p in children: p.start()
        assert {ready.get(timeout=300) for _ in children}==set(range(PROCESSES))
        start.value=time.perf_counter()+.25
        go.set()
        deadline=time.monotonic()+1200
        for p in children: p.join(max(0,deadline-time.monotonic()))
        assert all(p.exitcode==0 for p in children),[p.exitcode for p in children]
        rows=[json.loads((Path(outdir)/f"{i}.json").read_text()) for i in range(PROCESSES)]
        m=b.Metrics()
        m.results=[rec for row in rows for rec in row["records"]]
        expected=Counter((actor,kind) for _,actor,kind in plan)
        assert Counter((r["actor"],r["kind"]) for r in m.results)==expected
        assert sorted(o for row in rows for o,t in row["dispatch"])==list(range(len(plan)))
        for row in rows:
            assert all(plan[o][1]%PROCESSES==row["rank"] for o,_ in row["dispatch"])
            assert all(r["actor"]%PROCESSES==row["rank"] for r in row["records"])
            for i,serial in row["serials"].items():
                i=int(i)
                assert i%PROCESSES==row["rank"]
                assert serial==spec["actors"][i][3]+rounds
                fleet.actors[i].serial=serial
        offsets=[x[0] for x in plan]
        m.queued=[max(0,bisect_right(offsets,t-start.value)-j-1)
            for j,t in enumerate(sorted(t for row in rows for _,t in row["dispatch"]))]
        # Every actor's records are in exclusive execution order. Match each
        # real completion to its exact nominal due offset to expose backlog
        # across each offered period, not just the total finite drain.
        due_by_actor=defaultdict(deque)
        for offset,actor,kind in plan: due_by_actor[actor].append((offset,kind))
        completed_at=[]
        for rec in m.results:
            offset,kind=due_by_actor[rec["actor"]].popleft()
            assert rec["kind"]==kind
            completed_at.append(offset+rec["total"])
        assert all(not pending for pending in due_by_actor.values())
        dispatch_at=sorted(t-start.value for row in rows for _,t in row["dispatch"])
        completed_at.sort()
        per_round=[]
        for cycle in range(1,rounds+1):
            boundary=cycle*60/rate
            offered=cycle*fleet.n
            dispatched=bisect_left(dispatch_at,boundary)
            completed=bisect_left(completed_at,boundary)
            per_round.append(dict(cycle=cycle,offered=offered,dispatched=dispatched,completed=completed,
                                  queued=offered-dispatched,outstanding=offered-completed))
        result=m.result(start.value,max(row["end"] for row in rows))
        result["round_boundary_backlog"]=per_round
        result["lock_audit"]=audit_summary(m.results)
        result.pop("pg_wait_sampling")
        result.pop("inflight_max")
        result.update(processes=PROCESSES,threads_per_process=THREADS,pool_max_per_process=pool_max,
                      mode="paced",rounds=rounds,offered_per_second=fleet.n*rate/60,
                      per_process=[row["details"] for row in rows])
        assert not result["errors"] and result["actors"]==fleet.n
        return result
    finally:
        for p in children:
            if p.is_alive(): p.terminate()
        for p in children:
            if p.pid is not None: p.join()
        ready.close()
        ready.join_thread()

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--size",type=int,choices=(10,1000),required=True)
    parser.add_argument("--rate",type=float,choices=(2,60),required=True)
    parser.add_argument("--rounds",type=int,choices=(3,10),required=True)
    args=parser.parse_args()
    assert (args.size,args.rate,args.rounds) in ((10,60,3),(1000,2,10))
    print(json.dumps(dict(available_cpus=os.process_cpu_count(),processes=PROCESSES,threads=THREADS,ready_per_actor=True)),flush=True)
    with native_workspace() as workspace,TemporaryDirectory() as root,TemporaryDirectory() as results:
        fleet=b.Fleet(workspace,Path(root),args.size)
        t=time.perf_counter()
        fleet.seed()
        print(json.dumps(dict(actors=args.size,seed_seconds=round(time.perf_counter()-t,2),
            active_memberships=fleet.applicants+1,coordinator_in_workload=fleet.coordinator_in_workload,
            signed_placement_preview_pages=fleet.placement_pages_read,footprint=b.footprint(fleet),
            acl_before=fleet.acl_race(),replay_order=fleet.replay_order_race(),
            serial_replay=fleet.same_serial_race())),flush=True)
        for i,k in enumerate(sorted(set(b.MIX))): fleet.actor_action(i%fleet.n,k)
        for actor in fleet.actors: b.process_inbox(actor.client)
        result=measured(fleet,args.rounds,args.rate,8,results)
        print(json.dumps(dict(configured_actors=args.size,footprint=b.footprint(fleet),**result)),flush=True)
        print(json.dumps(dict(actors=args.size,acl_after=fleet.acl_race(),
            replay_after=fleet.replay_order_race(),serial_after=fleet.same_serial_race())),flush=True)

if __name__=="__main__":
    main()
