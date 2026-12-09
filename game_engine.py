import json, os, random, sys

def resource_path(rel):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)

class GameEngine:
    def __init__(self):
        raw = json.load(open(resource_path("data_2026_2027.json"), encoding="utf-8"))
        self.teams, self.market, self.week, self.tactic, self.logs = raw["teams"], raw["market"], 1, "4-2-3-1", ["Hazir!"]
        self.standings, self.fixtures, self.user_team_id = {}, [], None
    def select_team(self, tid):
        self.user_team_id = tid
        self.standings = {t["id"]: {"name": t["name"], "p":0,"w":0,"d":0,"l":0,"gf":0,"ga":0,"pts":0} for t in self.teams}
        self.fixtures = [[{"home": self.teams[i]["id"], "away": self.teams[i+1]["id"]} for i in range(0, len(self.teams)-1, 2)] for _ in range(10)]
    def get_user_team(self): return next((t for t in self.teams if t["id"]==self.user_team_id), None)
    def team_power(self, t): return sum(p["ovr"] for p in t["players"])/len(t["players"])
    def simulate_week(self):
        if self.week > len(self.fixtures): return
        for m in self.fixtures[self.week-1]:
            ht, at = next(x for x in self.teams if x["id"]==m["home"]), next(x for x in self.teams if x["id"]==m["away"])
            hg, ag = random.randint(0,3), random.randint(0,3)
            self.logs.append(f"H{self.week}: {ht['name']} {hg}-{ag} {at['name']}")
            for s, g1, g2 in [(self.standings[ht["id"]], hg, ag), (self.standings[at["id"]], ag, hg)]:
                s["p"]+=1; s["gf"]+=g1; s["ga"]+=g2
                s["w"]+=(g1>g2); s["d"]+=(g1==g2); s["l"]+=(g1<g2); s["pts"]+=3 if g1>g2 else (1 if g1==g2 else 0)
        self.week += 1
