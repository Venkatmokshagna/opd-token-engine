import random
from datetime import time, datetime, timedelta
from src.models import Doctor, Slot, TokenSource, TokenStatus
from src.engine import OPDEngine

def print_separator(title):
    print(f"\n{'='*20} {title} {'='*20}")

def run_simulation():
    engine = OPDEngine()
    
    print_separator("INITIALIZATION")
    
    # 1. Setup Doctors
    # Dr. A: General (High demand)
    # Dr. B: Cardiologist (Low capacity per slot)
    # Dr. C: Ortho (Standard)
    
    doctors_data = [
        {"name": "Dr. House", "spec": "General", "slots": [("09:00", "10:00", 10), ("10:00", "11:00", 10)]},
        {"name": "Dr. Strange", "spec": "Cardio", "slots": [("09:00", "10:30", 5), ("10:30", "12:00", 5)]},
        {"name": "Dr. Who", "spec": "Ortho", "slots": [("09:00", "10:00", 8), ("10:00", "11:00", 8)]}
    ]
    
    created_docs = []
    
    for d_data in doctors_data:
        slots = []
        for s_start, s_end, cap in d_data["slots"]:
            slots.append(Slot(
                doctor_id="", # Assigned by doc
                start_time=time.fromisoformat(s_start), 
                end_time=time.fromisoformat(s_end),
                base_capacity=cap,
                elastic_capacity=cap + 2 # Allow +2 emergencies
            ))
        doc = Doctor(name=d_data["name"], specialization=d_data["spec"], slots=slots)
        # Link IDs
        for s in doc.slots: s.doctor_id = doc.id
            
        engine.add_doctor(doc)
        created_docs.append(doc)
        print(f"Created {doc.name} with {len(slots)} slots.")

    print_separator("SCENARIO 1: STANDARD BOOKING")
    
    dr_house = created_docs[0]
    first_slot_id = dr_house.slots[0].id
    
    # Fill up Dr. House's first slot (Cap 10)
    print(f"Booking 10 Online patients for {dr_house.name} (Slot 9-10)...")
    for i in range(10):
        engine.book_token(dr_house.id, f"Patient_Online_{i}", TokenSource.ONLINE, first_slot_id)
        
    print(f"Current bookings in slot: {len(dr_house.slots[0].current_tokens)}")
    
    # Try one more -> Should go to WAITLIST
    print("Booking 1 more Walk-in (Standard) patient (Should be Waitlisted)...")
    waitlisted_token = engine.book_token(dr_house.id, "Patient_Waitlist_1", TokenSource.WALK_IN, first_slot_id)
    print(f"Token Status: {waitlisted_token.status}")
    print(f"Waitlist Length: {len(dr_house.slots[0].waitlist)}")

    print_separator("SCENARIO 2: PRIORITY & REALLOCATION")
    
    # PAID PRIORITY comes in. Should also go to Waitlist (Slot full), but rank higher than Walk-in?
    # Our simple logic: Waitlist is sorted.
    print("Booking Paid Priority Patient (Should jump queue in Waitlist)...")
    paid_token = engine.book_token(dr_house.id, "Patient_Paid_1", TokenSource.PAID_PRIORITY, first_slot_id)
    
    # Check waitlist order
    # Expected: Paid (Enum 1) < Walkin (Enum 3)
    # So Paid should be first in waitlist list (heap/sorted list)
    print("Waitlist Order (Name - Source):")
    for t in dr_house.slots[0].waitlist:
        print(f" - {t.patient.name} ({t.source.name})")

    # Now, a Booked patient cancels
    print("\nCancelling a booked patient (Patient_Online_0)...")
    victim_id = dr_house.slots[0].current_tokens[0].id
    engine.cancel_token(victim_id)
    
    print("Checking Reallocation...")
    # Expected: The Paid Priority patient should have moved from Waitlist -> Booked
    # The First Walk-in should still be in Waitlist? Or did we open enough spots?
    # We removed 1 booked. Capacity 10. now 9 booked.
    # Logic in cancel_token: pops waitlist[0] and books them.
    
    print(f"Booked Count: {len(dr_house.slots[0].current_tokens)}")
    newly_booked = dr_house.slots[0].current_tokens[-1]
    print(f"Newly Booked Patient: {newly_booked.patient.name} ({newly_booked.source.name})")
    print(f"Waitlist Count: {len(dr_house.slots[0].waitlist)}")

    print_separator("SCENARIO 3: EMERGENCY (ELASTIC CAPACITY)")
    
    # Fill the slot back up cleanly to 10 if needed (it is 10 now)
    # Now insert EMERGENCY. Max Standard=10. Elastic=12.
    # This should Book immediately, exceeding standard cap.
    
    print("Incoming EMERGENCY Patient!...")
    emergency_token = engine.book_token(dr_house.id, "Patient_CRITICAL", TokenSource.EMERGENCY, first_slot_id)
    
    print(f"Token Status: {emergency_token.status}")
    print(f"Booked Count: {len(dr_house.slots[0].current_tokens)} / {dr_house.slots[0].base_capacity} (Base)")
    
    # Another Emergency
    print("Second EMERGENCY Patient!...")
    emp2 = engine.book_token(dr_house.id, "Patient_CRITICAL_2", TokenSource.EMERGENCY, first_slot_id)
    print(f"Booked Count: {len(dr_house.slots[0].current_tokens)}")

    # Third Emergency -> Elastic cap (12) reached.
    # Should bump a standard patient to waitlist.
    print("Third EMERGENCY Patient (Should bump a standard patient)...")
    emp3 = engine.book_token(dr_house.id, "Patient_CRITICAL_3", TokenSource.EMERGENCY, first_slot_id)
    
    print(f"Booked Count: {len(dr_house.slots[0].current_tokens)}")
    print(f"Waitlist Count: {len(dr_house.slots[0].waitlist)}")
    print("Check who is in Waitlist (Should see a standard patient bumped):")
    for t in dr_house.slots[0].waitlist:
        print(f" - {t.patient.name} ({t.source.name})")

    print_separator("SCENARIO 4: DOCTOR B (CARDIO) - LOW CAPACITY")
    
    dr_strange = created_docs[1]
    print(f"Simulating randomized load for {dr_strange.name}...")
    # Randomly book 8 people for a 5-cap slot
    for i in range(8):
        src = random.choice([TokenSource.ONLINE, TokenSource.FOLLOW_UP])
        engine.book_token(dr_strange.id, f"Cardio_Pat_{i}", src)
        
    s1 = dr_strange.slots[0]
    print(f"Slot 1 Status: {len(s1.current_tokens)} Booked, {len(s1.waitlist)} Waitlisted")
    
    print_separator("FINAL REPORT")
    sched = engine.get_schedule_view()
    import json
    print(json.dumps(sched, indent=2))

if __name__ == "__main__":
    run_simulation()
