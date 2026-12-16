"""Research contract for scoped damage-packet procs, independent of TFT data.

Each ledger belongs to ONE combat. A packet is a resolved connected hit, not
a cast admission, attack launch, or raw tooltip. The caller must supply
stable instance/action/packet IDs and ordered batches. No game-specific
effect is inferred from the scope alone.
"""
from dataclasses import dataclass
from fractions import Fraction
from math import isfinite
import unittest

def ident(x):
    return type(x) is int and x>=0

@dataclass(frozen=True)
class Action:
    source:int
    serial:int
    kind:str
    def __post_init__(self):
        if not ident(self.source) or not ident(self.serial) or self.kind not in ("cast","attack"):
            raise ValueError("invalid action identity")

@dataclass(frozen=True)
class Packet:
    action:Action
    index:int
    target:int
    time:Fraction
    role:str
    hp_loss:float
    def __post_init__(self):
        if not isinstance(self.action,Action) or not ident(self.index) or not ident(self.target):
            raise ValueError("invalid packet identity")
        if type(self.time) is not Fraction or self.time<0 or self.role not in ("primary","secondary"):
            raise ValueError("invalid packet metadata")
        if type(self.hp_loss) not in (int,float) or not isfinite(self.hp_loss) or self.hp_loss<0:
            raise ValueError("invalid damage")
    @property
    def key(self):
        return self.action,self.index

@dataclass(frozen=True)
class DamageIntent:
    """Caller-owned identity before damage, not a native application ID."""
    action:Action
    index:int
    target:int
    time:Fraction
    role:str
    def __post_init__(self):
        # Share the resolved packet's identity validation, without assuming loss.
        Packet(self.action,self.index,self.target,self.time,self.role,0)
    @property
    def key(self):
        return self.action,self.index

class DamageAdmission:
    """Reserve an entire ordered batch before ANY HP, RNG or proc mutation.

    A failed validation never reserves a partial batch. Reservation is not a
    rollback transaction: a later execution error invalidates the combat run.
    Stable identities must originate at the action/packet producer.
    """
    def __init__(self):
        self.received=set()
        self.last_time=None
    def reserve(self,intents):
        intents=tuple(intents)
        if not intents or any(type(x) is not DamageIntent for x in intents):
            raise ValueError("nonempty typed intent batch required")
        keys={x.key for x in intents}
        if len(keys)!=len(intents) or keys & self.received:
            raise ValueError("duplicate damage intent")
        times=[x.time for x in intents]
        if times!=sorted(times) or (self.last_time is not None and times[0]<self.last_time):
            raise ValueError("out-of-order damage intent")
        self.received.update(keys)
        self.last_time=times[-1]
        return intents

@dataclass(frozen=True)
class Rule:
    instance:str
    scope:str
    owner:int
    kind:str="cast"
    roles:tuple=("primary","secondary")
    positive_hp_only:bool=True
    def __post_init__(self):
        if not ident(self.owner) or not isinstance(self.instance,str) or not self.instance or self.scope not in ("action","target","packet"):
            raise ValueError("invalid rule")
        if self.kind not in ("cast","attack") or not self.roles or len(set(self.roles))!=len(self.roles) or any(x not in ("primary","secondary") for x in self.roles):
            raise ValueError("invalid eligibility")
        if type(self.positive_hp_only) is not bool:
            raise ValueError("explicit hit eligibility required")

@dataclass(frozen=True)
class Grant:
    rule:Rule
    packet:Packet

