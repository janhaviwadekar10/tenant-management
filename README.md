# Tenant Management System

A full-stack tenant management application: React frontend, Flask/MySQL backend.

### Features
- **Frontend**: React application with dashboard, tenant management, late fees, and payment plans
- **Backend**: Flask API backed by a MySQL schema for tenants, leases, payments, and maintenance

## Setup

### 1. Database
Import the schema (and optionally sample data) into MySQL:
```bash
mysql -u root -p < database/schema.sql
mysql -u root -p tenant_management < database/sample_data.sql
```

### 2. Backend
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env   # then fill in your MySQL credentials
python app.py
```
The API runs at [http://localhost:5000](http://localhost:5000).

### 3. Frontend
```bash
cd frontend
npm install
npm start
```
Open [http://localhost:3000](http://localhost:3000) to view it in your browser.

This project was bootstrapped with [Create React App](https://github.com/facebook/create-react-app).
