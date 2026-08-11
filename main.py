from datetime import datetime

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.security import OAuth2PasswordRequestForm
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from sqlmodel import Session, select

from auth import (
    create_access_token,
    get_current_active_user,
    get_current_admin,
    get_current_doctor,
    get_current_user,
    get_receptionist_or_above,
    hash_password,
    verify_password,
)
from database.session import get_session, create_tables
from contextlib import asynccontextmanager
from models.patient import Patient, PatientCreate, PatientUpdate
from models.user import User, UserCreate, UserResponse
from models.audit_log import AuditLog
@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield


app = FastAPI(
    title="Beckhams ClinicGuard API",
    version="0.0.1",
    lifespan=lifespan,
)
from datetime import datetime

def log_action(
    session,
    user_id,
    patient_id,
    action,
    ip_address,
):
    log = AuditLog(
        user_id=user_id,
        patient_id=patient_id,
        action=action,
        ip_address=ip_address,
        timestamp=datetime.utcnow(),
    )

    session.add(log)
    session.commit()

# ============================================================
# RATE LIMITING
# ============================================================

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(
    RateLimitExceeded,
    _rate_limit_exceeded_handler
)

# ============================================================
# AUTHENTICATION ENDPOINTS
# ============================================================


@app.post("/register", status_code=201)
@limiter.limit("5/minute")
def register_user(
    request: Request,
    user_data: UserCreate,
    session: Session = Depends(get_session),
):
    """
    Register a new user.
    """

    # Check if username exists
    existing = session.exec(
        select(User).where(User.username == user_data.username)
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Username already exists"
        )

    # Check if email exists
    existing = session.exec(
        select(User).where(User.email == user_data.email)
    ).first()

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Email already exists"
        )

    # Hash password
    hashed = hash_password(user_data.password)

    # Create user
    db_user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed,
        full_name=user_data.full_name,
        role=user_data.role,
    )

    session.add(db_user)
    session.commit()
    session.refresh(db_user)

    return {
        "message": "User created successfully",
        "user": db_user,
    }


@app.post("/login")
@limiter.limit("5/minute")
def login_user(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session),
):
    """
    Login and receive an access token.
    """

    user = session.exec(
        select(User).where(User.username == form_data.username)
    ).first()

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials"
        )

    if not verify_password(
        form_data.password,
        user.hashed_password,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="User is inactive"
        )

    # Update last login
    user.last_login = datetime.utcnow()
    session.commit()

    token = create_access_token(
        {"sub": user.username}
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": 30 * 60,
        "username": user.username,
        "role": user.role,
    }
    # ============================================================
# PATIENT ENDPOINTS
# ============================================================

@app.post("/patients", status_code=201)
@limiter.limit("20/hour")
def create_patient(
    request: Request,
    patient_data: PatientCreate,
    current_user: User = Depends(get_receptionist_or_above),
    session: Session = Depends(get_session),
):
    """
    Create a new patient record.
    """

    # Verify assigned doctor exists
    if patient_data.doctor_id:
        doctor = session.get(User, patient_data.doctor_id)

        if not doctor:
            raise HTTPException(
                status_code=404,
                detail="Doctor not found"
            )

        if doctor.role not in ["admin", "doctor"]:
            raise HTTPException(
                status_code=400,
                detail="Assigned user must be a doctor"
            )

    db_patient = Patient(
        **patient_data.dict(),
        created_by=current_user.id
    )

    session.add(db_patient)
    session.commit()
    session.refresh(db_patient)
    log_action(
    session=session,
    user_id=current_user.id,
    patient_id=Patient.id,
    action="VIEW",
    ip_address=request.client.host,
)

    return db_patient


@app.get("/patients")
@limiter.limit("30/minute")
def list_patients(
    request: Request,
    current_user: User = Depends(get_receptionist_or_above),
    session: Session = Depends(get_session),
):
    """
    List all patients.
    """

    query = select(Patient)

    # Doctors only see their own patients
    if current_user.role == "doctor":
        query = query.where(
            Patient.doctor_id == current_user.id
        )

    return session.exec(query).all()


@app.get("/patients/unassigned")
def get_unassigned_patients(
    current_user: User = Depends(get_current_doctor),
    session: Session = Depends(get_session),
):
    """
    List all patients without a doctor.
    """

    patients = session.exec(
        select(Patient).where(
            Patient.doctor_id == None
        )
    ).all()

    return patients
