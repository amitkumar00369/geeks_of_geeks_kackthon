"""Run against a local Compose instance with backend uv environment."""
import time,sys,subprocess
import httpx
from app.domain import reconcile
from app.ingest import extract
from pathlib import Path

with httpx.Client(base_url="http://127.0.0.1:37651",headers={"x-hisaab":"1"},timeout=20,trust_env=False) as c:
 assert c.get("/api/health").json()["ready"]
 t=time.perf_counter()
 c.post("/api/demo").raise_for_status()
 print("Demo seed ms",round(1000*(time.perf_counter()-t)))
 t=time.perf_counter()
 state=c.get("/api/workspace").json()
 print("Workspace ms",round(1000*(time.perf_counter()-t)))
 assert state["groups"][-1]["gap"]==125000
 assert "1250.00" in c.get("/api/report/csv").text
 assert c.get("/api/report/pdf").content.startswith(b"%PDF")
 if "--restart" in sys.argv:
  subprocess.run(["docker","compose","restart","api"],check=True)
  for _ in range(45):
   time.sleep(1)
   try:
    if c.get("/api/health").status_code==200:break
   except httpx.HTTPError:continue
  assert state==c.get("/api/workspace").json()
  print("PostgreSQL workspace identical after API restart")
 c.post("/api/logout").raise_for_status()
raw=Path("frontend/public/example.csv").read_bytes()
t=time.perf_counter()
for i in range(100):extract("demo.csv",raw)
print("100 two-row CSV parses ms",round(1000*(time.perf_counter()-t)))
rows=[dict(id=i,data=dict(period=str(i//100),day="2026-01-01",ref=str(i),amount="10",kind="work" if i%2 else "payment")) for i in range(1000)]
t=time.perf_counter()
assert all(g["gap"]==0 for g in reconcile(rows))
print("1000 facts ms",round(1000*(time.perf_counter()-t)))
