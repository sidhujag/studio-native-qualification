
    def _captured_core_renderer(self, actor, query, context, *, route=ROUTE, actual_grant=None, rejected=False):
        """Actual bounded Conversation request on the existing private local grant."""
        from collections import deque
        from studio import agent_anam
        if actual_grant is None:
            grant=self._review_grant(actor,context=context)
            grant._cfg.live_route=route
        else:
            grant=actual_grant
        captured=[]
        class Stream:
            async def __aenter__(self): return self
            async def __aexit__(self,*args): pass
            def __aiter__(self): return self
            async def __anext__(self):
                return SimpleNamespace(type="response.completed",response=SimpleNamespace(id="fixture",usage=None))
        async def create(**kwargs):
            captured.append(kwargs)
            return Stream()
        with actor.store() as db:
            opening=(grant.instructions if actual_grant is not None else agent_live._private(db)) if context=="private" else ""
        live=object.__new__(agent_anam.Conversation)
        live.client=SimpleNamespace(responses=SimpleNamespace(create=create))
        live.config=dict(input=[],instructions="Identity\n"+opening,delegation=dict(responses=dict(model="synthetic",instructions="Guide")))
        live.history=deque(maxlen=96)
        live.turn=0;live.closing=False;live.speaker=None;live.image=None
        live.directed=False;live.runtime="fixture";live.private_tools=set()
        live.stream=live.heard=live.onset=live.continue_turn=live.reply=None
        live.calls={};live._enqueue=AsyncMock();live._history_cut=False;live._request=None
        live.question=query
        relay=agent_live_sdk._Relay(grant,live,None,set(),"fixture")
        live.private_input_context=relay.current_renderer_context
        if rejected:
            with self.assertRaisesRegex(ValueError,"Check the current call authority"):
                asyncio.run(live._reply(0))
            self.assertEqual(captured,[])
            return opening,None
        asyncio.run(live._reply(0))
        self.assertEqual(len(captured),1)
        return opening,captured[0]["instructions"]

    def test_private_renderer_query_ranked_core_extends_actual_opening(self):
        from studio import agent_memory
        from tests import test_agent_live
        from tests.borrowed_fixture import setup_fixture
        placed=setup_fixture(self,test_agent_live.Live())
        actor,route=placed.agent,test_agent_live.ROUTE
        long_marker="crimson-orbit-291"
        fifth_marker="violet-compass-741"
        first=actor.remember("Gamma anchor answer is "+long_marker+". "+("Ordinary neutral sentence about formatting. "*40))
        fillers=[actor.remember("Opening reference "+str(i)+" is independently established.") for i in range(3)]
        fifth=actor.remember("Orchard compass answer is "+fifth_marker+".")
        actor.memory(enabled=True,core=[first,*fillers,fifth])
        with actor.store() as db:
            opening=agent_live._private(db)
            self.assertNotIn(fifth_marker,opening)
            self.assertNotIn(long_marker,opening)
        for query,marker,key in (("Orchard compass",fifth_marker,fifth),("Gamma anchor",long_marker,first)):
            with self.subTest(query=query):
                with actor.store() as db:
                    context=agent_memory.conversation_query(db,query,self.now)
                    self.assertTrue(any(c["view"]["source_id"]==key and marker in c["view"]["thought"] for c in context.cards))
                calls=[]
                def complete(selected,prompt,**kw):
                    if kw.get("before_post"): kw["before_post"]()
                    calls.append((prompt,kw.get("instructions")))
                    return agent_models.NativeTurn("The separate result is ready."),(30,8)
                with patch.object(agent_models,"complete",side_effect=complete):
                    result=actor.run(goal=actor.goal(query),route=route)
                self.assertEqual(result["state"],"completed")
                self.assertEqual(len(calls),1)
                self.assertIn(marker,json.dumps(calls))
                _,meet=self._captured_core_renderer(actor,query,"meet",route=route)
                actual_opening,private=self._captured_core_renderer(actor,query,"private",route=route)
                self.assertEqual(actual_opening,opening)
                self.assertIn(marker,meet)
                print("CORE_QUERY_ROUTE_PARITY",json.dumps(dict(query=query,ordinary=True,meet=marker in meet,private=marker in private,opening=marker in opening)))
                self.assertIn(marker,private)
                # The exact unchanged short notes already present in the
                # opening do not need a second projection in this request.
                self.assertEqual(private.count("Opening reference 0 is independently established."),1)

    def test_private_renderer_current_key_retires_later_core_excerpt(self):
        actor=self.actor(ESCAPED,other_grant=True)
        with actor.store(write=True) as db:
            agent_inference.revoke(db,actor.actor,"anthropic:claude-sonnet-5-5")
        first=[actor.remember("Ordinary opening marker "+str(i)+".") for i in range(4)]
        sensitive=actor.remember("Protected orchid note "+ESCAPED)
        healthy=actor.remember("Independent healthy harbor note jade-602.")
        actor.memory(enabled=True,core=[*first,sensitive,healthy])
        opening,before=self._captured_core_renderer(actor,"Protected orchid note","private")
        self.assertFalse(client_json.contains_key(opening,[ESCAPED]))
        self.assertTrue(client_json.contains_key(before,[ESCAPED]))
        self._regrant(actor)
        _,after=self._captured_core_renderer(actor,"Protected orchid note","private")
        self.assertFalse(client_json.contains_key(after,[ESCAPED]))
        _,separate=self._captured_core_renderer(actor,"Independent healthy harbor","private")
        self.assertIn("jade-602",separate)
        self.assertFalse(client_json.contains_key(separate,[ESCAPED]))

    def test_actual_private_opening_pin_and_current_core_reselection(self):
        from tests import test_agent_live
        from tests.borrowed_fixture import setup_fixture
        placed=setup_fixture(self,test_agent_live.Live())
        actor=placed.agent
        first=[actor.remember("Opening stable record "+str(i)+".") for i in range(4)]
        old=actor.remember("Orchard review marker previous-842.")
        new=actor.remember("Orchard review marker current-953.")
        other=actor.remember("Changed opening record.")
        actor.memory(enabled=True,core=[*first,old])
        grant=placed.open()
        self.assertTrue(grant.current())
        opening=grant.instructions
        self.assertIn("Opening stable record 0.",opening)
        self.assertNotIn("previous-842",opening)
        held=agent_live_sdk._Relay(grant,None,None,set(),"fixture")
        initial,_,admit=held._renderer_context("Orchard review marker",set())
        self.assertIn("previous-842",initial)
        actor.memory(core=[*first,new])
        with actor.store() as db:
            self.assertEqual(agent_live._private(db),opening)
            self.assertTrue(grant.current(db))
        # An already qualified prior source cannot turn into the new
        # selection in the same outstanding renderer request.
        old_admitted,_=admit()
        self.assertNotIn("previous-842",old_admitted)
        self.assertNotIn("current-953",old_admitted)
        actual_opening,current=self._captured_core_renderer(actor,"Orchard review marker","private",actual_grant=grant)
        self.assertEqual(actual_opening,opening)
        self.assertIn("current-953",current)
        self.assertNotIn("previous-842",current)
        self.assertEqual(current.count("Opening stable record 0."),1)
        held=agent_live_sdk._Relay(grant,None,None,set(),"fixture")
        _,_,admit=held._renderer_context("Orchard review marker",set())
        actor.memory(core=[other,*first[1:],new])
        with actor.store() as db:
            self.assertNotEqual(agent_live._private(db),opening)
            self.assertFalse(grant.current(db))
        with self.assertRaisesRegex(ValueError,"Check the current call authority"):
            admit()
        self._captured_core_renderer(actor,"Orchard review marker","private",actual_grant=grant,rejected=True)
