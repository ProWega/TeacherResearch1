from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .core import ScenarioConfig, SimulationEngine


class RunRequest(BaseModel):
    scenario: ScenarioConfig
    runs: int = Field(ge=1, le=200, default=1)


def aggregate_metrics(metric_runs: list[list[dict]]) -> list[dict]:
    if not metric_runs:
        return []

    numeric_keys = [key for key in metric_runs[0][0].keys() if key != "tick"]
    aggregated: list[dict] = []

    for index, point in enumerate(metric_runs[0]):
        aggregated_point = {"tick": point["tick"]}
        for key in numeric_keys:
            aggregated_point[key] = sum(run[index][key] for run in metric_runs) / len(metric_runs)
        aggregated.append(aggregated_point)

    return aggregated


app = FastAPI(title="EduFieldSim API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/runs")
def run_scenario(request: RunRequest) -> dict:
    all_metrics = []
    summaries = []

    for i in range(request.runs):
        scenario_data = request.scenario.model_copy(deep=True)
        scenario_data.seed = request.scenario.seed + i
        engine = SimulationEngine(scenario_data)
        engine.setup()
        metrics = engine.run()
        all_metrics.append(metrics)
        summaries.append(engine.summary())

    return {
        "runs": request.runs,
        "scenario": request.scenario.model_dump(),
        "metrics": aggregate_metrics(all_metrics),
        "results": all_metrics,
        "summaries": summaries,
    }
