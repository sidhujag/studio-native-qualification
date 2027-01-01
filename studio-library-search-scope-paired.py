"""Actual signed Knowledge reads share one current source and usage snapshot."""
import json
import os
from unittest.mock import patch

from studio import agent_apps, agent_peers, agent_wasm, app_knowledge
from studio import org_agent_library as library, org_peer_access as access, org_knowledge
from studio.agent_store import encode
from tests import peer_reviews
from tests.native_pg_metrics import measure_reads
from tests.test_agent_peer_tools import echo
from tests.test_app_knowledge_actions import KnowledgeActions
from tests.test_peer_records import need, recipe


class LibraryScope(KnowledgeActions):
    def roster(self,start,end):
        with self.p.db() as db:
            db.execute("""INSERT INTO org_members(id,parent_id,sector,rank,name,role,region,
                    personality,interests,active,created_at)
                SELECT 'reference-scale-'||i,'coordinator','studio','staff','Unrelated '||i,
                    'Unrelated','Global','','',1,1 FROM generate_series(%s::integer,%s::integer) i""",(start,end))
            db.execute("""INSERT INTO org_arrivals(batch,state,member,reference,invite_hash,expires,identity,public_key)
                SELECT %s,'placed','reference-scale-'||i,'reference-scale-'||i,'old',1,
                    'reference-scale-'||i,'key-'||i FROM generate_series(%s::integer,%s::integer) i""",
                (self.p.batch,start,end))
            db.execute("ANALYZE org_members,org_arrivals")

    def ledger(self):
        with self.p.db() as db:
            return [dict(row) for row in db.execute("""SELECT id,resource,purpose,summary,binding,supervisors,
                request,result_digest,operation FROM org_peer_use ORDER BY id""")]

    def sample(self,client,tool,queries,label):
        full=[]
        selections=[]
        reads=[]
        original_full=access._full_roster
        original_access=library._access
        original_search=app_knowledge._search
        def roster(*args,**kw):
            result=original_full(*args,**kw)
            full.append(len(result[0]))
            return result
        def access_read(*args,**kw):
            before=len(full)
            result=original_access(*args,**kw)
            reads.append(len(full)-before)
            return result
        def search(c,args):
            before=len(reads)
            result=original_search(c,args)
            selections.append(reads[before:])
            return result
        with patch.object(access,"_full_roster",side_effect=roster), patch.object(library,"_access",side_effect=access_read), \
                patch.object(app_knowledge,"_search",search),measure_reads() as work:
            results={query:client.call(self.profile,tool,dict(query=query),request_id=agent_apps.request_id(),
                                        source_check=True) for query in queries}
        metrics=dict(label=label,queries=len(work.statements),blocks=work.blocks,whole_reads=len(full),
                     whole_rows=sum(full),search_accesses=[len(s) for s in selections])
        print("LIBRARY_SCOPE_MEASURE",json.dumps(metrics),flush=True)
        expected=1 if os.environ["LIBRARY_SCOPE_LANE"]=="candidate" else 2
        self.assertEqual(selections,[[1]*expected for _ in queries])
        return results,metrics

    @staticmethod
    def content(result):
        # Request identity and its opaque source proof belong to this
        # particular invocation; all result content must be identical.
        return {q:{k:v for k,v in item.items() if k not in ("request_id","source_stamp")}
                for q,item in result.items()}

    def test_signed_library_exact_topic_notes_tool_guide_negative_and_current_receipts(self):
        note,=self.notes(1)
        self.notes(1,title="Orchard unpublished",shared=False)
        board=agent_peers.Client(self.f.agent,self.p.exchange)
        grant=board.sync()["grant"]
        parent=board.publish(need(),grant=grant,operation="scope-parent")["id"]
        method=dict(recipe(parent),title="Orchard")
        board.publish(method,grant=grant,operation="scope-method")
        sent=board.publish(dict(method,format="tool",artifact=echo()),grant=grant,operation="scope-tool")
        with self.p.db() as db, patch.object(agent_wasm,"run",self.runner):
            peer_reviews.review(db,self.p.now,sent["id"])
        owner=self.owner(self.owner_tools["search"],{"kind":"guide"})
        guide=owner["data"]["items"][0]["key"]
        client=agent_apps.Client(self.f.agent,self.p.exchange)
        tool=client.describe(self.profile,self.worker_tools["search"],source_check=True)
        self.assertTrue(tool["source_check"])
        topic="Orchard"
        exact_note=f"knowledge:{note}"
        exact_tool=f"tool:{sent['id']}"
        negative="zzxqnnonyx"
        queries=[topic,exact_note,exact_tool,guide,negative]
        before=self.ledger()
        sparse,small=self.sample(client,tool,queries,"sparse")
        self.assertNotIn("unpublished",encode(sparse))
        self.assertNotIn("(module",encode(sparse))
        self.assertEqual({a["group"] for a in sparse[topic]["actions"]},{"notes","contributions","tools"})
        self.assertEqual([r["key"] for r in sparse[exact_note]["data"]["notes"]],[exact_note])
        self.assertEqual([r["key"] for r in sparse[exact_tool]["data"]["tools"]],[exact_tool])
        self.assertEqual([r["key"] for r in sparse[guide]["data"]["guides"]],[guide])
        for g in ("notes","tools","contributions"):
            self.assertEqual(sparse[negative]["data"][g],[])
        ledger=self.ledger()
        added=[r for r in ledger if r["id"] not in {t["id"] for t in before}]
        self.assertTrue(added)
        self.assertEqual({r["resource"] for r in added},{"knowledge","tools"})
        for row in added:
            request=json.loads(row["request"])
            self.assertEqual(request["action"],"reference-search")
            self.assertEqual(set(request["data"]),{"selector","purpose"})
            self.assertNotIn(topic,row["request"])
        def recheck(items):
            for query,item in items.items():
                self.assertTrue(client.check_source(self.profile,item["request_id"],item["source_stamp"],query=query))
        recheck(sparse)
        self.assertEqual(self.ledger(),ledger)
        self.roster(1,1000)
        medium,mid=self.sample(client,tool,queries,"1000")
        self.assertEqual(self.content(medium),self.content(sparse))
        self.assertEqual(self.ledger(),ledger)
        self.roster(1001,4096)
        dense,large=self.sample(client,tool,queries,"4096")
        self.assertEqual(self.content(dense),self.content(sparse))
        self.assertEqual(self.ledger(),ledger)
        recheck(sparse)
        recheck(dense)
        item=dense[exact_tool]
        receipt=client.receipt(self.profile,item["request_id"])
        self.assertEqual(receipt,client.call(self.profile,tool,dict(query=exact_tool),request_id=item["request_id"],source_check=True))
        self.assertFalse({"data","actions"} & receipt.keys())
        self.assertEqual(self.ledger(),ledger)
        with self.p.db() as db:
            org_knowledge.withdraw(db,note,now=self.p.now)
        with self.assertRaises(ValueError):
            client.check_source(self.profile,dense[exact_note]["request_id"],dense[exact_note]["source_stamp"],query=exact_note)
        current=client.call(self.profile,tool,dict(query=exact_note),request_id=agent_apps.request_id(),source_check=True)
        self.assertEqual(current["data"]["notes"],[])
        self.p.share(False)
        with self.assertRaises(ValueError):
            client.check_source(self.profile,dense[exact_tool]["request_id"],dense[exact_tool]["source_stamp"],query=exact_tool)
        print("LIBRARY_SCOPE_PARITY",json.dumps(dict(blocks=[small["blocks"],mid["blocks"],large["blocks"]],
                    whole_rows=[small["whole_rows"],mid["whole_rows"],large["whole_rows"]],uses=len(added))),flush=True)
