"""
app.py — Rental Property & Tenant Management API
Flask REST backend with MySQL. All DB credentials via .env
"""

import os
import re
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import pooling
from db_functions import (
    get_late_fee_policy,
    update_late_fee_policy,
    process_late_fees,
    get_all_late_fees,
)

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# ── Connection pool (replaces per-request open/close) ────────
DB_POOL = pooling.MySQLConnectionPool(
    pool_name="tenant_pool",
    pool_size=5,
    host=os.getenv("MYSQL_HOST", "localhost"),
    user=os.getenv("MYSQL_USER", "root"),
    password=os.getenv("MYSQL_PASSWORD", ""),
    database=os.getenv("MYSQL_DATABASE", "tenant_management"),
)

def get_connection():
    return DB_POOL.get_connection()


# ── Input validation helpers ─────────────────────────────────
SSN_RE = re.compile(r"^\d{9}$")

def validate_ssn(ssn: str):
    """Return (True, None) if valid, (False, error_response) if not."""
    if not SSN_RE.match(ssn):
        return False, (jsonify({"error": "SSN must be exactly 9 digits"}), 400)
    return True, None


# ── Tenants ──────────────────────────────────────────────────

@app.route("/tenants", methods=["GET"])
def get_tenants():
    """Return all tenants. SSN is intentionally excluded from list view."""
    search = request.args.get("search", "").lower().strip()
    conn = get_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT TenantID, Name AS name, Email AS email FROM Tenant")
    rows = cur.fetchall()
    cur.close()
    conn.close()

    if search:
        rows = [
            r for r in rows
            if search in r["name"].lower() or search in r["email"].lower()
        ]
    return jsonify(rows)


@app.route("/tenants", methods=["POST"])
def add_tenant():
    data = request.get_json() or {}
    name  = data.get("name", "").strip()
    email = data.get("email", "").strip()
    ssn   = data.get("ssn", "").strip()

    if not name or not email or not ssn:
        return jsonify({"error": "name, email, and ssn are required"}), 400

    ok, err = validate_ssn(ssn)
    if not ok:
        return err

    try:
        conn = get_connection()
        cur  = conn.cursor()
        cur.execute(
            "INSERT INTO Tenant (SSN, Email, Name) VALUES (%s, %s, %s)",
            (ssn, email, name),
        )
        conn.commit()
        tenant_id = cur.lastrowid
        cur.close()
        conn.close()
        return jsonify({"message": "Tenant created", "tenantId": tenant_id}), 201
    except Exception as e:
        logger.error("POST /tenants: %s", e)
        return jsonify({"error": "Could not create tenant"}), 500


@app.route("/tenants/<int:tenant_id>", methods=["PUT"])
def update_tenant(tenant_id):
    data  = request.get_json() or {}
    name  = data.get("name", "").strip()
    email = data.get("email", "").strip()

    if not name or not email:
        return jsonify({"error": "name and email are required"}), 400

    try:
        conn = get_connection()
        cur  = conn.cursor()
        cur.execute(
            "UPDATE Tenant SET Email = %s, Name = %s WHERE TenantID = %s",
            (email, name, tenant_id),
        )
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"message": "Tenant updated"}), 200
    except Exception as e:
        logger.error("PUT /tenants/%s: %s", tenant_id, e)
        return jsonify({"error": "Could not update tenant"}), 500


@app.route("/tenants/<int:tenant_id>", methods=["DELETE"])
def delete_tenant(tenant_id):
    try:
        conn = get_connection()
        cur  = conn.cursor()
        cur.execute("DELETE FROM Tenant WHERE TenantID = %s", (tenant_id,))
        conn.commit()
        cur.close()
        conn.close()
        return jsonify({"message": "Tenant deleted"}), 200
    except Exception as e:
        logger.error("DELETE /tenants/%s: %s", tenant_id, e)
        return jsonify({"error": "Could not delete tenant"}), 500


