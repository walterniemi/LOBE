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


# Strength-oriented extension: synthetic fixtures only. No fitting or engines.
from drafts.isa001 import exact_half
from drafts.nx_controller import replay_report
from drafts.voc_policy import fit_policy, replay_policy
from drafts.integration import factorial_contrast, pareto_front

DIAGNOSTICS = {}
SEEDS = {"isa":20261201,"quantization":1948,"geometry":762,
         "acquisition":42,"adversarial":271828}
FIXTURE_PLAN = {"isa_random_transitions":360,"isa_random_rollbacks":360,
                "quantization_random_positions":100,"standard_random_games":3,
                "standard_random_plies_per_game":32,"chess960_castles":5,
                "affine_vectors":128,"extra_ranking_pairs":128}
LIMITATIONS = [
    "All evidence identities, model hashes and labels used here are synthetic/caller-certified.",
    "No internal API can authenticate arbitrary caller-supplied corpus or referee claims.",
    "Chess legality and attack generation share python-chess; not a second legal move generator.",
    "A zero-residual offline ordering or restart equivalence is not native Stockfish search parity.",
    "No native widths, native timing, real training utility, Elo or mobile performance are established.",
    "Quantization certificates are sufficient only; inconclusive is not a reversal.",
    "NX replay requires caller verification of paired root, candidate pair, exact executed action and assets.",
    "POL fitting APIs require externally frozen development/holdout provenance; no fitting performed.",
    "Synthetic fixture timings are not native throughput measurements."
]


class StrengthISA(ISAChecks):
    def test_zero_and_extreme_cancellation(self):
        for phi,w in [
            (((0,0),(0,0)),(0,0)),
            (((127,-128),(-128,127)),(0,0)),
            (((-128,127),(127,-128)),(-32768,32767)),
        ]:
            m=ISA(phi,w)
            for ids in ((),(0,),(1,),(0,)*32,(1,)*32,(0,1)*16):
                s=m.state(ids)
                self.assertEqual(s.score(),pair_score(phi,w,ids))
                self.assertEqual(s.score(),m.dual(ids))
                self.assertLessEqual(abs(s.score()),m.bounds()["final_score"])
                self.assertTrue(s.verify())
        with self.assertRaises(ArithmeticError):
            exact_half(-3)
        self.assertEqual(exact_half(-4),-2)
        self.assertEqual(checked(-(1<<63),64),-(1<<63))
        with self.assertRaises(OverflowError):
            checked(1<<63,64)


class StrengthQuantization(QuantizationChecks):
    def test_affine_export_exact_dyadic(self):
        rng=Random(SEEDS["adversarial"])
        w=tuple(Fraction(i,16) for i in (-7,3,0,9,-4,1,12,-15))
        b=Fraction(-5,16)
        model=LinearQ.from_float(w,b,feature_scale=16,weight_scale=16,
                                 output_scale=16,feature_bits=16)
        max_error=Fraction(0)
        for _ in range(128):
            x=tuple(Fraction(rng.randint(-512,512),16) for _ in w)
            expected=round((b+sum(a*v for a,v in zip(w,x)))*16)
            observed=model.evaluate(model.encode(x))
            max_error=max(max_error,abs(Fraction(observed-expected,16)))
            self.assertEqual(observed,expected)
        DIAGNOSTICS["affine"]={"vectors":128,"max_error_output_units":str(max_error)}
        for bad in (float("inf"),float("nan")):
            with self.assertRaises(ValueError):
                model.encode((bad,)*len(w))
        with self.assertRaises(OverflowError):
            model.encode((4096,)*len(w))

    def test_quantized_ranking_diagnostics(self):
        rng=Random(SEEDS["adversarial"])
        phi=tuple(tuple(Fraction(rng.randint(-19,19),23) for _ in range(4))
                  for _ in range(12))
        w=(Fraction(3,7),Fraction(-2,9),Fraction(5,11),Fraction(-4,13))
        m=export(phi,w,Precision(8,16,output_scale=8),max_active=16)
        n=dict(pairs=0,reference_ties=0,quantized_ties=0,reversals=0,
               inconclusive=0,certified=0,certified_reversals=0,
               max_decoded_error=0.,max_rounded_error=0.)
        sign=lambda v:(v>0)-(v<0)
        for _ in range(128):
            a,b=(tuple(rng.randrange(12) for _ in range(rng.randrange(17)))
                 for _ in range(2))
            refs=[pair_score(phi,w,ids) for ids in (a,b)]
            decoded=[m.decoded(ids) for ids in (a,b)]
            rounded=[Fraction(m.native_output(ids),8) for ids in (a,b)]
            for ids,ref,q,out in zip((a,b),refs,decoded,rounded):
                n["max_decoded_error"]=max(n["max_decoded_error"],float(abs(ref-q)))
                n["max_rounded_error"]=max(n["max_rounded_error"],float(abs(ref-out)))
                self.assertLessEqual(abs(ref-q),m.position_error_bound(ids))
                self.assertLessEqual(abs(ref-out),m.position_error_bound(ids)+Fraction(1,16))
            true=sign(refs[0]-refs[1])
            quant=sign(rounded[0]-rounded[1])
            cert=certified_order(m,a,b)
            n["pairs"]+=1
            n["reference_ties"]+=int(true==0)
            n["quantized_ties"]+=int(quant==0)
            n["reversals"]+=int(true*quant<0)
            n["inconclusive"]+=int(cert["direction"] is None)
            n["certified"]+=int(cert["direction"] is not None)
            if cert["direction"] is not None:
                n["certified_reversals"]+=int(cert["direction"]!=true)
                self.assertEqual(cert["direction"],true)
        DIAGNOSTICS["ranking"]=n