@app.get("/patients/search")
@limiter.limit("20/minute")
def search_patients(
    request: Request,
    q: str,
    current_user: User = Depends(get_current_doctor),
    session: Session = Depends(get_session),
):
    """
    Search patients by name.
    Doctors only see their own patients.
    """

    query = select(Patient).where(
        (Patient.first_name.contains(q)) |
        (Patient.last_name.contains(q))
    )

    # Doctors can only search their own patients
    if current_user.role == "doctor":
        query = query.where(
            Patient.doctor_id == current_user.id
        )

    patients = session.exec(query).all()

    return patients


@app.get("/patients/{patient_id}")
@limiter.limit("30/minute")
def get_patient(
    request: Request,
    patient_id: int,
    current_user: User = Depends(get_receptionist_or_above),
    session: Session = Depends(get_session),
):
    """
    Get a specific patient.
    """

    patient = session.get(Patient, patient_id)

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # Doctors only access their own patients
    if (
        current_user.role == "doctor"
        and patient.doctor_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="Access denied to this patient record"
        )

    return patient
@app.patch("/patients/{patient_id}/claim")
def claim_patient(
    patient_id: int,
    current_user: User = Depends(get_current_doctor),
    session: Session = Depends(get_session),
):
    """
    Assign the logged-in doctor to a patient.
    """

    patient = session.get(Patient, patient_id)

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    if patient.doctor_id is not None:
        raise HTTPException(
            status_code=400,
            detail="Patient already assigned"
        )

    patient.doctor_id = current_user.id

    session.commit()
    session.refresh(patient)

    return {
        "message": "Patient claimed successfully",
        "patient": patient,
    }


@app.patch("/patients/{patient_id}")
def update_patient(
    patient_id: int,
    patient_update: PatientUpdate,
    current_user: User = Depends(get_current_doctor),
    session: Session = Depends(get_session),
):
    """
    Update a patient.
    """

    patient = session.get(Patient, patient_id)

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # Only assigned doctor or admin can update
    if (
        current_user.role != "admin"
        and patient.doctor_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="You can only update your own patients"
        )

    updates = patient_update.dict(exclude_unset=True)

    for key, value in updates.items():
        setattr(patient, key, value)

    patient.updated_at = datetime.utcnow()

    session.add(patient)
    session.commit()
    session.refresh(patient)

    return patient


@app.delete("/patients/{patient_id}")
def delete_patient(
    patient_id: int,
    admin: User = Depends(get_current_admin),
    session: Session = Depends(get_session),
):
    """
    Delete a patient (Admin only).
    """

    patient = session.get(Patient, patient_id)

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    session.delete(patient)
    session.commit()

    return {
        "message": "Patient record deleted"
    }


# ============================================================
# ADMIN USER MANAGEMENT
# ============================================================

@app.get("/users", response_model=list[UserResponse])
def list_users(
    admin: User = Depends(get_current_admin),
    session: Session = Depends(get_session),
):
    """
    List all users (Admin only).
    """

    return session.exec(select(User)).all()


@app.get("/users/{user_id}", response_model=UserResponse)
def get_user(
    user_id: int,
    admin: User = Depends(get_current_admin),
    session: Session = Depends(get_session),
):
    """
    Get one user (Admin only).
    """

    user = session.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    return user


@app.patch("/users/{user_id}/role")
def update_user_role(
    user_id: int,
    new_role: str,
    admin: User = Depends(get_current_admin),
    session: Session = Depends(get_session),
):
    """
    Change a user's role.
    """

    if new_role not in [
        "admin",
        "doctor",
        "receptionist",
    ]:
        raise HTTPException(
            status_code=400,
            detail="Invalid role"
        )

    user = session.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.id == admin.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot change your own role"
        )

    user.role = new_role

    session.commit()
    session.refresh(user)

    return {
        "message": f"User {user.username} role updated to {new_role}"
    }


@app.patch("/users/{user_id}/activate")
def toggle_user_activation(
    user_id: int,
    activate: bool,
    admin: User = Depends(get_current_admin),
    session: Session = Depends(get_session),
):
    """
    Activate or deactivate a user.
    """

    user = session.get(User, user_id)

    if not user:
        raise HTTPException(
            status_code=404,
            detail="User not found"
        )

    if user.id == admin.id:
        raise HTTPException(
            status_code=400,
            detail="You cannot deactivate yourself"
        )

    user.is_active = activate

    session.commit()
    session.refresh(user)

    return {
        "message": f"User {user.username} activation set to {activate}"
    }
