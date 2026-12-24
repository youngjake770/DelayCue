import json
from fastapi import APIRouter,Request
from pydantic import BaseModel
from ..identity import access
from .. import ROOT

router=APIRouter()
class Score(BaseModel):
    n:int
    correct:int
    accuracy:float
    p50_ms:float
    p95_ms:float
    generated:int
class Change(BaseModel):
    delta:float
    low:float
    high:float
class Card(BaseModel):
    n:int
    methods:dict[str,Score]
    paired:dict[str,Change]
    decision:str
    mistake:str
    wall_seconds:float
    peak_mib:float

@router.get("/api/evaluation")
def results(request:Request)->Card|None:
    with access(request,"engineer"):
        path=ROOT/"build/reports/evaluation.json"
        if not path.is_file():path=ROOT/"config/scorecard.json"
        if path.is_file():return Card.model_validate_json(path.read_bytes())
        return None
