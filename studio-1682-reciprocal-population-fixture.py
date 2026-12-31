

class ReciprocalDirectoryPopulation(ContactProjectionScale):
    # Only the one extra method is selected by the qualification manifest.
    def test_exact_reciprocal_population(self):
        from studio import org_agent_relay
        from json import dumps
        keys=tuple("relay-fixture-%04d"%i for i in range(1000))
        identities={key:("a%031x"%i) for i,key in enumerate(keys)}
        with org_store.database(self.path,write=True) as db:
            db.executemany("""INSERT INTO org_members(id,parent_id,sector,rank,name,role,region,personality,interests,created_at)
                VALUES(%s,%s,'engineering',%s,%s,%s,'Global','','',%s)""",
                ((key,"engineering" if i<8 else keys[(i-8)//8],
                  "manager" if i*8+8<len(keys) else "staff","Relay fixture %04d"%i,"Reviewer %04d"%i,NOW-100) for i,key in enumerate(keys)))
            db.executemany("INSERT INTO org_portable_access VALUES(%s,%s,1,%s,%s)",
                ((key,identities[key],dumps(["relay"]),NOW+1000) for key in keys))
            db.executemany("INSERT INTO org_portable_peers VALUES('engineering',%s)",((key,) for key in keys))
            db.executemany("INSERT INTO org_portable_peers VALUES(%s,'engineering')",((key,) for key in keys))
        expected={}
        for peer,(studio,agent) in self.peer_studios.items():
            binding=studio.session(agent.identity)
            with org_store.database(self.path) as db:
                role=db.execute("SELECT role FROM org_members WHERE id=%s",(peer,)).fetchone()[0]
            expected[peer]=(org_agent_relay._stamp(peer,binding.identity,binding.revision),role)
        expected.update({key:(org_agent_relay._stamp(key,identities[key],1),"Reviewer %04d"%i)
                         for i,key in enumerate(keys)})
        def measured(label):
            binding=self.manager_studio.session(self.manager.identity)
            from contextlib import contextmanager
            from time import perf_counter_ns
            original=self.manager_studio._db
            queries=[]
            @contextmanager
            def observed(write=False):
                self.assertFalse(write)
                with original(write=write) as db:
                    execute=db.execute
                    def read(sql,params=None):
                        queries.append(str(sql))
                        return execute(sql,params)
                    with patch.object(db,"execute",side_effect=read):
                        yield db
            start=perf_counter_ns()
            with patch.object(self.manager_studio,"_db",side_effect=observed):
                peers,directory=self._actual_read(self.manager_studio,self.manager)
            elapsed=(perf_counter_ns()-start)/1e6
            from tests.native_signed_checks import assert_read_only
            assert_read_only(queries)
            self.assertEqual(tuple(directory),tuple(sorted(expected)))
            self.assertEqual(directory,expected)
            self.assertEqual(peers,tuple((key,expected[key][0]) for key in sorted(expected)))
            self.assertEqual(binding.peers,peers)
            print("RECIPROCAL_POPULATION",label,len(directory),len(queries),round(elapsed,3),flush=True)
            self.assertEqual(len(queries),6)
        self.assertEqual(len(expected),1003);measured("initial")
        with org_store.database(self.path,write=True) as db:
            db.execute("UPDATE org_portable_access SET expires=%s WHERE actor=%s",(NOW,keys[-4]))
            db.execute("UPDATE org_portable_access SET kinds='[\"read\"]',revision=2 WHERE actor=%s",(keys[-3],))
            db.execute("DELETE FROM org_portable_peers WHERE actor=%s AND peer='engineering'",(keys[-2],))
            db.execute("UPDATE org_members SET active=0,retired_at=%s WHERE id=%s",(NOW,keys[-1]))
        for key in keys[-4:]:expected.pop(key)
        self.assertEqual(len(expected),999);measured("withdrawn")
        with org_store.database(self.path,write=True) as db:
            db.execute("UPDATE org_portable_access SET expires=%s,revision=2 WHERE actor=%s",(NOW+1000,keys[-4]))
        expected[keys[-4]]=(org_agent_relay._stamp(keys[-4],identities[keys[-4]],2),"Reviewer 0996")
        self.assertEqual(len(expected),1000);measured("regranted")
