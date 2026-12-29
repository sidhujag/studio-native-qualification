#!/usr/bin/env python3
"""PR #713: paired native task-receipt projection on positive synthetic records.

Requires two exact checkouts (or exact source archives), their usual Python
dependencies, psycopg, and a disposable localhost PostgreSQL server. This
isolates the changed owner attach/card projection, not the web service, account
placement, tool invocation, or whole Board route. It never sends a request.
"""
import argparse
import ast
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import random
import statistics
import subprocess
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

BASE = "8d0007991c12653f5acc0e3c4ab960127ad8bd6f"
CANDIDATE = "e3d15682617e3939163e0a1732452fbba8fbf394"
BASE_FILES = {
    "studio/org_peer_tasks.py": "18b1317e86bb71a31c2fc6bd44c3c7553777360c",
    "studio/org_team_board.py": "d1e6f8a82b583fe907728b91eb6f2569b988dc00",
}
CANDIDATE_FILES = {
    "studio/org_peer_tasks.py": "403642c5a478a7f96daeb7a739b8b3c5775c936e",
    "studio/org_team_board.py": "86d137b4242bd44c7c70276ecfb5e569a35ab29e",
}
SHARED_FILES = {
    "studio/org_worklog.py": "9b6b7bd9c010789dbcd20d213a45f3a90fa1a3d8",
    "studio/org_work_state.py": "e16214ca9ca6a4f3e3bb162d8d1cd7ce1bb397d5",
    "studio/peer_participation.py": "095f644865a2f267f8f93857aeb45cef670fd39b",
    "studio/pg_org.py": "fdf1679dd2047190cc9f7d4fd486f872e0f2b9db",
    "studio/agent_store.py": "02c10e5cba6c9139276d4acc06871fdc5de0dc79",
}


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def blob(path):
    content = path.read_bytes()
    return hashlib.sha1(f"blob {len(content)}\0".encode() + content).hexdigest()


def verify(path, revision, files):
    if (path / ".git").exists():
        actual = subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"], text=True).strip()
        if actual != revision:
            raise ValueError(f"Expected {revision}, got {actual}")
    for name, expected in (files | SHARED_FILES).items():
        actual = blob(path / name)
        if actual != expected:
            raise ValueError(f"{revision} {name}: expected {expected}, got {actual}")


def function_subset(path, names, namespace):
    nodes = [n for n in ast.parse(path.read_text()).body
             if isinstance(n, ast.FunctionDef) and n.name in names]
    if {n.name for n in nodes} != names:
        raise ValueError(f"Missing expected definitions in {path.name}")
    # All other called helpers are byte-identical at the two pinned heads.
    exec(compile(ast.Module(body=nodes, type_ignores=[]), path.name, "exec"), namespace)


class Scope:
    """Already-eligible synthetic owner projection. No access or signer path."""
    owner = True
    actor = "owner"
    enabled = True
    grant = "fixture-local-positive"

    def __init__(self, db, people):
        self.db = db
        self._members = {m: dict(sector=f"Department {i%9}") for i, m in enumerate(people)}
        self.seats = {m: SimpleNamespace(key=f"seat-{m}", name=m, parent="coordinator") for m in people}

    def seat(self, actor):
        return self.seats.get(actor)

    def current(self, actor, key):
        return actor in self.seats and self.seats[actor].key == key

    def oversees(self, actor):
        return actor in self.seats


