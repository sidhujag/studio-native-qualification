"""Scratch instrumentation for the unchanged original exact task-history physical-bound tests.
Place outside the product checkout; run under the exact source checkout's fixture env:
PYTHONPATH=. python /tmp/studio-history-order-trace.py
Do not modify original tests or thresholds. The original exit status is retained.
"""
import itertools
import json
import unittest
from contextlib import contextmanager
from unittest.mock import patch

from tests import test_peer_task_history_order as original
from tests.native_pg_metrics import is_pure_read, plan_blocks

measure_original = original.measure_reads
sequence = itertools.count(1)
captured = []
keys = ("Node Type", "Relation Name", "Schema", "Alias", "Index Name",
        "Index Cond", "Filter", "Recheck Cond", "Actual Rows", "Actual Loops",
        "Rows Removed by Filter", "Rows Removed by Index Recheck", "Shared Hit Blocks",
        "Shared Read Blocks", "Shared Dirtied Blocks", "Shared Written Blocks",
        "Local Hit Blocks", "Local Read Blocks", "Temp Read Blocks", "Temp Written Blocks",
        "Sort Method", "Sort Space Used", "Sort Space Type", "Hash Batches",
        "Peak Memory Usage", "Heap Fetches", "Actual Startup Time", "Actual Total Time")

def nodes(plan):
    summary = {k: plan[k] for k in keys if k in plan}
    if plan.get("Plans"):
        summary["Plans"] = [nodes(p) for p in plan["Plans"]]
    return summary

@contextmanager
def observed():
    seq = next(sequence)
    work = None
    try:
        with measure_original() as work:
            yield work
    finally:
        if work is not None:
            captured.append((seq,work))

def emit():
    for seq,work in captured:
        qs = [q for q in work.statements if is_pure_read(q)]
        assert len(qs)==len(work.plans)
        print("TASK_HISTORY_READ", json.dumps({
                "sequence":seq, "blocks":work.blocks, "queries":len(qs),
                "plans":len(work.plans),
                "statements":[{"i":i,"sql":" ".join(q.split()),
                    "blocks":plan_blocks(p),"plan":nodes(p)}
                    for i,(q,p) in enumerate(zip(qs,work.plans))]}, separators=(",",":")), flush=True)

with patch.object(original, "measure_reads", observed):
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(original.TaskHistoryOrder)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
emit()
raise SystemExit(0 if result.wasSuccessful() else 1)