class StrengthGeometry(GeometryPolicyChecks):
    def test_chess960_stationary_and_swap_castles(self):
        chess=self.chess
        fixtures=[
            ("4k3/8/8/8/8/8/8/6KR w H - 0 1","g1h1"),
            ("4k3/8/8/8/8/8/8/4KR2 w F - 0 1","e1f1"),
            ("4k3/8/8/8/8/8/8/5KR1 w G - 0 1","f1g1"),
            ("4k3/8/8/8/8/8/8/R1K5 w A - 0 1","c1a1"),
            ("4k3/8/8/8/8/8/8/3RK3 w D - 0 1","e1d1"),
        ]
        for fen,uci in fixtures:
            with self.subTest(fen=fen,uci=uci):
                b=chess.Board(fen,chess960=True)
                self.assertTrue(b.is_valid())
                m=b.parse_uci(uci)
                self.assertTrue(b.is_castling(m))
                short=b.is_kingside_castling(m)
                expected=b.copy(stack=True)
                expected.push(m)
                self.assertEqual(expected.king(chess.WHITE),chess.G1 if short else chess.C1)
                self.assertEqual(expected.piece_at(chess.F1 if short else chess.D1),
                                 chess.Piece(chess.ROOK,chess.WHITE))
                self.assertFalse(expected.has_castling_rights(chess.WHITE))
                base=self.BoardISA(b,self.isa)
                debug=self.BoardGeometryISA(b,self.geo,debug=True)
                normal=self.BoardGeometryISA(b,self.geo,debug=False)
                self.check_move(b,m,base,debug)
                s0=debug.state.snapshot()
                self.assertEqual(debug.push(m),normal.push(m))
                self.assertEqual(debug.state.snapshot(),normal.state.snapshot())
                self.assertEqual(self.state_key(debug.board),self.state_key(expected))
                debug.pop()
                normal.pop()
                self.assertEqual(debug.state.snapshot(),s0)
                self.assertEqual(debug.state.snapshot(),normal.state.snapshot())
                self.assertEqual(self.state_key(debug.board),self.state_key(b))

    def test_geometry_rejects_corruption_and_capacity(self):
        from drafts.isa_geometry import Edge, EdgeDelta
        # Abstract edge-domain fixtures; not claimed to be legal board graphs.
        model=replace(self.geo,max_attackers=1)
        e1,e2=Edge(0,3,0),Edge(1,3,1)
        state=model.state((e1,),debug=True)
        before=state.snapshot()
        for delta in (EdgeDelta(frozenset(),frozenset({e2})),
                      EdgeDelta(frozenset({e2}),frozenset()),
                      EdgeDelta(frozenset(),frozenset({e1}))):
            with self.assertRaises(ValueError):
                state.apply(delta)
            self.assertEqual(state.snapshot(),before)
        state.total+=1
        corrupted=state.snapshot()
        self.assertFalse(state.diagnostics()["matches"])
        with self.assertRaises(ArithmeticError):
            state.apply(EdgeDelta(frozenset(),frozenset()))
        self.assertEqual(state.snapshot(),corrupted)
        state.total-=1
        self.assertTrue(state.verify())
        state.z.pop()
        self.assertFalse(state.diagnostics()["matches"])
        raw=repr((state.edges,state.z,state.D,state.local,state.total))
        with self.assertRaises(ArithmeticError):
            state.apply(EdgeDelta(frozenset(),frozenset()))
        self.assertEqual(repr((state.edges,state.z,state.D,state.local,state.total)),raw)

    def test_explicit_tactical_history(self):
        b=self.chess.Board()
        base=self.BoardISA(b,self.isa)
        debug=self.BoardGeometryISA(b,self.geo,debug=True)
        normal=self.BoardGeometryISA(b,self.geo)
        history=[]
        # Legal opening with a capture and subsequent castling on both sides.
        for san in ("e4","e5","Nf3","Nc6","Bb5","a6","Bxc6","dxc6","O-O","Nf6","d3","Be7","Re1","O-O"):
            m=b.parse_san(san)
            history.append((self.state_key(b),base.state.snapshot(),debug.state.snapshot()))
            self.assertTrue(self.RootProjection(b,base.state).verify_candidate(m))
            b.push(m)
            base.push(m)
            self.assertEqual(debug.push(m),normal.push(m))
            self.assertEqual(debug.state.snapshot(),normal.state.snapshot())
            self.assertEqual(self.state_key(debug.board),self.state_key(b))
            self.assertEqual(self.state_key(base.board),self.state_key(b))
        for key,s1,s2 in reversed(history):
            b.pop(); base.pop(); debug.pop(); normal.pop()
            self.assertEqual(self.state_key(b),key)
            self.assertEqual(self.state_key(base.board),key)
            self.assertEqual(self.state_key(debug.board),key)
            self.assertEqual(base.state.snapshot(),s1)
            self.assertEqual(debug.state.snapshot(),s2)
            self.assertEqual(normal.state.snapshot(),s2)
        DIAGNOSTICS["explicit_tactical_plies"]=len(history)


