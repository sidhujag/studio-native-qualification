"""Synthetic exact-runtime diagnostic for unified literal-memory relevance."""
from studio import agent_messages, agent_observation_turn as attention, agent_recall
from tests.test_reference_events import LocalObservations

class LiteralUnified(LocalObservations):
    def test_history_explicit_identifiers(self):
        key=self.agent.remember("IT budget.")
        dm=self.dm("IT support budget.")
        http=self.dm("HTTP transport guidance.")
        unrelated=self.dm("Unrelated recent garden update.")
        self.assertEqual(agent_messages.catch_up(self.agent,self.team.exchange),"caught_up")
        self.assertEqual([row["id"] for row in self.agent.recall("IT")],[key])
        with self.agent.store() as db:
            by_event={x["source_id"]:x["id"] for x in attention.observations(db,self.agent,["studio_chat"])}
            self.assertIn(dm,by_event)
            self.assertIn(http,by_event)
            self.assertIn(unrelated,by_event)
            it=self.agent.history("IT")["personal"]["items"]
            h=self.agent.history("HTTP")["personal"]["items"]
            result=agent_recall.model_page(db,self.agent,dict(query="IT",cursor="",open=[]))
            print("LITERAL_HISTORY", {"it":[x["id"] for x in it],"http":[x["id"] for x in h],"model":[x["id"] for x in result["items"]]}, flush=True)
            self.assertCountEqual([x["id"] for x in it],[key,by_event[dm]])
            self.assertEqual([x["id"] for x in h],[by_event[http]])
            self.assertCountEqual([x["id"] for x in result["items"]],[key,by_event[dm]])
            self.assertEqual(self.agent.history("the")["personal"]["items"],[])
    def test_observation_explicit_query_does_not_become_recent(self):
        dm=self.dm("IT support budget.")
        http=self.dm("HTTP transport guidance.")
        recent=self.dm("Unrelated recent garden update.")
        self.assertEqual(agent_messages.catch_up(self.agent,self.team.exchange),"caught_up")
        with self.agent.store() as db:
            get=lambda query:[x["source_id"] for x in attention.observations(db,self.agent,["studio_chat"],query)]
            results={q:get(q) for q in ("IT","HTTP","the","")}
            print("LITERAL_OBSERVATION",results,flush=True)
            self.assertEqual(results["IT"],[dm])
            self.assertEqual(results["HTTP"],[http])
            self.assertEqual(results["the"],[])
            self.assertCountEqual(results[""],[dm,http,recent])
