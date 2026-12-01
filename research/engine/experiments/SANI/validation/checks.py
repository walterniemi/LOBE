"""Independent, bounded correctness screens. No engines or training."""
from collections import Counter
from dataclasses import replace
from fractions import Fraction
from itertools import combinations
from random import Random
import unittest

from drafts.isa001 import ISA, Delta
from drafts.isa_quantization import Precision, export, gauge_balance, certified_order
from drafts.fixedpoint import checked, round_div_even, LinearQ
from drafts.evidence import Identity, CPInterval, check_splits, require_development
from drafts.acquisition import Action, Target, Result, plan, reconcile, audit_qualification_rate
from drafts.voc001 import Outcome, summarize
from drafts.voc_policy import Policy, FEATURE_NAMES, pilot_context
from drafts.risk001 import Grade, label_decision
from drafts.nx_controller import Config, Controller, Candidate, Decision, fingerprint


def embeddings(n, r, seed=20261201):
    rng = Random(seed)
    return tuple(tuple(rng.randint(-7, 7) for _ in range(r)) for _ in range(n))


def identity(i, lineage=None, split="development"):
    return Identity(str(i), str(i if lineage is None else lineage), split,
                    "a"*64, "b"*64, "c"*64, "d"*64)


def pair_score(phi, weights, ids):
    return sum(weights[k]*phi[a][k]*phi[b][k]
               for a,b in combinations(ids,2) for k in range(len(weights)))