class StrengthAcquisition(AcquisitionVOCChecks):
    def test_provisional_and_zero_budget(self):
        t=Target(identity(1),"t","cp",True,(Action("accept","accept",0,1),))
        p=plan([t],budget=0,price=0,utility_kind="qualified_proxy")
        self.assertEqual(p.reserved_nodes,0)
        self.assertEqual(len(p.selections),1)
        t=Target(identity(2),"t2","cp",False,(Action("50k","search",50000,1),))
        p=plan([t],budget=50000,price=0,utility_kind="qualified_proxy")
        for status in ("provisional","unresolved","boundary"):
            r=reconcile(p,[Result("t2","50k",50000,status)])
            self.assertEqual(r["by_source"]["greedy"]["qualified"],0)
            self.assertEqual(r["by_source"]["greedy"][status],1)
        r=reconcile(p,[Result("t2","50k",50001,"unresolved")])
        self.assertTrue(r["budget_exceeded"])
        self.assertEqual(r["by_source"]["greedy"]["cap_violations"],1)
        self.assertEqual(r["remaining_actual_budget"],-1)

    def test_fit_guard_and_frozen_replay_overlap(self):
        ctx=pilot_context(pilot())
        def outcome(i,lineage,split,a=0,b=10):
            return Outcome(identity(i,lineage,split),"a","b",a,b,100000,100000,.1,.1,100000,"root_cp")
        # Reject before fitting: intentionally no successful training invocation.
        with self.assertRaises(ValueError):
            fit_policy([ctx],[outcome("h","new","holdout")],threshold=0)
        v=Policy(LinearQ((0,)*len(FEATURE_NAMES),10,1,1,1),0,"root_cp",
                 ("train-root",),("train-lineage",))
        for row in (outcome("train-root","new","holdout"),
                    outcome("new","train-lineage","holdout")):
            with self.assertRaises(ValueError):
                replay_policy(v,[ctx],[row])
        rows=[outcome("h1","h1","holdout",0,100),
              outcome("h2","h2","holdout",0,-40),
              outcome("h3","h3","holdout",0,None),
              outcome("h4","h4","holdout",-1e308,1e308)]
        r=replay_policy(v,[ctx]*len(rows),rows)
        self.assertEqual((r["positive"],r["negative"],r["unresolved"],r["invalid_gain"]),(1,1,2,1))
        self.assertEqual(r["mean_signed_gain"],30)
        DIAGNOSTICS["synthetic_voc_replay"]=r
        for bad in (float("nan"),float("inf")):
            with self.assertRaises(ValueError):
                outcome("x","x","development",0,bad)

    def test_factorial_and_pareto_controls(self):
        vals={frozenset(k):v for k,v in [
            ((),0),(("A",),3),(("B",),4),(("C",),5),(("A","B"),9),
            (("A","C"),10),(("B","C"),8),(("A","B","C"),20)]}
        self.assertEqual(factorial_contrast(vals,("A","B","C")),5)
        self.assertEqual(factorial_contrast(vals,("A","B")),2)
        rows=[dict(utility=1,cost=2),dict(utility=2,cost=2),dict(utility=3,cost=4)]
        self.assertEqual(pareto_front(rows,maximize=("utility",),minimize=("cost",)),[1,2])


