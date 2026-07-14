-- ============================================================
-- Rental Property & Tenant Management System
-- Schema v2 — cleaned, TenantID replaces SSN as PK
-- ============================================================

CREATE DATABASE IF NOT EXISTS tenant_management;
USE tenant_management;

-- ── Tenant ───────────────────────────────────────────────────
CREATE TABLE Tenant (
    TenantID  INT           NOT NULL AUTO_INCREMENT,
    SSN       CHAR(9)       NOT NULL,
    Email     VARCHAR(100)  NOT NULL,
    Name      VARCHAR(100)  NOT NULL,
    PRIMARY KEY (TenantID),
    UNIQUE KEY uq_tenant_ssn   (SSN),
    UNIQUE KEY uq_tenant_email (Email)
);

-- ── Tenant_Phone ─────────────────────────────────────────────
CREATE TABLE Tenant_Phone (
    TenantID    INT          NOT NULL,
    PhoneNumber VARCHAR(20)  NOT NULL,
    PRIMARY KEY (TenantID, PhoneNumber),
    FOREIGN KEY (TenantID) REFERENCES Tenant(TenantID)
        ON UPDATE CASCADE
        ON DELETE CASCADE
);

-- ── Unit ─────────────────────────────────────────────────────
CREATE TABLE Unit (
    UnitID     INT           NOT NULL AUTO_INCREMENT,
    SquareFeet INT           NOT NULL,
    Street     VARCHAR(100)  NOT NULL,
    City       VARCHAR(100)  NOT NULL,
    State      CHAR(2)       NOT NULL,
    Zipcode    VARCHAR(10)   NOT NULL,
    PRIMARY KEY (UnitID)
);

-- ── Lease ────────────────────────────────────────────────────
CREATE TABLE Lease (
    LeaseID         INT           NOT NULL AUTO_INCREMENT,
    Term            VARCHAR(50)   NOT NULL,
    SecurityDeposit DECIMAL(10,2) NOT NULL DEFAULT 0.00,
    LeaseType       VARCHAR(50)   NOT NULL,
    ActiveStatus    VARCHAR(20)   NOT NULL DEFAULT 'Active',
    UnitID          INT           NOT NULL,
    PRIMARY KEY (LeaseID),
    FOREIGN KEY (UnitID) REFERENCES Unit(UnitID)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

-- ── Holds (Tenant <-> Lease) ─────────────────────────────────
CREATE TABLE Holds (
    LeaseID  INT NOT NULL,
    TenantID INT NOT NULL,
    PRIMARY KEY (LeaseID),
    FOREIGN KEY (LeaseID)  REFERENCES Lease(LeaseID)  ON DELETE CASCADE,
    FOREIGN KEY (TenantID) REFERENCES Tenant(TenantID) ON DELETE CASCADE
);

-- ── InvoicePayment ───────────────────────────────────────────
CREATE TABLE InvoicePayment (
    InvoiceNumber      INT           NOT NULL AUTO_INCREMENT,
    InvoiceDate        DATE          NOT NULL,
    DueDate            DATE          NOT NULL,
    Amount             DECIMAL(10,2) NOT NULL,
    InvoiceDescription VARCHAR(255)  NOT NULL,
    PaidStatus         VARCHAR(20)   NOT NULL DEFAULT 'Unpaid',
    PRIMARY KEY (InvoiceNumber)
);

-- ── HasPayment (Lease <-> Invoice) ───────────────────────────
CREATE TABLE HasPayment (
    InvoiceNumber INT NOT NULL,
    LeaseID       INT NOT NULL,
    PRIMARY KEY (InvoiceNumber),
    FOREIGN KEY (InvoiceNumber) REFERENCES InvoicePayment(InvoiceNumber) ON DELETE CASCADE,
    FOREIGN KEY (LeaseID)       REFERENCES Lease(LeaseID) ON DELETE CASCADE
);

-- ── ServiceRequest ───────────────────────────────────────────
CREATE TABLE ServiceRequest (
    LeaseID            INT           NOT NULL,
    RequestID          INT           NOT NULL,
    RequestStatus      VARCHAR(20)   NOT NULL DEFAULT 'Open',
    RequestDate        DATE          NOT NULL,
    RequestDescription VARCHAR(255)  NOT NULL,
    PRIMARY KEY (LeaseID, RequestID),
    FOREIGN KEY (LeaseID) REFERENCES Lease(LeaseID) ON DELETE CASCADE
);

-- ── Covers (Lease <-> Unit) ──────────────────────────────────
CREATE TABLE Covers (
    LeaseID INT NOT NULL,
    UnitID  INT NOT NULL,
    PRIMARY KEY (LeaseID),
    FOREIGN KEY (LeaseID) REFERENCES Lease(LeaseID) ON DELETE CASCADE,
    FOREIGN KEY (UnitID)  REFERENCES Unit(UnitID)   ON DELETE CASCADE
);

-- ── Late Fee Management ──────────────────────────────────────
CREATE TABLE LateFeePolicy (
    PolicyID        INT           NOT NULL AUTO_INCREMENT,
    GracePeriodDays INT           NOT NULL DEFAULT 5,
    FlatLateFee     DECIMAL(10,2) NOT NULL DEFAULT 50.00,
    CreatedAt       TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (PolicyID)
);

CREATE TABLE LateFeeAssessment (
    AssessmentID   INT           NOT NULL AUTO_INCREMENT,
    InvoiceNumber  INT           NOT NULL,
    AssessmentDate DATE          NOT NULL,
    CalculatedFee  DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (AssessmentID),
    FOREIGN KEY (InvoiceNumber) REFERENCES InvoicePayment(InvoiceNumber)
        ON UPDATE CASCADE
        ON DELETE CASCADE
);

-- ── Indexes for common query patterns ────────────────────────
CREATE INDEX idx_lease_status  ON Lease(ActiveStatus);
CREATE INDEX idx_invoice_paid  ON InvoicePayment(PaidStatus, DueDate);
CREATE INDEX idx_sr_status     ON ServiceRequest(RequestStatus);
