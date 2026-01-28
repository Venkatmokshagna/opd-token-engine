from typing import List, Optional, Dict
from datetime import datetime
import heapq
from .models import Doctor, Slot, Token, Patient, TokenSource, TokenStatus

class OPDEngine:
    def __init__(self):
        self.doctors: Dict[str, Doctor] = {}
        self.tokens: Dict[str, Token] = {} # Global lookup

    def add_doctor(self, doctor: Doctor):
        self.doctors[doctor.id] = doctor

    def create_slot(self, doctor_id: str, start: datetime, end: datetime, capacity: int = 10):
        if doctor_id not in self.doctors:
            raise ValueError("Doctor not found")
        # In a real app we'd convert these to time objects or manage dates properly.
        # maintaining simple "time" objects for the recurring daily slots for this sim.
        pass # The model handles creation, this is just a helper if needed.

    def book_token(self, doctor_id: str, patient_name: str, source: TokenSource, preferred_slot_id: Optional[str] = None) -> Token:
        doctor = self.doctors.get(doctor_id)
        if not doctor:
            raise ValueError("Doctor not found")
        
        patient = Patient(name=patient_name)
        
        # 1. Strategy: Find best slot
        # Ideally, we look for the preferred slot, or the earliest available.
        target_slot = None
        
        if preferred_slot_id:
            for s in doctor.slots:
                if s.id == preferred_slot_id:
                    target_slot = s
                    break
        else:
            # Auto-assign to first slot with space (or least waitlist)
            # For simplicity: Just pick the first slot that isn't absolutely full?
            # Or iterate linearly.
            for s in doctor.slots:
                # If we have space, take it.
                if not s.is_full_standard:
                    target_slot = s
                    break
            
            # If all are full, pick the one with shortest waitlist?
            if not target_slot and doctor.slots:
                 target_slot = min(doctor.slots, key=lambda s: len(s.waitlist))

        if not target_slot:
            raise ValueError("No slots available for this doctor")

        # 2. Allocation Logic
        token = Token(patient=patient, source=source, slot_id=target_slot.id, status=TokenStatus.WAITLISTED)
        
        assigned = False
        
        # Emergency Override
        if source == TokenSource.EMERGENCY:
            if len(target_slot.current_tokens) < target_slot.elastic_capacity:
                 # Insert immediately
                 target_slot.current_tokens.append(token)
                 token.status = TokenStatus.BOOKED
                 assigned = True
            else:
                 # Even elastic cap is full. We must bump someone.
                 # Find lowest priority (highest enum value) standard patient
                 # Filter out Emergencies (don't bump other emergencies)
                 standard_tokens = [t for t in target_slot.current_tokens if t.source > TokenSource.EMERGENCY]
                 if standard_tokens:
                     # Bump the one that Was added last? Or lowest priority?
                     # Let's simple sort by priority desc (Source value desc)
                     victim = max(standard_tokens, key=lambda t: (t.source, t.created_at))
                     
                     target_slot.current_tokens.remove(victim)
                     victim.status = TokenStatus.WAITLISTED
                     target_slot.waitlist.append(victim)
                     # Re-sort waitlist
                     target_slot.waitlist.sort() # Pydantic models might not sort unless we defined __lt__ on Token. We did!
                     
                     target_slot.current_tokens.append(token)
                     token.status = TokenStatus.BOOKED
                     assigned = True
                 else:
                     # All are emergencies! Cannot book.
                     # (Extreme edge case)
                     raise ValueError("Slot completely full with Emergencies")
        
        # Standard Booking
        else:
            if not target_slot.is_full_standard:
                target_slot.current_tokens.append(token)
                token.status = TokenStatus.BOOKED
                assigned = True
            else:
                # Add to waitlist
                target_slot.waitlist.append(token)
                target_slot.waitlist.sort() # Ensure priority order
                token.status = TokenStatus.WAITLISTED
                assigned = False
        
        self.tokens[token.id] = token
        return token

    def cancel_token(self, token_id: str):
        token = self.tokens.get(token_id)
        if not token:
            print(f"Token {token_id} not found")
            return
        
        token.status = TokenStatus.CANCELLED
        
        # Find which slot it belonged to
        # In a DB we'd query, here we search
        slot = None
        for doc in self.doctors.values():
            for s in doc.slots:
                if s.id == token.slot_id:
                    slot = s
                    break
            if slot: break
            
        if not slot:
            return

        if token in slot.current_tokens:
            slot.current_tokens.remove(token)
            # Reallocation: Moving waiting person in
            if slot.waitlist:
                next_in_line = slot.waitlist.pop(0) # Already sorted
                next_in_line.status = TokenStatus.BOOKED
                slot.current_tokens.append(next_in_line)
        elif token in slot.waitlist:
            slot.waitlist.remove(token)
            
    def get_schedule_view(self):
        # Helper to visualize per doctor
        report = {}
        for d_id, doc in self.doctors.items():
            doc_report = []
            for s in doc.slots:
                doc_report.append({
                    "start": str(s.start_time),
                    "booked": len(s.current_tokens),
                    "waitlist": len(s.waitlist),
                    "capacity": s.base_capacity,
                    "elastic": s.elastic_capacity
                })
            report[doc.name] = doc_report
        return report