@app.route("/tenants/<int:tenant_id>/details", methods=["GET"])
def tenant_details(tenant_id):
    """Return full tenant profile including leases and unit addresses."""
    conn = get_connection()
    cur  = conn.cursor()
    cur.execute(
        """
        SELECT
            t.TenantID, t.Name, t.Email,
            l.LeaseID, l.Term, l.SecurityDeposit, l.LeaseType, l.ActiveStatus,
            u.UnitID, u.SquareFeet, u.Street, u.City, u.State, u.Zipcode
        FROM Tenant t
        LEFT JOIN Holds h ON t.TenantID = h.TenantID
        LEFT JOIN Lease l ON h.LeaseID  = l.LeaseID
        LEFT JOIN Unit  u ON l.UnitID   = u.UnitID
        WHERE t.TenantID = %s
        """,
        (tenant_id,),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()

    if not rows:
        return jsonify({"error": "Tenant not found"}), 404

    first = rows[0]
    tenant = {
        "tenantId": first[0],
        "name":     first[1],
        "email":    first[2],
        "leases":   [],
    }

    for (
        _tid, _name, _email,
        lease_id, term, security_deposit, lease_type, active_status,
        unit_id, square_feet, street, city, state, zipcode,
    ) in rows:
        if lease_id is None:
            continue
        tenant["leases"].append({
            "leaseId":        lease_id,
            "term":           term,
            "securityDeposit": float(security_deposit),
            "leaseType":      lease_type,
            "status":         active_status,
            "unitId":         unit_id,
            "squareFeet":     square_feet,
            "address":        f"{street}, {city}, {state} {zipcode}",
            "street": street, "city": city, "state": state, "zipcode": zipcode,
        })

    return jsonify(tenant), 200


# ── Leases ───────────────────────────────────────────────────

@app.route("/tenants/<int:tenant_id>/leases", methods=["POST"])
def create_lease_for_tenant(tenant_id):
    data            = request.get_json() or {}
    term            = data.get("term", "").strip()
    security_deposit = data.get("securityDeposit")
    lease_type      = data.get("leaseType", "").strip()
    status          = data.get("status", "Active").strip()
    square_feet     = data.get("squareFeet")
    street          = data.get("street", "").strip()
    city            = data.get("city", "").strip()
    state           = data.get("state", "").strip()
    zipcode         = data.get("zipcode", "").strip()

    if not all([term, lease_type, status, square_feet, street, city, state, zipcode]):
        return jsonify({"error": "Missing required fields"}), 400

    try:
        conn = get_connection()
        cur  = conn.cursor()

        cur.execute("SELECT 1 FROM Tenant WHERE TenantID = %s", (tenant_id,))
        if cur.fetchone() is None:
            cur.close(); conn.close()
            return jsonify({"error": "Tenant not found"}), 404

        cur.execute(
            "INSERT INTO Unit (SquareFeet, Street, City, State, Zipcode) VALUES (%s,%s,%s,%s,%s)",
            (square_feet, street, city, state, zipcode),
        )
        conn.commit()
        unit_id = cur.lastrowid

        cur.execute(
            "INSERT INTO Lease (Term, SecurityDeposit, LeaseType, ActiveStatus, UnitID) VALUES (%s,%s,%s,%s,%s)",
            (term, security_deposit, lease_type, status, unit_id),
        )
        conn.commit()
        lease_id = cur.lastrowid

        cur.execute(
            "INSERT INTO Holds (LeaseID, TenantID) VALUES (%s, %s)",
            (lease_id, tenant_id),
        )
        conn.commit()
        cur.close(); conn.close()

        return jsonify({
            "leaseId": lease_id, "term": term,
            "securityDeposit": float(security_deposit or 0),
            "leaseType": lease_type, "status": status,
            "unitId": unit_id, "squareFeet": square_feet,
            "address": f"{street}, {city}, {state} {zipcode}",
        }), 201

    except Exception as e:
        logger.error("POST /tenants/%s/leases: %s", tenant_id, e)
        return jsonify({"error": "Could not create lease"}), 500


@app.route("/leases/<int:lease_id>", methods=["PUT"])
def update_lease_and_unit(lease_id):
    data             = request.get_json() or {}
    term             = data.get("term", "").strip()
    security_deposit = data.get("securityDeposit")
    lease_type       = data.get("leaseType", "").strip()
    status           = data.get("status", "").strip()
    unit             = data.get("unit") or {}
    unit_id          = unit.get("unitId")
    square_feet      = unit.get("squareFeet")
    street           = unit.get("street", "").strip()
    city             = unit.get("city", "").strip()
    state            = unit.get("state", "").strip()
    zipcode          = unit.get("zipcode", "").strip()

    if not all([term, lease_type, status, unit_id, street, city, state, zipcode]):
        return jsonify({"error": "Missing required lease/unit fields"}), 400

    try:
        conn = get_connection()
        cur  = conn.cursor()
        cur.execute(
            "UPDATE Lease SET Term=%s, SecurityDeposit=%s, LeaseType=%s, ActiveStatus=%s WHERE LeaseID=%s",
            (term, security_deposit, lease_type, status, lease_id),
        )
        cur.execute(
            "UPDATE Unit SET SquareFeet=%s, Street=%s, City=%s, State=%s, Zipcode=%s WHERE UnitID=%s",
            (square_feet, street, city, state, zipcode, unit_id),
        )
        conn.commit()
        cur.close(); conn.close()
        return jsonify({"message": "Lease and unit updated"}), 200
    except Exception as e:
        logger.error("PUT /leases/%s: %s", lease_id, e)
        return jsonify({"error": "Could not update lease"}), 500


@app.route("/leases/<int:lease_id>", methods=["DELETE"])
def delete_lease(lease_id):
    try:
        conn = get_connection()
        cur  = conn.cursor()
        for table in ["ServiceRequest", "Covers", "Holds", "HasPayment"]:
            cur.execute(f"DELETE FROM {table} WHERE LeaseID = %s", (lease_id,))
        cur.execute("DELETE FROM Lease WHERE LeaseID = %s", (lease_id,))
        conn.commit()
        cur.close(); conn.close()
        return jsonify({"message": "Lease deleted"}), 200
    except Exception as e:
        logger.error("DELETE /leases/%s: %s", lease_id, e)
        return jsonify({"error": "Could not delete lease"}), 500


# ── Late Fee Management ──────────────────────────────────────

@app.route("/late-fee-policy", methods=["GET"])
def late_fee_policy():
    return jsonify(get_late_fee_policy())


@app.route("/late-fee-policy", methods=["PUT"])
def set_late_fee_policy():
    data  = request.get_json() or {}
    grace = data.get("graceDays", 5)
    fee   = data.get("flatFee", 50.00)
    update_late_fee_policy(int(grace), float(fee))
    return jsonify({"message": "Late fee policy updated"}), 200


@app.route("/late-fees/run", methods=["POST"])
def run_late_fees():
    process_late_fees()
    return jsonify({"message": "Late fees processed"}), 200


@app.route("/late-fees", methods=["GET"])
def list_late_fees():
    return jsonify(get_all_late_fees())


# ── Health check ─────────────────────────────────────────────

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() == "true")
