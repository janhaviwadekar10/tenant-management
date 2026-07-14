# 🏠 Rental Property & Tenant Management System

A full-stack property management platform built with React and Flask/MySQL, automating tenant billing, lease management, and maintenance request tracking.

---

## Features

- Tenant CRUD — add, update, search, and remove tenants
- Lease management — create, edit, and terminate leases with linked unit addresses
- Automated late fee billing — configurable grace period + flat fee, runs nightly
- Maintenance requests — open, track, and close service requests per lease
- Invoice payment history — full audit trail per lease

---

## Tech Stack

| Layer | Tech |
|-------|------|
| Frontend | React, Tailwind CSS |
| Backend | Python, Flask, Flask-CORS |
| Database | MySQL with normalized relational schema |
| Auth/Config | Environment variables via `.env` |

---

## Architecture

```
React Frontend (port 3000)
        │
        ▼
Flask REST API (port 5000)
        │
        ▼
MySQL Database — tenant_management
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/tenants` | List all tenants (search supported) |
| POST | `/tenants` | Create a tenant |
| PUT | `/tenants/:id` | Update tenant name/email |
| DELETE | `/tenants/:id` | Remove a tenant |
| GET | `/tenants/:id/details` | Full profile with leases + units |
| POST | `/tenants/:id/leases` | Create a lease for a tenant |
| PUT | `/leases/:id` | Update lease + unit details |
| DELETE | `/leases/:id` | Delete a lease and child records |
| GET | `/late-fee-policy` | Get current late fee policy |
| PUT | `/late-fee-policy` | Update grace period + flat fee |
| POST | `/late-fees/run` | Trigger late fee processing |
| GET | `/late-fees` | View all late fee assessments |
| GET | `/health` | API health check |

---

## Quickstart

```bash
# 1. Set up database
mysql -u root -p < database/schema.sql
mysql -u root -p tenant_management < database/sample_data.sql

# 2. Configure environment
cp backend/.env.example backend/.env
# Edit .env with your MySQL credentials

# 3. Start backend
cd backend
pip install -r requirements.txt
python app.py

# 4. Start frontend
cd frontend
npm install
npm start
```

---

## Database Schema

Key design decisions:
- `TenantID` (auto-increment INT) is the primary key — SSN stored as a unique indexed field, never exposed in list endpoints
- Connection pooling via `mysql.connector.pooling` for production-grade performance
- Cascading deletes ensure referential integrity across Lease → ServiceRequest, HasPayment, Holds
- `LateFeePolicy` keeps history of policy changes rather than overwriting

---

## Resume Bullets

> *"Built a full-stack rental property management system using React, Flask, and MySQL, featuring automated late-fee billing via SQL triggers and scheduled jobs, dynamic tenant ledger updates, and a normalized relational schema with cascading FK constraints."*

> *"Implemented a connection-pooled Flask REST API with 12 endpoints, SSN input validation, structured logging, and environment-based configuration — serving a React frontend with Tailwind CSS."*
