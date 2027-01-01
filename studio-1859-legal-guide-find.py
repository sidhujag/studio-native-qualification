

class QualificationBlankGuide(Search):
    def test_legal_authored_blank_guide_find_and_exact_detail(self):
        from studio import org_guides, org_library_view
        from tests.independent_fixtures import CARD
        titles=("\u2800","\u200b","\u115f","\u1160","Guide")
        expected={}
        with self.p.db() as db:
            who=store.member(db,"coordinator")
            for title in titles:
                fields=dict(CARD,title=title,id=0,revision=0,source_note=0,
                    action="share_studio",summary="Orchard packaging review.",example="Check both sizes.")
                self.assertIn("Shared",org_guides.apply(db,who,{},dict(guide=fields),self.p.now))
                row=db.execute("SELECT id,revision,title FROM org_guides WHERE author=%s AND title=%s",("coordinator",title)).fetchone()
                self.assertIsNotNone(row)
                self.assertEqual(row["title"],title)
                expected[f"guide:{row['id']}:{row['revision']}"]=title
        for agent in (False,True):
            rows=self.search("Orchard packaging",agent=agent,kinds=["guide"])["items"]
            actual={row["reference"]:row["title"] for row in rows}
            self.assertEqual(actual,expected)
            for row in rows:
                self.assertEqual(self.search(row["reference"],agent=agent,kinds=["guide"])["items"],[row])
        with self.p.db() as db:
            for key,title in expected.items():
                item=org_library_view.page(db,self.p.now,item=key)["item"]
                self.assertEqual((item["key"],item["kind"],item["title"]),(key,"guide",title))
        print("LEGAL_GUIDE_FIND",repr(expected),flush=True)
