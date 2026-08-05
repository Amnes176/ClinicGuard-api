# 🏥 ClinicGuard API

ClinicGuard API is a secure RESTful backend for managing patients, users, and authentication in a healthcare environment. It is built using **FastAPI**, **SQLModel**, and **JWT Authentication**, with role-based access control and rate limiting.

---

## Features

### Authentication
- User registration
- User login with JWT authentication
- Password hashing
- Token-based authorization
- User activation/deactivation

### Patient Management
- Create patient records
- View all patients
- Search patients
- Get patient details
- Update patient records
- Delete patient records
- Claim unassigned patients

### User Management
- List users
- View user details
- Change user roles
- Activate/deactivate users

### Security
- JWT Authentication
- Password hashing
- Role-Based Access Control (RBAC)
- Rate Limiting
- Audit Logging
- Protected endpoints

---

# Technologies Used

- FastAPI
- SQLModel
- PostgreSQL
- JWT Authentication
- SlowAPI
- Pydantic
- Uvicorn
- Python 3.12+

---

# Project Structure

```
clinicguard-api/
│
├── auth.py
├── main.py
├── database/
│   └── session.py
│
├── models/
│   ├── user.py
│   ├── patient.py
│   └── audit_log.py
│
├── requirements.txt
└── README.md
```

---

# Installation

## Clone the repository

```bash
git clone https://github.com/yourusername/clinicguard-api.git
cd clinicguard-api
```

---

## Create a virtual environment

Windows

```bash
python -m venv .venv
```

Activate

```bash
.venv\Scripts\activate
```

Linux / macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

## Install dependencies

```bash
pip install -r requirements.txt
```

---

## Configure Environment Variables

Create a `.env` file.

Example:

```env
DATABASE_URL=postgresql://postgres:password@localhost/clinicguard
SECRET_KEY=your-secret-key
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

---

## Run the application

```bash
uvicorn main:app --reload
```

Server will start at

```
http://127.0.0.1:8000
```

---

# API Documentation

FastAPI automatically generates documentation.

Swagger UI

```
http://127.0.0.1:8000/docs
```

ReDoc

```
http://127.0.0.1:8000/redoc
```

---

# Authentication

Login using

```
POST /login
```

Example response

```json
{
  "access_token": "...",
  "token_type": "bearer",
  "expires_in": 1800,
  "username": "doctor1",
  "role": "doctor"
}
```

Use the token in the Authorization header

```
Authorization: Bearer YOUR_TOKEN
```

---

# User Roles

- Admin
- Doctor
- Receptionist

Permissions are enforced throughout the API.

---

# Main Endpoints

## Authentication

| Method | Endpoint |
|---------|----------|
| POST | /register |
| POST | /login |

---

## Patients

| Method | Endpoint |
|---------|----------|
| POST | /patients |
| GET | /patients |
| GET | /patients/{id} |
| GET | /patients/search |
| GET | /patients/unassigned |
| PATCH | /patients/{id} |
| PATCH | /patients/{id}/claim |
| DELETE | /patients/{id} |

---

## Users

| Method | Endpoint |
|---------|----------|
| GET | /users |
| GET | /users/{id} |
| PATCH | /users/{id}/role |
| PATCH | /users/{id}/activate |

---

# Security Features

- Password hashing
- JWT authentication
- Role-based authorization
- Rate limiting
- Audit logs
- Protected routes

---

# Rate Limits

Example limits include:

- Register: **5 requests/minute**
- Login: **5 requests/minute**
- List Patients: **30 requests/minute**
- Search Patients: **20 requests/minute**
- Create Patient: **20 requests/hour**

---

# Future Improvements

- Two-Factor Authentication (2FA)
- Password Reset via Email
- Email Verification
- Refresh Tokens
- Docker Deployment
- CI/CD Pipeline
- Unit & Integration Tests

---

# License

This project is licensed under the MIT License.

---

# Author

**Chris B. Ndei**

Bachelor of Business Information Technology (BBIT)

Dedan Kimathi University of Technology
