from fastapi import FastAPI, HTTPException
from typing import List, Optional
from datetime import time, datetime
from pydantic import BaseModel

from .models import Doctor, Slot, TokenSource, Token, TokenStatus
from .engine import OPDEngine

app = FastAPI(title="OPD Token Engine")
engine = OPDEngine()

# --- Request Models ---
class CreateDoctorRequest(BaseModel):
    name: str
    specialization: str
    slots: List[dict] # simpliefied for quick input: [{"start": "09:00", "end": "10:00", "capacity": 10}]

class BookTokenRequest(BaseModel):
    doctor_id: str
    patient_name: str
    source: TokenSource
    preferred_slot_id: Optional[str] = None

# --- Endpoints ---

@app.post("/doctors", response_model=Doctor)
def create_doctor(req: CreateDoctorRequest):
    new_slots = []
    for s_data in req.slots:
        # manual parsing for simplicy
        start = time.fromisoformat(s_data["start"])
        end = time.fromisoformat(s_data["end"])
        cap = s_data.get("capacity", 10)
        new_slots.append(Slot(doctor_id="", start_time=start, end_time=end, base_capacity=cap))
        
    doc = Doctor(name=req.name, specialization=req.specialization, slots=new_slots)
    
    # Update doctor_id in slots
    for s in doc.slots:
        s.doctor_id = doc.id
        
    engine.add_doctor(doc)
    return doc

@app.get("/doctors")
def list_doctors():
    return list(engine.doctors.values())

@app.post("/book", response_model=Token)
def book_token(req: BookTokenRequest):
    try:
        token = engine.book_token(req.doctor_id, req.patient_name, req.source, req.preferred_slot_id)
        return token
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/cancel/{token_id}")
def cancel_token(token_id: str):
    engine.cancel_token(token_id)
    return {"status": "cancelled"}

@app.get("/schedule")
def get_schedule():
    return engine.get_schedule_view()

@app.get("/tokens/{token_id}")
def get_token(token_id: str):
    t = engine.tokens.get(token_id)
    if not t:
        raise HTTPException(status_code=404, detail="Token not found")
    return t
