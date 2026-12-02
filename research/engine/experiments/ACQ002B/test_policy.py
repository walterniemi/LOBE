import unittest
from policy import execute,harder,complete,arm_metrics,summarize,ARMS,SHORT,LONG

MOVES=["a","b"]
CHEAP={m:dict(move=m,depth=d,cp=c,pv=[m],score_reported=True) for m,d,c in (("a",10,100),("b",12,0))}
CHILDREN={m:dict(terminal=False,in_check=False,board_key=m) for m in MOVES}


def result(m,cap,ok=True):
    return dict(move=m,nodes=cap,checkpoints={str(d):dict(status="cp",report=dict(depth=d,cp=100 if m=="a" else 0,pv=[m]))
                     if ok or d!=30 else dict(status="missing",report=None) for d in (26,28,30)})


class Checks(unittest.TestCase):
    def test_hard_first_and_audit(self):
        calls=[]
        def search(m,c):
            calls.append((m,c)); return result(m,c,m!="a")
        h=execute("hard_first",MOVES,CHEAP,search)
        self.assertEqual(calls,[("a",LONG)])
        self.assertEqual(h["deferred"],["b"])
        d=execute("hard_audit",MOVES,CHEAP,search,audit=True,hard_result=h)
        self.assertEqual(calls,[("a",LONG),("b",LONG)])
        self.assertEqual(len(h["attempts"]),1)
        self.assertEqual(len(d["attempts"]),2)
        self.assertEqual(arm_metrics(d,MOVES,CHILDREN)["exact_d30"],1)
        self.assertEqual(arm_metrics(d,MOVES,CHILDREN)["qualification"]["direction"],0)

    def test_escalation_full_cost(self):
        e=execute("escalate",MOVES,CHEAP,lambda m,c:result(m,c,m=="b" or c==LONG))
        self.assertEqual([(a["move"],a["cap"]) for a in e["attempts"]],[("a",SHORT),("b",SHORT),("a",LONG)])
        r=arm_metrics(e,MOVES,CHILDREN)
        self.assertEqual(r["deep_nodes"],2*SHORT+LONG)
        self.assertEqual(r["qualification"]["direction"],1)

    def test_no_restart_without_evidence(self):
        cheap={m:dict(CHEAP[m],cp=0) for m in MOVES}
        e=execute("escalate",MOVES,cheap,lambda m,c:result(m,c,False))
        self.assertEqual(len(e["attempts"]),2)
        self.assertEqual(harder(MOVES,{"a":{},"b":{"depth":1}}),MOVES)

    def test_nested_accounting(self):
        search=lambda m,c:result(m,c,m!="a")
        arms={a:execute(a,MOVES,CHEAP,search) for a in ARMS[:3]}
        arms["hard_audit"]=execute("hard_audit",MOVES,CHEAP,search,audit=True,hard_result=arms["hard_first"])
        g=dict(root=dict(id="r",group="ordinary"),moves=MOVES,children=CHILDREN,
               discovery={"free":{"nodes":10}},cheap={m:dict(CHEAP[m],nodes=20) for m in MOVES},arms=arms)
        r=summarize([g])
        self.assertEqual(r["actual_experiment_nodes"],50+60_000_000+50_000_000+60_000_000)
        self.assertEqual(r["arms"]["hard_audit"]["standalone_nodes"],60_000_050)
        self.assertEqual(r["arms"]["hard_first"]["standalone_nodes"],30_000_050)
        self.assertEqual(r["arms"]["hard_audit"]["distinct_board_eligible_values"],1)


if __name__=="__main__": unittest.main()