class ISAChecks(unittest.TestCase):
    def test_random_multisets_and_rollback(self):
        rng=Random(20261201)
        for rank in (8,16,32):
            phi=embeddings(64,rank)
            w=tuple(rng.randint(-9,9) for _ in range(rank))
            model=ISA(phi,w)
            state=model.state()
            ids=()
            history=[]
            for i in range(120):
                nxt=tuple(rng.randrange(64) for _ in range(rng.randrange(33)))
                before=state.snapshot()
                delta=Delta.between(ids,nxt)
                inv=state.apply(delta)
                expect=pair_score(phi,w,nxt)
                self.assertEqual(state.score(),expect,(rank,i))
                self.assertEqual(model.dual(nxt),expect)
                self.assertEqual(state.active,Counter(nxt))
                self.assertEqual(state.z,[sum(phi[j][k] for j in nxt) for k in range(rank)])
                self.assertEqual(state.D,sum(w[k]*phi[j][k]**2 for j in nxt for k in range(rank)))
                history.append((inv,before))
                ids=nxt
            for inv,before in reversed(history):
                state.apply(inv)
                self.assertEqual(state.snapshot(),before)

    def test_signed_extremes_and_widths(self):
        for w in (-32768,32767):
            for value in (-128,127):
                m=ISA(((value,)*32,),(w,)*32)
                for n in (0,1,2,31,32):
                    s=m.state((0,)*n)
                    self.assertEqual(s.score(),32*w*value*value*n*(n-1)//2)
                    self.assertLessEqual(abs(s.score()),m.bounds()["final_score"])
                    self.assertLessEqual(abs(s.D),m.bounds()["scalar_correction"])
                    self.assertLessEqual(max(map(abs,s.z)),m.bounds()["projection"])

    def test_invalid_delta_is_atomic(self):
        m=ISA(((2,-3),(4,5)),(1,-2),max_active=2)
        s=m.state((0,1))
        for delta in (Delta((0,0),()),Delta((),(1,)),Delta((0,),(2,))):
            before=s.snapshot()
            with self.assertRaises(ValueError):
                s.apply(delta)
            self.assertEqual(before,s.snapshot())


class QuantizationChecks(unittest.TestCase):
    def test_nearest_even_and_range(self):
        for n in range(-99,100):
            for d in range(1,12):
                self.assertEqual(round_div_even(n,d),round(Fraction(n,d)))
        for n in (-128,127):
            self.assertEqual(checked(n,8),n)
        for n in (-129,128):
            with self.assertRaises(OverflowError):
                checked(n,8)

    def test_gauge_error_and_rank_certificates(self):
        rng=Random(1948)
        phi=tuple(tuple(Fraction(x,13) for x in row) for row in embeddings(24,8))
        w=tuple(Fraction(rng.randint(-8,8),11) for _ in range(8))
        balanced,bw=gauge_balance(phi,w,(-1,0,1,0,-1,1,0,0))
        precision=Precision(32,64,output_scale=16)
        models=(export(phi,w,precision),export(balanced,bw,precision))
        global_bounds=[m.global_error_bound() for m in models]
        previous=()
        for _ in range(100):
            ids=tuple(rng.randrange(24) for _ in range(rng.randrange(17)))
            ref=pair_score(phi,w,ids)
            self.assertEqual(ref,pair_score(balanced,bw,ids))
            for m,global_bound in zip(models,global_bounds):
                self.assertTrue(m.width_report()["safe"])
                err=abs(m.decoded(ids)-ref)
                self.assertLessEqual(err,m.position_error_bound(ids))
                self.assertLessEqual(err,global_bound)
                self.assertEqual(m.native_output(ids),round(m.decoded(ids)*precision.output_scale))
                for rounding in (True,False):
                    cert=certified_order(m,ids,previous,include_output_rounding=rounding)
                    if cert["direction"] is not None:
                        gap=ref-pair_score(phi,w,previous)
                        self.assertGreater(cert["direction"]*gap,0)
            previous=ids

    def test_unsafe_export_refuses(self):
        with self.assertRaises(OverflowError):
            export(((1,),),(1,),Precision(64,1,projection_bits=8))
        with self.assertRaises(OverflowError):
            export(((2,),),(1,),Precision(128,1))


class GeometryPolicyChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import chess
        from drafts.geo001 import BoardISA, piece_features, state_key
        from drafts.isa_geometry import GeometryISA, BoardGeometryISA, attack_edges
        from drafts.pol_shared import RootProjection, ordered_candidates
        cls.chess=chess
        cls.BoardISA=BoardISA
        cls.BoardGeometryISA=BoardGeometryISA
        cls.RootProjection=RootProjection
        cls.piece_features=staticmethod(piece_features)
        cls.state_key=staticmethod(state_key)
        cls.attack_edges=staticmethod(attack_edges)
        cls.ordered=staticmethod(ordered_candidates)
        cls.phi=embeddings(768,4)
        cls.weights=(3,-2,1,-4)
        cls.isa=ISA(cls.phi,cls.weights)
        cls.geo=GeometryISA(cls.phi,(1,-2,3,4),(-2,1,4,-3),(4,-1,2,-2))

    def explicit_geometry(self,board):
        # Independent target-wise attackers query, not the production edge extractor.
        chess=self.chess
        value=0
        for t in chess.SQUARES:
            entries=[]
            for color in (chess.BLACK,chess.WHITE):
                for src in board.attackers(color,t):
                    piece=board.piece_at(src)
                    i=(int(color)*6+piece.piece_type-1)*64+src
                    entries.append((color,i))
            for (a,i),(b,j) in combinations(entries,2):
                w=(self.geo.white_weights if a else self.geo.black_weights) if a==b else self.geo.contest_weights
                value+=sum(w[k]*self.phi[i][k]*self.phi[j][k] for k in range(4))
        return value

    def check_move(self,b,m,base,geo):
        chess=self.chess
        self.assertTrue(b.is_legal(m))
        key=self.state_key(b)
        root_snapshot=base.state.snapshot()
        geo_snapshot=geo.state.snapshot()
        projection=self.RootProjection(b,base.state)
        self.assertTrue(projection.verify_candidate(m),m.uci())
        c=projection.candidate(m)
        self.assertEqual(c.uci,m.uci())
        self.assertEqual(len(c.values),24)
        self.assertEqual(base.state.snapshot(),root_snapshot)
        expected=b.copy(stack=True)
        expected.push(m)
        self.assertEqual(base.push(m),pair_score(self.phi,self.weights,self.piece_features(expected)))
        self.assertEqual(geo.push(m)["score"],self.explicit_geometry(expected))
        self.assertEqual(self.state_key(base.board),self.state_key(expected))
        self.assertEqual(self.state_key(geo.board),self.state_key(expected))
        self.assertTrue(base.verify())
        self.assertTrue(geo.verify())
        self.assertEqual(geo.pop(),geo_snapshot[-1])
        base.pop()
        self.assertEqual(base.state.snapshot(),root_snapshot)
        self.assertEqual(geo.state.snapshot(),geo_snapshot)
        self.assertEqual(self.state_key(base.board),key)
        self.assertEqual(self.state_key(geo.board),key)

    def test_special_moves(self):
        chess=self.chess
        fixtures=[
            ("r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1",("e1g1","e1c1")),
            ("r3k2r/8/8/8/8/8/8/R3K2R b KQkq - 0 1",("e8g8","e8c8")),
            ("4k3/8/8/3pP3/8/8/8/4K3 w - d6 0 1",("e5d6",)),
            ("4k3/8/8/8/3Pp3/8/8/4K3 b - d3 0 1",("e4d3",)),
            ("1r2k3/P7/8/8/8/8/8/4K3 w - - 0 1",tuple("a7"+sq+p for sq in ("a8","b8") for p in "qrbn")),
            ("4k3/8/8/8/8/8/p7/1R2K3 b - - 0 1",tuple("a2"+sq+p for sq in ("a1","b1") for p in "qrbn")),
            ("4r1k1/8/8/8/8/8/4R3/4K3 w - - 0 1",("e2e8",)),
            ("4r1k1/8/8/8/8/8/8/4K3 w - - 0 1",("e1d1",)),
        ]
        for fen,moves in fixtures:
            b=chess.Board(fen)
            self.assertTrue(b.is_valid(),fen)
            base=self.BoardISA(b,self.isa)
            geo=self.BoardGeometryISA(b,self.geo)
            for uci in moves:
                with self.subTest(fen=fen,move=uci):
                    self.check_move(b,b.parse_uci(uci),base,geo)
        # A pinned en-passant capture opens the rook file: must be rejected.
        b=chess.Board("k3r3/8/8/3pP3/8/8/8/4K3 w - d6 0 1")
        m=chess.Move.from_uci("e5d6")
        self.assertFalse(b.is_legal(m))
        for obj in (self.BoardISA(b,self.isa),self.BoardGeometryISA(b,self.geo)):
            before=obj.state.snapshot()
            with self.assertRaises(ValueError):
                obj.push(m)
            self.assertEqual(obj.state.snapshot(),before)

    def test_history_and_multilevel_rollback(self):
        rng=Random(762)
        for _ in range(3):
            b=self.chess.Board()
            base=self.BoardISA(b,self.isa)
            geo=self.BoardGeometryISA(b,self.geo)
            history=[]
            for ply in range(32):
                if b.is_game_over():
                    break
                m=rng.choice(sorted(b.legal_moves,key=lambda v:v.uci()))
                history.append((self.state_key(b),base.state.snapshot(),geo.state.snapshot()))
                self.assertTrue(self.RootProjection(b,base.state).verify_candidate(m))
                b.push(m)
                base.push(m)
                geo.push(m)
                self.assertEqual(self.state_key(base.board),self.state_key(b))
                self.assertEqual(self.state_key(geo.board),self.state_key(b))
                self.assertEqual(geo.state.total,self.explicit_geometry(b))
                self.assertTrue(base.verify())
                self.assertTrue(geo.verify())
            for key,s1,s2 in reversed(history):
                b.pop()
                base.pop()
                geo.pop()
                self.assertEqual(self.state_key(b),key)
                self.assertEqual(self.state_key(base.board),key)
                self.assertEqual(self.state_key(geo.board),key)
                self.assertEqual(base.state.snapshot(),s1)
                self.assertEqual(geo.state.snapshot(),s2)

    def test_stage_ordering_and_zero_residual(self):
        b=self.chess.Board()
        p=self.RootProjection(b,self.isa.state(self.piece_features(b)))
        moves=list(b.legal_moves)[:4]
        rows=p.candidates(moves)
        ids=[r.uci for r in rows]
        baseline=dict(zip(ids,(0,3,2,1)))
        stages=dict(zip(ids,(0,1,1,1)))
        class Model:
            def residual(self,c):
                return 1000 if c.uci==ids[3] else -1000
        zero=self.ordered(Model(),rows,baseline,residual_cap=0,stages=stages)
        self.assertEqual([v[0] for v in zero],ids)
        changed=self.ordered(Model(),rows,baseline,residual_cap=10,stages=stages)
        self.assertEqual([v[0] for v in changed],[ids[0],ids[3],ids[1],ids[2]])
        self.assertEqual(set(v[0] for v in changed),set(ids))


class AcquisitionVOCChecks(unittest.TestCase):
    def test_interval_and_split(self):
        a=CPInterval.from_report(-306,lower=True,root_aligned=True)
        b=CPInterval.from_report(-365,root_aligned=True)
        self.assertEqual(a.preference(b),1)
        self.assertEqual(b.negate().preference(a.negate()),1)
        self.assertIsNone(CPInterval.from_report(0,mate=1,root_aligned=True))
        self.assertIsNone(CPInterval.from_report(0,lower=True,upper=True,root_aligned=True))
        with self.assertRaises(ValueError):
            CPInterval.from_report(0)
        with self.assertRaises(ValueError):
            check_splits([identity(1,"g"),identity(2,"g","holdout")])
        with self.assertRaises(ValueError):
            require_development(iter([identity(1,split="holdout")]))

    def test_randomized_budget_and_actual_cost(self):
        actions=(Action("50k","search",50000,2),Action("200k","search",200000,3))
        targets=[Target(identity(i,i//2),str(i),"cp",False,actions) for i in range(20)]
        kw=dict(budget=700000,price=0.000005,utility_kind="qualified_proxy",
                lineage_cap=1,audit_action="50k",audit_budget=150000,audit_lineages=3,seed=42)
        p=plan(targets,**kw)
        self.assertEqual(p,plan(reversed(targets),**kw))
        self.assertLessEqual(p.reserved_nodes,p.budget)
        self.assertEqual(p.reserved_nodes,sum(s.action.node_cap for s in p.selections))
        self.assertEqual(len({s.target_key for s in p.selections}),len(p.selections))
        self.assertEqual(len({s.identity.lineage for s in p.selections}),len(p.selections))
        audit=[s for s in p.selections if s.source=="random_audit"]
        self.assertEqual(len(audit),3)
        self.assertEqual(p.audit_nodes,150000)
        for s in audit:
            self.assertAlmostEqual(s.audit_inclusion_probability,3/10/2)
        results=[Result(s.target_key,s.action.name,s.action.node_cap,"qualified") for s in p.selections]
        self.assertEqual(audit_qualification_rate(p,results),1)
        self.assertIsNone(audit_qualification_rate(p,[]))
        self.assertEqual(reconcile(p,[])["pending_node_caps"],p.reserved_nodes)
        full=reconcile(p,results)
        self.assertEqual(full["actual_nodes"],p.reserved_nodes)
        self.assertEqual(full["pending"],0)
        overshoot=replace(results[0],actual_nodes=p.budget+1)
        self.assertTrue(reconcile(p,[overshoot])["budget_exceeded"])
        with self.assertRaises(ValueError):
            reconcile(p,[results[0],results[0]])
        with self.assertRaises(ValueError):
            plan(targets+[targets[0]],**kw)
        with self.assertRaises(ValueError):
            Target(identity("bad"),"bad","cp",False,(Action("accept","accept",0,1),))

    def test_voc_signed_and_unresolved(self):
        def row(i,a,b,*,same=False,nodes=100000,boundary=False):
            return Outcome(identity(i),"a","a" if same else "b",a,b,100000,nodes,
                           .1,.1,100000,"root_cp",boundary)
        rows=[row(1,0,100),row(2,0,-40),row(3,None,None,same=True),
              row(4,0,None),row(5,0,80,nodes=120000),row(6,0,200,boundary=True)]
        r=summarize(rows)
        self.assertEqual((r["beneficial"],r["harmful"],r["unchanged"]),(1,1,1))
        self.assertEqual((r["qualified"],r["unresolved"],r["unmatched"],r["boundary_errors"]),(3,2,1,1))
        self.assertAlmostEqual(r["mean_gain"],20)
        self.assertEqual(label_decision("a",[Grade("a",(0,0,0)),Grade("b",(40,50,60))],
                         ("a","b"),threshold_cp=25,candidate_set_verified=True).event,1)
        self.assertIsNone(label_decision("a",[Grade("a",(0,0,0))],("a","b"),
                          threshold_cp=25,candidate_set_verified=True).event)

    def test_pilot_no_future_events(self):
        p=pilot()
        self.assertTrue(pilot_context(p).eligible)
        p["uci_lines"].append(dict(nodes=25001,pv=["a"],cp=99))
        with self.assertRaises(ValueError):
            pilot_context(p)


def pilot(nodes=25000):
    return dict(nodes=nodes,move="b",depth=16,cp=20,score_reported=True,
                uci_lines=[dict(nodes=1000,pv=["a"],cp=10),dict(nodes=20000,pv=["b"],cp=20)])


class NXChecks(unittest.TestCase):
    def test_default_and_exact_delegation(self):
        c=Controller()
        self.assertEqual(c.allocate(pilot(),legal_moves=["a","b"]).action,"delegate_exact")
        d=c.allocate(pilot(),legal_moves=["a","b"],exact_boundary=False)
        self.assertEqual(d.action,"restart")
        self.assertEqual(d.search_caps,(75000,))
        self.assertEqual(c.allocate(pilot(100000),legal_moves=["a","b"],exact_boundary=False).action,"stop")
        rows=[Candidate("a",0,0),Candidate("b",1,3),Candidate("c",1,9)]
        self.assertEqual(c.order(rows,exact_boundary=False)["moves"],("a","c","b"))

    def test_frozen_voc_and_actual_budget(self):
        v=Policy(LinearQ((0,)*len(FEATURE_NAMES),10,1,1,1),0,"root_cp")
        with self.assertRaises(ValueError):
            Controller(Config(enable_voc=True,voc_sha256="0"*64),voc=v)
        c=Controller(Config(enable_voc=True,voc_sha256=fingerprint(v)),voc=v)
        d=c.allocate(pilot(),legal_moves=["a","b"],exact_boundary=False)
        self.assertEqual((d.action,d.search_caps,d.candidates),("verify_two",(37500,37500),("b","a")))
        d=c.allocate(pilot(25001),legal_moves=["a","b"],exact_boundary=False)
        self.assertEqual(d.action,"restart")
        self.assertEqual(d.planned_nodes,74999)
        self.assertEqual(c.allocate(pilot(),legal_moves=["a","b"],exact_boundary=False,
                                   extra_nodes_spent=1000).action,"restart")
        p=pilot()
        p["uci_lines"][0]["pv"]=["illegal"]
        self.assertEqual(c.allocate(p,legal_moves=["a","b"],exact_boundary=False).action,"restart")
        p=pilot()
        p["mate"]=2
        self.assertEqual(c.allocate(p,legal_moves=["a","b"],exact_boundary=False).action,"delegate_exact")
        with self.assertRaises(ValueError):
            Decision("verify_two","bad",25000,75000,(40000,40000),("a","b"))

    def test_pol_stage_fallback(self):
        pol=LinearQ((1,)+(0,)*11,0,1,1,1,feature_bits=8)
        c=Controller(Config(enable_pol=True,pol_residual_cap=5,pol_sha256=fingerprint(pol)),pol=pol)
        rows=[Candidate("a",0,0,(0,)*12),Candidate("b",1,0,(10,)+(0,)*11),
              Candidate("c",1,2,(0,)*12)]
        self.assertEqual(c.order(rows)["moves"],("a","c","b"))
        self.assertEqual(c.order(rows,exact_boundary=False)["moves"],("a","b","c"))
        bad=[rows[0],replace(rows[1],features=(128,)+(0,)*11),rows[2]]
        r=c.order(bad,exact_boundary=False)
        self.assertEqual(r["moves"],("a","c","b"))
        self.assertEqual(r["fallback_stages"],(1,))


SUITES={"ISA":ISAChecks,"QUANT":QuantizationChecks,"GEO_POL":GeometryPolicyChecks,
        "ACQ_VOC":AcquisitionVOCChecks,"NX":NXChecks}
