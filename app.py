import os
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse

app = FastAPI(title="ReluConsultancy Data Extraction Dashboard")

BASE_DIR = Path(__file__).resolve().parent
DISNEY_CSV = BASE_DIR / "disneycruise_results.csv"
INGREDIENTS_CSV = BASE_DIR / "ingredientsnetwork_results.csv"


def load_dataset(table_name: str, csv_path: Path) -> Dict[str, Any]:
    supabase_url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    supabase_key = os.getenv("SUPABASE_KEY", "").strip()

    if supabase_url and supabase_key:
        try:
            from supabase import create_client

            client = create_client(supabase_url, supabase_key)
            resp = client.table(table_name).select("*").limit(2000).execute()
            if resp.data:
                rows = [{k: v for k, v in r.items() if k != "id"} for r in resp.data]
                return {"source": "Supabase", "records": rows}
        except Exception:
            pass

    if csv_path.exists():
        df = pd.read_csv(csv_path).fillna("")
        return {"source": "CSV", "records": df.to_dict(orient="records")}

    return {"source": "None", "records": []}


@app.get("/api/disney")
def get_disney(q: str = Query(default="")) -> Dict[str, Any]:
    data = load_dataset("disney_cruises", DISNEY_CSV)
    rows: List[Dict[str, Any]] = data["records"]
    if q:
        ql = q.lower()
        rows = [r for r in rows if any(ql in str(v).lower() for v in r.values())]
    return {"source": data["source"], "count": len(rows), "records": rows}


@app.get("/api/ingredients")
def get_ingredients(q: str = Query(default="")) -> Dict[str, Any]:
    data = load_dataset("ingredients_network", INGREDIENTS_CSV)
    rows: List[Dict[str, Any]] = data["records"]
    if q:
        ql = q.lower()
        rows = [r for r in rows if any(ql in str(v).lower() for v in r.values())]
    return {"source": data["source"], "count": len(rows), "records": rows}


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>ReluConsultancy — Data Extraction Dashboard</title>
  <style>
    :root { --bg:#0f172a; --card:#1e293b; --text:#f8fafc; --muted:#94a3b8; --accent:#38bdf8; --border:#334155; }
    * { box-sizing:border-box; font-family:system-ui,-apple-system,sans-serif; }
    body { margin:0; background:var(--bg); color:var(--text); padding:24px; }
    .wrap { max-width:1360px; margin:0 auto; }
    header { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:center; gap:16px; margin-bottom:20px; }
    h1 { margin:0; font-size:1.45rem; }
    .tabs { display:flex; gap:8px; }
    button { background:var(--card); color:var(--text); border:1px solid var(--border); padding:10px 16px; border-radius:8px; cursor:pointer; font-weight:600; }
    button.active { background:var(--accent); color:#0f172a; border-color:var(--accent); }
    .controls { display:flex; flex-wrap:wrap; gap:12px; align-items:center; margin-bottom:16px; }
    input { flex:1; min-width:240px; max-width:420px; padding:10px 14px; border-radius:8px; border:1px solid var(--border); background:var(--card); color:var(--text); }
    .badge { background:var(--card); border:1px solid var(--border); padding:8px 14px; border-radius:8px; color:var(--accent); font-weight:600; font-size:0.9rem; }
    .table-wrap { overflow-x:auto; max-height:74vh; background:var(--card); border-radius:12px; border:1px solid var(--border); }
    table { width:100%; border-collapse:collapse; font-size:0.86rem; }
    th, td { padding:10px 12px; text-align:left; border-bottom:1px solid var(--border); vertical-align:top; min-width:120px; max-width:320px; word-break:break-word; }
    th { background:#0b1120; position:sticky; top:0; color:var(--accent); z-index:2; }
    tr:hover td { background:rgba(56,189,248,0.06); }
    .empty { padding:40px; text-align:center; color:var(--muted); }
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>ReluConsultancy Data Extraction Dashboard</h1>
        <small style="color:var(--muted);">Disney Cruise &amp; Ingredients Network</small>
      </div>
      <div class="tabs">
        <button id="tab-disney" class="active" onclick="switchTab('disney')">Challenge 1: Disney Cruise</button>
        <button id="tab-ingredients" onclick="switchTab('ingredients')">Challenge 2: Ingredients Network</button>
      </div>
    </header>
    <div class="controls">
      <input id="search" type="text" placeholder="Search any column..." oninput="loadData()" />
      <div class="badge" id="count-badge">0 records</div>
      <div class="badge" id="source-badge">Source: -</div>
    </div>
    <div class="table-wrap" id="table-container">
      <div class="empty">Loading dataset...</div>
    </div>
  </div>
  <script>
    let currentTab = 'disney';
    function esc(s) {
      return String(s ?? '').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
    }
    function switchTab(tab) {
      currentTab = tab;
      document.getElementById('tab-disney').classList.toggle('active', tab === 'disney');
      document.getElementById('tab-ingredients').classList.toggle('active', tab === 'ingredients');
      loadData();
    }
    async function loadData() {
      const q = encodeURIComponent(document.getElementById('search').value || '');
      const res = await fetch(`/api/${currentTab}?q=${q}`);
      const data = await res.json();
      document.getElementById('count-badge').textContent = `${data.count} records`;
      document.getElementById('source-badge').textContent = `Source: ${data.source}`;
      const container = document.getElementById('table-container');
      if (!data.records.length) {
        container.innerHTML = '<div class="empty">No matching records found.</div>';
        return;
      }
      const cols = Object.keys(data.records[0]);
      const thead = '<thead><tr>' + cols.map(c => `<th>${esc(c)}</th>`).join('') + '</tr></thead>';
      const tbody = '<tbody>' + data.records.map(r =>
        '<tr>' + cols.map(c => `<td>${esc(r[c])}</td>`).join('') + '</tr>'
      ).join('') + '</tbody>';
      container.innerHTML = `<table>${thead}${tbody}</table>`;
    }
    loadData();
  </script>
</body>
</html>"""