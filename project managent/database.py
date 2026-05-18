import sqlite3
from datetime import datetime

DB_PATH = 'property_mgmt.db'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.executescript('''
        CREATE TABLE IF NOT EXISTS properties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            address TEXT NOT NULL,
            city TEXT NOT NULL,
            type TEXT NOT NULL DEFAULT 'residential',
            status TEXT DEFAULT 'available',
            total_units INTEGER DEFAULT 1,
            occupied_units INTEGER DEFAULT 0,
            rent_amount REAL NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS tenants (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            property_id INTEGER,
            unit TEXT,
            lease_start DATE,
            lease_end DATE,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (property_id) REFERENCES properties(id)
        );

        CREATE TABLE IF NOT EXISTS maintenance_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            property_id INTEGER,
            tenant_id INTEGER,
            priority TEXT DEFAULT 'medium',
            status TEXT DEFAULT 'open',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (property_id) REFERENCES properties(id),
            FOREIGN KEY (tenant_id) REFERENCES tenants(id)
        );

        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_id INTEGER,
            property_id INTEGER,
            amount REAL NOT NULL,
            payment_date DATE,
            due_date DATE NOT NULL,
            type TEXT DEFAULT 'rent',
            status TEXT DEFAULT 'pending',
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (tenant_id) REFERENCES tenants(id),
            FOREIGN KEY (property_id) REFERENCES properties(id)
        );
    ''')

    if cursor.execute('SELECT COUNT(*) FROM properties').fetchone()[0] == 0:
        seed_data(cursor)

    conn.commit()
    conn.close()

def seed_data(cursor):
    properties = [
        ('Sunset Villa', '123 Palm Avenue', 'Los Angeles', 'residential', 'occupied', 8, 6, 2500, 'Luxury residential complex with pool and gym'),
        ('Downtown Lofts', '456 Main Street', 'New York', 'commercial', 'occupied', 12, 10, 3200, 'Modern loft-style apartments in the heart of the city'),
        ('Harbor View', '789 Ocean Drive', 'Miami', 'residential', 'occupied', 6, 4, 1800, 'Stunning ocean views, pet-friendly community'),
        ('Green Park Apts', '321 Elm Street', 'Chicago', 'residential', 'available', 10, 7, 1500, 'Affordable family-friendly apartments near green park'),
        ('The Business Hub', '654 Commerce Blvd', 'Houston', 'commercial', 'occupied', 20, 15, 4500, 'Premium office spaces with full business amenities'),
        ('Mountain Retreat', '987 Pine Road', 'Denver', 'residential', 'available', 4, 2, 2200, 'Cozy mountain-view units with hiking trails nearby'),
    ]
    cursor.executemany(
        'INSERT INTO properties (name, address, city, type, status, total_units, occupied_units, rent_amount, description) VALUES (?,?,?,?,?,?,?,?,?)',
        properties
    )

    tenants = [
        ('Alice Johnson', 'alice@email.com', '555-0101', 1, 'A101', '2024-01-01', '2025-12-31', 'active'),
        ('Bob Smith', 'bob@email.com', '555-0102', 1, 'A102', '2024-02-01', '2025-12-31', 'active'),
        ('Carol Williams', 'carol@email.com', '555-0103', 2, 'B201', '2024-03-01', '2025-12-31', 'active'),
        ('David Brown', 'david@email.com', '555-0104', 2, 'B202', '2024-01-15', '2025-12-31', 'active'),
        ('Emma Davis', 'emma@email.com', '555-0105', 3, 'C301', '2024-04-01', '2025-12-31', 'active'),
        ('Frank Miller', 'frank@email.com', '555-0106', 3, 'C302', '2024-02-15', '2025-12-31', 'active'),
        ('Grace Wilson', 'grace@email.com', '555-0107', 4, 'D401', '2024-05-01', '2025-12-31', 'active'),
        ('Henry Moore', 'henry@email.com', '555-0108', 4, 'D402', '2024-03-15', '2025-12-31', 'active'),
        ('Ivy Taylor', 'ivy@email.com', '555-0109', 5, 'E501', '2024-01-01', '2025-12-31', 'active'),
        ('Jack Anderson', 'jack@email.com', '555-0110', 5, 'E502', '2024-06-01', '2025-12-31', 'active'),
    ]
    cursor.executemany(
        'INSERT INTO tenants (name, email, phone, property_id, unit, lease_start, lease_end, status) VALUES (?,?,?,?,?,?,?,?)',
        tenants
    )

    maintenance = [
        ('Leaking Faucet', 'Kitchen faucet dripping constantly', 1, 1, 'high', 'open'),
        ('AC Not Working', 'Air conditioning stopped cooling', 2, 3, 'high', 'in_progress'),
        ('Broken Window', 'Window in bedroom cracked', 3, 5, 'medium', 'open'),
        ('Elevator Malfunction', 'Elevator stuck on 3rd floor', 2, None, 'high', 'in_progress'),
        ('Paint Touch-up', 'Walls need repainting in living room', 4, 7, 'low', 'completed'),
        ('Pest Control', 'Ants in kitchen area', 1, 2, 'medium', 'open'),
        ('Plumbing Issue', 'Slow drain in bathroom', 5, 9, 'medium', 'completed'),
        ('Lock Replacement', 'Front door lock needs replacement', 3, 5, 'high', 'open'),
    ]
    cursor.executemany(
        'INSERT INTO maintenance_requests (title, description, property_id, tenant_id, priority, status) VALUES (?,?,?,?,?,?)',
        maintenance
    )

    payments = [
        (1, 1, 2500, '2026-05-01', '2026-05-01', 'rent', 'paid', 'May rent'),
        (2, 1, 2500, '2026-05-02', '2026-05-01', 'rent', 'paid', 'May rent'),
        (3, 2, 3200, '2026-05-01', '2026-05-01', 'rent', 'paid', 'May rent'),
        (4, 2, 3200, None, '2026-05-01', 'rent', 'pending', 'May rent'),
        (5, 3, 1800, '2026-05-03', '2026-05-01', 'rent', 'paid', 'May rent'),
        (6, 3, 1800, None, '2026-04-01', 'rent', 'overdue', 'April rent overdue'),
        (7, 4, 1500, '2026-05-01', '2026-05-01', 'rent', 'paid', 'May rent'),
        (8, 5, 4500, '2026-05-05', '2026-05-01', 'rent', 'paid', 'May rent'),
        (9, 6, 2200, None, '2026-05-01', 'rent', 'pending', 'May rent'),
        (10, 5, 500, '2026-04-15', '2026-04-15', 'maintenance', 'paid', 'Plumbing repair fee'),
    ]
    cursor.executemany(
        'INSERT INTO payments (tenant_id, property_id, amount, payment_date, due_date, type, status, notes) VALUES (?,?,?,?,?,?,?,?)',
        payments
    )

if __name__ == '__main__':
    init_db()
    print("Database initialized successfully.")
