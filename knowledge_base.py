import json
from typing import List, Tuple, Dict, Set, Optional

class KnowledgeBase:
    def __init__(self):
        self.rules: Dict[int, Tuple[List[str], str]] = {}
        self.facts: Set[str] = set()
        self.next_id: int = 1

    def add_rule(self, left: List[str], right: str) -> int:
        if not right.strip():
            raise ValueError("Hậu đề không được rỗng")
        rid = self.next_id
        self.rules[rid] = ([s.strip() for s in left if s.strip()], right.strip())
        self.next_id += 1
        return rid

    def update_rule(self, rid: int, left: Optional[List[str]] = None, right: Optional[str] = None) -> bool:
        if rid not in self.rules:
            return False
        cur_left, cur_right = self.rules[rid]
        new_left = cur_left if left is None else [s.strip() for s in left if s.strip()]
        new_right = cur_right if right is None else right.strip()
        self.rules[rid] = (new_left, new_right)
        return True

    def delete_rule(self, rid: int) -> bool:
        return self.rules.pop(rid, None) is not None

    def list_rules(self):
        return [(rid, left, right) for rid, (left, right) in sorted(self.rules.items())]

    def add_fact(self, fact: str):
        self.facts.add(fact.strip())

    def remove_fact(self, fact: str):
        self.facts.discard(fact.strip())

    def list_facts(self):
        return sorted(self.facts)

    def to_json(self) -> str:
        return json.dumps({
            "rules": {str(k): {"left": v[0], "right": v[1]} for k, v in self.rules.items()},
            "facts": list(self.facts),
            "next_id": self.next_id
        }, ensure_ascii=False, indent=2)

    def load_json(self, s: str):
        obj = json.loads(s)
        self.rules = {int(k): (v["left"], v["right"]) for k, v in obj["rules"].items()}
        self.facts = set(obj["facts"])
        self.next_id = obj.get("next_id", max(self.rules.keys(), default=0) + 1)