class ProcLedger:
    """Reject duplicate packets before changing state. Stable rules for a combat.

    Route in supplied order (caller owns game ordering); no recursion or RNG.
    'action' means first ELIGIBLE connected packet of this cast/attack, not
    ON_CAST. 'target' means once per action per target, including later waves.
    'packet' means each distinct packet. Instances, not item IDs, distinguish
    copies, and owner IDs prevent one actor from inheriting another actor’s effects.
    No actual effect execution here.
    """
    def __init__(self):
        self.received=set()
        self.fired=set()
        self.rules=None
        self.last_time=None
    def route(self,packets,rules):
        packets,rules=tuple(packets),tuple(rules)
        if not packets or any(not isinstance(p,Packet) for p in packets):
            raise ValueError("nonempty packet batch required")
        if any(not isinstance(r,Rule) for r in rules) or len({(r.owner,r.instance) for r in rules})!=len(rules):
            raise ValueError("duplicate or invalid effect instance")
        if self.rules is not None and self.rules!=rules:
            raise ValueError("rule changes require explicit lifetime policy")
        keys={p.key for p in packets}
        if len(keys)!=len(packets) or keys & self.received:
            raise ValueError("duplicate packet")
        times=[p.time for p in packets]
        if times!=sorted(times) or (self.last_time is not None and times[0]<self.last_time):
            raise ValueError("out-of-order packets")
        grants=[]
        pending=set()
        for p in packets:
            for r in rules:
                if p.action.source!=r.owner or p.action.kind!=r.kind or p.role not in r.roles or (r.positive_hp_only and not p.hp_loss):
                    continue
                tail={"action":(),"target":(p.target,),"packet":(p.index,)}[r.scope]
                key=(r.owner,r.instance,p.action,*tail)
                if key not in self.fired and key not in pending:
                    pending.add(key)
                    grants.append(Grant(r,p))
        self.rules=rules
        self.received.update(keys)
        self.fired.update(pending)
        self.last_time=times[-1]
        return tuple(grants)

class Tests(unittest.TestCase):
    def setUp(self):
        self.a=Action(1,1,"cast")
        self.rules=(Rule("a","action",1),Rule("t","target",1),Rule("p","packet",1))
    def p(self,i,target=2,t=1,role="primary",loss=1,action=None):
        return Packet(action or self.a,i,target,Fraction(t),role,loss)
    def counts(self,g):
        return tuple(sum(x.rule.instance==r.instance for x in g) for r in self.rules)
    def test_multi_target_and_waves(self):
        l=ProcLedger()
        self.assertEqual(self.counts(l.route([self.p(0),self.p(1,3,role="secondary"),self.p(2)],self.rules)),(1,2,3))
        self.assertEqual(self.counts(l.route([self.p(3,2,2),self.p(4,4,2)],self.rules)),(0,1,2))
    def test_distinct_casts_and_actors_at_same_time(self):
        l=ProcLedger()
        self.assertEqual(self.counts(l.route([self.p(0),self.p(0,action=Action(1,2,"cast")),self.p(0,action=Action(9,1,"cast"))],self.rules)),(2,2,2))
        # Same slot label on two actors is legal and each fires only for its owner.
        both=(Rule("slot1","action",1),Rule("slot1","action",9))
        grants=ProcLedger().route([self.p(0),self.p(0,action=Action(9,1,"cast"))],both)
        self.assertEqual([(g.rule.owner,g.packet.action.source) for g in grants],[(1,1),(9,9)])
    def test_attack_not_spell(self):
        l=ProcLedger()
        self.assertEqual(l.route([self.p(0,action=Action(1,1,"attack"))],self.rules),())
    def test_independent_copies(self):
        l=ProcLedger()
        self.assertEqual(len(l.route([self.p(0),self.p(1,3)],(Rule("slot1","action",1),Rule("slot2","action",1)))),2)
    def test_eligibility(self):
        l=ProcLedger()
        rules=(Rule("primary","action",1,roles=("primary",)),Rule("any","action",1,positive_hp_only=False))
        g=l.route([self.p(0,loss=0),self.p(1,role="secondary"),self.p(2)],rules)
        self.assertEqual([(x.rule.instance,x.packet.index) for x in g],[("any",0),("primary",2)])
    def test_duplicate_atomic(self):
        l=ProcLedger()
        with self.assertRaises(ValueError):
            l.route([self.p(0),self.p(0)],self.rules)
        self.assertFalse(l.received)
        l.route([self.p(0)],self.rules)
        with self.assertRaises(ValueError):
            l.route([self.p(1),self.p(0)],self.rules)
        self.assertEqual(len(l.received),1)
        self.assertEqual(self.counts(l.route([self.p(1)],self.rules)),(0,0,1))
    def test_out_of_order_and_rule_change(self):
        l=ProcLedger()
        l.route([self.p(0,t=2)],self.rules)
        with self.assertRaises(ValueError):
            l.route([self.p(1,t=1)],self.rules)
        with self.assertRaises(ValueError):
            l.route([self.p(1,t=2)],())
        self.assertEqual(len(l.received),1)
    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.p(0,loss=float("nan"))
        with self.assertRaises(ValueError):
            ProcLedger().route([self.p(0)],(Rule("same","target",1),Rule("same","action",1)))
        with self.assertRaises(ValueError):
            Rule("x","unknown",1)

if __name__=="__main__":
    unittest.main()