def fixture(participation, encode):
    rng = random.Random(77431)
    people = ["coordinator"] + [f"member-{i:03d}" for i in range(1, 129)]
    roots, receipts, approvals = {}, [], []
    groups = {"sparse": [], "mixed": [], "dense": [], "many_sparse": []}

    def root(key, closed, group):
        groups[group].append(key)
        roots[key] = dict(id=key, kind="opportunity", state="closed" if closed else "open",
                          actor="coordinator", title=f"Positive lesson task {key}",
                          reason="Reviewed lesson delivery" if closed else "", claimant="",
                          created=1000, changed=1100 if closed else 1000, audience="studio")

    def report(kind):
        if kind == 0:
            return None
        value = participation.unknown_progress()
        if kind in (2, 4):
            value["blockers"] = "Waiting for the next lesson asset."
        if kind in (3, 4):
            value["intervention"] = dict(requested=True, when="Before class")
        if kind in (1, 2, 3, 4):
            value["next_action"] = "Prepare the next classroom example."
        if kind == 5:
            value.update(next_action="", blockers="", intervention=dict(requested=False, when=""))
        return encode(participation.progress(value))

    def sequence(key, actor, steps, offset):
        return [(key, actor, f"seat-{actor}", actor, 1000 + offset + i//2, step, "", "",
                 f"{step} lesson report {key} / {actor} / {i}" if (i + offset)%4 else "",
                 0, 0, 0, "", progress) for i, (step, progress) in enumerate(steps)]

    def append_interleaved(sequences):
        # Each worker's own sequence stays in order; receipt order between
        # independent workers varies on the same ordinary task.
        while any(sequences):
            seq = rng.choice([s for s in sequences if s])
            receipts.append(seq.pop(0))

    def sparse(key, i, group):
        closed = i%7 == 0
        root(key, closed, group)
        person = people[1 + i%128]
        if closed:
            receipts.extend(sequence(key, person, [("volunteer", None), ("submit", None)], 0))
            approvals.append((key, person))
        elif i%4:
            steps = [("volunteer", report(i%6))]
            steps.extend(("update", report((i+j)%6)) for j in range(i%4 - 1))
            receipts.extend(sequence(key, person, steps, 0))

    for i in range(128):
        sparse(i+1, i, "sparse")
    for i in range(128):
        key = 200+i
        closed = i%6 == 0
        root(key, closed, "mixed")
        sequences = []
        for j, person in enumerate(rng.sample(people[1:], 4+i%9)):
            steps = [("volunteer", report((i+j)%6))]
            steps.extend(("update", report(rng.randrange(6))) for _ in range((i+j)%5))
            if j%3 == 0:
                steps.append(("update", None))
            if closed or (i+j)%6 == 0:
                steps.append(("submit", None))
                if closed or (i+j)%12 == 0:
                    approvals.append((key, person))
            elif (i+j)%7 == 0:
                steps.extend([("decline", None), ("volunteer", report((i+j)%6)), ("update", None)])
            elif (i+j)%8 == 0:
                steps.append(("decline", None))
            sequences.append(sequence(key, person, steps, j%3))
        append_interleaved(sequences)

    for i in range(16):
        key = 400+i
        root(key, False, "dense")
        sequences = []
        for j, person in enumerate(people[1:65]):
            steps = [("volunteer", report(j%6))]
            steps.extend(("update", report((j+k)%6)) for k in range(12))
            steps.append(("update", None))
            if (j+i)%9 == 0:
                steps.append(("submit", None))
            sequences.append(sequence(key, person, steps, j%3))
        append_interleaved(sequences)

    for i in range(1024):
        sparse(1000+i, i, "many_sparse")
    # A fresh identity table starts at 1. Review the actual corresponding
    # synthetic submission, not a guessed unrelated receipt.
    submit_ids = {(row[0], row[1]): i for i, row in enumerate(receipts, 1) if row[5] == "submit"}
    rng.shuffle(approvals)
    approval_rows = [(key, "coordinator", "seat-coordinator", "coordinator", 1090, "approve", member,
                      f"seat-{member}", "Reviewed the lesson.", 0, 0, submit_ids[key, member], "", None)
                     for key, member in approvals]
    assert len(roots) == 1296 and len(receipts) + len(approval_rows) == 20731
    return people, roots, groups, receipts, approval_rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path, help="New JSON report path")
    parser.add_argument("--warm-pairs", type=int, default=10)
    parser.add_argument("--fresh-pairs", type=int, default=7)
    parser.add_argument("--sql-pairs", type=int, default=7)
    args = parser.parse_args()
    if min(args.warm_pairs, args.fresh_pairs, args.sql_pairs) < 1:
        parser.error("Use positive sample counts")
    if args.output.exists():
        parser.error("Use a new report path")
    verify(args.base, BASE, BASE_FILES)
    verify(args.candidate, CANDIDATE, CANDIDATE_FILES)
    sys.path.insert(0, str(args.candidate.resolve()))
    import psycopg
    from psycopg import sql
    from psycopg.conninfo import conninfo_to_dict
    from studio import pg_org, org_peer_tasks, org_team_board, org_worklog, peer_participation
    from studio.agent_store import encode

    # Literal loopback only; a new uniquely-named schema is created and
    # removed by this run. No existing workspace tables are accessed.
    dsn = os.environ.get("STUDIO_TEST_PG_URL", "")
    if not dsn:
        parser.error("Set STUDIO_TEST_PG_URL for a disposable local PostgreSQL database")
    options = conninfo_to_dict(dsn)
    if (options.get("host") not in ("127.0.0.1", "::1")
            or options.get("service") or options.get("hostaddr")
            or os.getenv("PGHOSTADDR") or os.getenv("PGSERVICE")):
        parser.error("Use a disposable database on literal loopback with no service/hostaddr override")

    parent_tasks, parent_board = dict(vars(org_peer_tasks)), dict(vars(org_team_board))
    function_subset(args.base / "studio/org_peer_tasks.py", {"attach"}, parent_tasks)
    function_subset(args.base / "studio/org_team_board.py", {"_card", "_peer"}, parent_board)
    people, roots, groups, receipts, approval_rows = fixture(peer_participation, encode)
    fixture_hash = sha([people, roots, groups, receipts, approval_rows])
    schema = "agent2_board_repro_" + uuid4().hex
    result = dict(base=BASE, candidate=CANDIDATE, fixture_sha256=fixture_hash,
                  roster=len(people), roots=len(roots), receipts=len(receipts)+len(approval_rows),
                  warm_pairs=args.warm_pairs, fresh_pairs=args.fresh_pairs, sql_pairs=args.sql_pairs,
                  python=sys.version.split()[0], workloads={})
    print("Fixture SHA256", fixture_hash, "roots", len(roots),
          "receipts", len(receipts)+len(approval_rows), flush=True)

    @contextmanager
    def db_transaction(*, write=False):
        with psycopg.connect(dsn) as connection, connection.transaction():
            if not write:
                connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
            connection.execute(sql.SQL("SET LOCAL search_path TO {}").format(sql.Identifier(schema)))
            db = pg_org.Database(connection, write=write, repeatable_snapshot=not write)
            try:
                yield db
            finally:
                db.close()

    def seed(db):
        db.execute("CREATE TABLE org_peer_entries(id BIGINT PRIMARY KEY)")
        org_peer_tasks.install(db)
        db.executemany("INSERT INTO org_peer_entries VALUES(%s)", [(key,) for key in roots])
        insert = """INSERT INTO org_peer_task_events
            (target,actor,seat,name,at,step,member,recipient,body,through,output,submission,reservation,progress)
            VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)"""
        db.executemany(insert, receipts)
        actual = {(r[0], r[1]): r[2] for r in db.execute(
            "SELECT target,actor,id FROM org_peer_task_events WHERE step='submit'")}
        assert all(actual[row[0], row[6]] == row[11] for row in approval_rows)
        db.executemany(insert, approval_rows)
        db.execute("ANALYZE org_peer_task_events")
        assert db.execute("SELECT count(*) FROM org_peer_task_events").fetchone()[0] == result["receipts"]

    def project(db, root_ids, candidate):
        scope = Scope(db, people)
        board = SimpleNamespace(scope=scope, records={k: dict(roots[k]) for k in root_ids},
                                claims={}, _drafts=set(), _stale_authors=set(), task_receipts={})
        view = object.__new__(org_worklog.View)
        execute, tracked = db.execute, []

        def observed(query, params=None):
            rows = execute(query, params)
            tracked.append(dict(sql=query, params=params, rowcount=rows.rowcount))
            return rows

        with patch.object(db, "execute", side_effect=observed):
            if candidate:
                org_peer_tasks.attach(board, opportunities=root_ids, actions=False,
                                      owner_rows=org_team_board._card_events)
            else:
                parent_tasks["attach"](board, opportunities=root_ids, actions=True)
        cards = {}
        for key in root_ids:
            events = board.task_log[key]
            if candidate:
                item = org_team_board._peer(view, board, board.records[key], summary=events and events[0])
            else:
                item = parent_board["_peer"](view, board, board.records[key])
            cards[key] = item
        return cards, tracked, sum(len(v) for v in board.task_log.values()), (
            sum(v[0]["workers"] is not None for v in board.task_log.values() if v) if candidate else 0)

    def pages(cards):
        value = []
        for lane in org_team_board._LANES:
            cursor = ""
            while True:
                page = org_team_board._Page(lane, "fixture", cursor)
                for card in cards.values():
                    if card and card[0] == lane:
                        page.add(card[1])
                projected = page.result()
                value.append([lane, cursor, projected])
                if not projected["before"]:
                    break
                cursor = projected["before"]
        return value

    def native_plan(db, query):
        plan = db.execute("EXPLAIN (ANALYZE,BUFFERS,FORMAT JSON) " + query["sql"],
                          query["params"]).fetchone()[0][0]
        top = plan["Plan"]
        return dict(execution_ms=plan["Execution Time"],
                    planning_ms=plan.get("Planning Time"),
                    shared_blocks=top.get("Shared Hit Blocks", 0) + top.get("Shared Read Blocks", 0),
                    actual_rows=top["Actual Rows"], explain=plan)

    labels = ("parent", "candidate")
    def pair_order(rng):
        order = list(labels)
        rng.shuffle(order)
        return order

    def timed(db, ids, label, reference):
        start = time.perf_counter_ns()
        cards, _, _, _ = project(db, ids, label == "candidate")
        ms = (time.perf_counter_ns() - start) / 1e6
        assert cards == reference
        return round(ms, 6)

    def summarize_samples(samples):
        return {label: dict(median_ms=statistics.median(values),
                            range_ms=[min(values), max(values)], samples_ms=values)
                for label, values in samples.items()}

    def compare_warm(db, name, ids):
        assert db.execute("SHOW transaction_read_only").fetchone()[0] == "on"
        reference, old_queries, old_events, _ = project(db, ids, False)
        candidate, new_queries, new_events, summarized = project(db, ids, True)
        assert candidate == reference, f"{name}: full card mismatch"
        old_pages, new_pages = pages(reference), pages(candidate)
        assert old_pages == new_pages, f"{name}: lane page mismatch"
        queries = {"parent": old_queries, "candidate": new_queries}
        workload = dict(roots=len(ids), lane_counts=dict(Counter(v[0] for v in reference.values() if v)),
                        card_sha256=sha(reference), pages=len(old_pages), page_sha256=sha(old_pages),
                        retained_events={"parent": old_events, "candidate": new_events},
                        summarized_roots=summarized, queries=queries)
        plans = {label: [] for label in labels}
        rng = random.Random(29221)
        for _ in range(args.sql_pairs):
            for label in pair_order(rng):
                pieces = [native_plan(db, q) for q in queries[label]]
                plans[label].append(pieces)
        # Retain one full plan per exact query, plus every sampled measured
        # total, not a materialized wall-time trace or a cherry-picked run.
        workload["native_sql"] = {}
        for label, runs in plans.items():
            execution = [sum(p["execution_ms"] for p in parts) for parts in runs]
            buffers = [sum(p["shared_blocks"] for p in parts) for parts in runs]
            workload["native_sql"][label] = dict(
                execution_ms=execution, median_execution_ms=statistics.median(execution),
                shared_blocks=buffers, returned_rows=sum(q["rowcount"] for q in queries[label]),
                first_explain=[p["explain"] for p in runs[0]])
        times = {label: [] for label in labels}
        rng = random.Random(34391)
        for _ in range(args.warm_pairs):
            for label in pair_order(rng):
                times[label].append(timed(db, ids, label, reference))
        workload["warm_attach_card"] = summarize_samples(times)
        print(name, "roots", len(ids), "pages", len(old_pages),
              "rows", old_events, "->", new_events,
              "blocks", workload["native_sql"]["parent"]["shared_blocks"][-1], "->",
              workload["native_sql"]["candidate"]["shared_blocks"][-1],
              "warm median ms", {k: v["median_ms"] for k,v in workload["warm_attach_card"].items()},
              flush=True)
        return reference, workload

    with psycopg.connect(dsn, autocommit=True) as control:
        control.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema)))
        try:
            with db_transaction(write=True) as db:
                seed(db)
                result["postgresql"] = db.execute("SHOW server_version").fetchone()[0]
            references = {}
            # Same immutable snapshot for both versions and all warm samples.
            with db_transaction() as db:
                for name, ids in groups.items():
                    references[name], result["workloads"][name] = compare_warm(db, name, ids)
            # Fresh independent connections/read snapshots; connection and
            # transaction startup excluded. PostgreSQL shared cache is not flushed.
            for name, ids in groups.items():
                times = {label: [] for label in labels}
                rng = random.Random(6512)
                for _ in range(args.fresh_pairs):
                    for label in pair_order(rng):
                        with db_transaction() as db:
                            times[label].append(timed(db, ids, label, references[name]))
                result["workloads"][name]["fresh_attach_card"] = summarize_samples(times)
                print(name, "fresh median ms", {k: statistics.median(v) for k,v in times.items()}, flush=True)
        finally:
            control.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema)))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print("PASS", sum(v["roots"] for v in result["workloads"].values()), "full cards;",
          sum(v["pages"] for v in result["workloads"].values()), "lane page slices;",
          "report SHA256", hashlib.sha256(args.output.read_bytes()).hexdigest(), flush=True)


if __name__ == "__main__":
    main()
