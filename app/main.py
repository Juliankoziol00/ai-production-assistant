from typing import Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


class Machine(BaseModel):
    id: int
    name: str
    status: str

class Alarm(BaseModel):
    id: int
    machine_id: int
    code: str
    message: str

class MachineSummary(BaseModel):
    machine_id: int
    name: str
    status: str
    alarm_count: int

class MachineCreate(BaseModel):
    id: int = Field(gt=0)
    name: str = Field(min_length=1)
    status: Literal["running", "stopped", "maintenance"]

class MachineStatusUpdate(BaseModel):
    status: Literal["running", "stopped", "maintenance"]

ALARMS = [
    Alarm(id=101, machine_id=1,code="E01",message="Overheating"),
    Alarm(id=102, machine_id=2,code="E02",message="ow pressure"),
    Alarm(id=103, machine_id=1,code="E03",message="High vibration"),
]

MACHINES = [
    Machine(id=1, name = 'CNC-01', status="running"),
    Machine(id=2, name = 'CNC-02', status="stopped"),
    Machine(id=3, name = 'PRESS-01', status="maintenance"),
]

app = FastAPI(title="Mini MES API")

def find_machine(machine_id: int) -> Machine:
    for machine in MACHINES:
        if (machine_id == machine.id):
            return machine
    raise HTTPException(status_code=404,detail="Machine not found")

@app.get("/")
def home():
    return {"message": "Mini MES API is running"}

@app.get("/machines",response_model=list[Machine])
def get_machines():
    return MACHINES

@app.get("/machines/stopped",response_model=list[str])
async def get_stopped_machines():
    stopped_machines = []
    for machine in MACHINES:
        if (machine.status == "stopped"):
            stopped_machines.append(machine.name)
    return stopped_machines

@app.get("/machines/{machine_id}", response_model=Machine)
async def read_machine(machine_id: int):
    return find_machine(machine_id)

@app.get("/machines/{machine_id}/alarms",response_model=list[Alarm])
async def read_alarms(machine_id: int):
    alarms=[]
    machine= find_machine(machine_id)
    for alarm in ALARMS:
        if (machine_id == machine.id):
            alarms.append(alarm)
    return alarms

@app.get("/machines/{machine_id}/summary",response_model=MachineSummary)
async def get_machine_summary(machine_id: int):
    summary = {}
    alarm_count = 0
    machine = find_machine(machine_id)
    summary["machine_id"] = machine.id
    summary["name"] = machine.name
    summary["status"] = machine.status
    for alarm in ALARMS:
        if (alarm.machine_id == machine_id):
            alarm_count += 1
    summary["alarm_count"] = alarm_count
    return summary

@app.post("/machines", response_model=Machine,status_code=201)
def create_machine(machine_data: MachineCreate):
    for machine in MACHINES:
        if (machine.id == machine_data.id):
            raise HTTPException(status_code=409,detail="Machine with this ID already exists")
    new_machine = Machine(**machine_data.model_dump())
    MACHINES.append(new_machine)
    return new_machine

@app.patch("/machines/{machine_id}/status", response_model=Machine)
def update_machine_status(machine_id: int, status_update: MachineStatusUpdate):
    machine = find_machine(machine_id)
    machine.status = status_update.status
    
    return machine