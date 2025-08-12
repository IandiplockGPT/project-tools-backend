from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta
import matplotlib.pyplot as plt
import pandas as pd
import os

app = FastAPI(title="Project Tools API")

# ==== AUTH ====
def require_bearer(auth: Optional[str]):
    if not auth or not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid Authorization header.")

# ==== MODELS ====
class Task(BaseModel):
    name: str
    start: str  # YYYY-MM-DD
    end: str    # YYYY-MM-DD
    progress: float
    dependencies: Optional[List[str]] = []

class GanttRequest(BaseModel):
    projectName: str
    tasks: List[Task]

class ScurvePoint(BaseModel):
    date: str
    planned: float
    actual: float

class ScurveRequest(BaseModel):
    dataPoints: List[ScurvePoint]

# ==== UTILS ====
def save_chart(fig, filename):
    path = f"static/{filename}"
    os.makedirs("static", exist_ok=True)
    fig.savefig(path)
    plt.close(fig)
    return f"https://{RENDER_URL}/{path}"

RENDER_URL = os.environ.get("RENDER_EXTERNAL_URL", "localhost:10000")

# ==== ENDPOINTS ====
@app.post("/generate-gantt")
def generate_gantt(payload: GanttRequest, Authorization: Optional[str] = Header(None)):
    require_bearer(Authorization)
    df = pd.DataFrame([{
        "Task": t.name,
        "Start": datetime.fromisoformat(t.start),
        "End": datetime.fromisoformat(t.end),
        "Progress": t.progress
    } for t in payload.tasks])

    fig, ax = plt.subplots()
    for i, row in df.iterrows():
        ax.barh(row["Task"], (row["End"] - row["Start"]).days, left=row["Start"].toordinal())
    ax.set_xlabel("Days")
    ax.set_title(payload.projectName)
    url = save_chart(fig, "gantt.png")
    return {"imageUrl": url}

@app.post("/generate-scurve")
def generate_scurve(payload: ScurveRequest, Authorization: Optional[str] = Header(None)):
    require_bearer(Authorization)
    df = pd.DataFrame([{
        "Date": datetime.fromisoformat(p.date),
        "Planned": p.planned,
        "Actual": p.actual
    } for p in payload.dataPoints])
    fig, ax = plt.subplots()
    ax.plot(df["Date"], df["Planned"], label="Planned")
    ax.plot(df["Date"], df["Actual"], label="Actual")
    ax.legend()
    url = save_chart(fig, "scurve.png")
    return {"imageUrl": url}

@app.get("/multi-project-dashboard")
def get_dashboard(Authorization: Optional[str] = Header(None)):
    require_bearer(Authorization)
    return {"projects": [
        {"name": "Conveyor Upgrade", "progress": 0.6, "riskLevel": "Low"},
        {"name": "Water Treatment Plant", "progress": 0.45, "riskLevel": "Medium"}
    ]}