class StrengthNX(NXChecks):
    def test_joint_gate_and_nonfinite_fallback(self):
        risk=LinearQ((1,),0,1,1,1,feature_bits=8)
        for predicted in (-10,10):
            v=Policy(LinearQ((0,)*len(FEATURE_NAMES),predicted,1,1,1),0,"root_cp")
            c=Controller(Config(enable_voc=True,require_risk=True,risk_threshold=1,
                                voc_sha256=fingerprint(v),risk_sha256=fingerprint(risk)),
                         voc=v,risk=risk)
            for rf in ((10,),(-10,),(128,),(float("nan"),),None):
                d=c.allocate(pilot(),legal_moves=["a","b"],exact_boundary=False,risk_features=rf)
                self.assertEqual(d.action,"verify_two" if predicted>0 and rf==(10,) else "restart")
                self.assertLessEqual(d.pilot_nodes+d.planned_nodes,100000)
            d=c.allocate(pilot(),legal_moves=["a","b"],risk_features=(10,))
            self.assertEqual(d.action,"delegate_exact")

    def test_zero_residual_stable_ties(self):
        rows=[Candidate("tt",0,-99,(1,)*12),Candidate("x",1,5,(1,)*12),
              Candidate("y",1,5,(2,)*12),Candidate("z",2,1000,(3,)*12)]
        base=Controller().order(rows,exact_boundary=False)
        self.assertEqual(base["moves"],("tt","x","y","z"))
        pol=LinearQ((0,)*12,0,1,1,1)
        c=Controller(Config(enable_pol=True,pol_residual_cap=100,pol_sha256=fingerprint(pol)),pol=pol)
        self.assertEqual(c.order(rows,exact_boundary=False),base)
        self.assertEqual(set(base["moves"]),{r.uci for r in rows})

    def test_signed_replay_and_strict_budget(self):
        v=Decision("verify_two","fixture",25000,75000,(37500,37500),("b","a"))
        restart=Decision("restart","fixture",25000,75000,(75000,))
        def out(i,gain,n=100000):
            return Outcome(identity(i),"b","a",0,gain,100000,n,.1,.1,100000,"root_cp")
        rows=[out(1,100),out(2,-40),out(3,None),out(4,500,100001),out(5,None)]
        r=replay_report([v,v,v,v,restart],rows,tolerance=0)
        self.assertEqual((r["positive"],r["negative"],r["zero"]),(1,1,1))
        self.assertEqual((r["unmatched"],r["unresolved"],r["qualified"]),(1,1,3))
        self.assertEqual(r["mean_signed_gain"],20)
        DIAGNOSTICS["synthetic_nx_replay"]=r
        d=Controller().allocate(pilot(),legal_moves=["a","b"],exact_boundary=False,extra_nodes_spent=1)
        self.assertEqual(d.planned_nodes,74999)


SUITES={"ISA":StrengthISA,"QUANT":StrengthQuantization,"GEO_POL":StrengthGeometry,
        "ACQ_VOC":StrengthAcquisition,"NX":StrengthNX}
