# OPD Token Allocation Engine

A backend system for managing hospital OPD token allocation with elastic capacity, priority handling, and dynamic reallocation.

## Features

- **Elastic Capacity**: Supports hard limits per slot but allows "Emergency" flexibility up to a defined buffer.
- **Priority Logic**:
    - Emergency (Level 0): Forced entry (Elastic).
    - Paid Priority (Level 1): Jumps queue in waitlist.
    - Follow-up/Standard (Level 2/3): Standard FCFS.
- **Dynamic Reallocation**:
    - Cancellations automatically pull the highest priority patient from the Waitlist.
    - Extreme Emergency insertion can "bump" the lowest priority booked patient back to waitlist if elastic limit is breached.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Run the Simulation (Verifies all logic):
   ```bash
   python simulation.py
   ```

3. Run the API Server:
   ```bash
   uvicorn src.main:app --reload
   ```

## Project Structure

- `src/models.py`: Pydantic models and Enums (TokenSource, Slot, Doctor).
- `src/engine.py`: Core logic implementation (Booking, Cancellation, Heap management).
- `src/main.py`: FastAPI endpoints.
- `simulation.py`: Script to generate heavy load and testing edge cases.

## Key Logic

- **Waitlist Management**: Uses sorting (conceptually a Max-Heap) based on `TokenSource` priority + `created_at` time.
- **Bumping Strategy**: If an Emergency patient arrives and the slot is absolutely full (Base + Elastic), the system identifies the lowest priority standard patient currently booked, cancels their slot (moves them to waitlist), and gives it to the Emergency patient.
