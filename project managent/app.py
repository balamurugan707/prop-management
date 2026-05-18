from flask import Flask, render_template, request, jsonify
from database import get_db, init_db

app = Flask(__name__)

# ── Page Routes ──────────────────────────────────────────────────────────────

@app.route('/')
def dashboard():
    return render_template('dashboard.html')

@app.route('/properties')
def properties():
    return render_template('properties.html')

@app.route('/tenants')
def tenants():
    return render_template('tenants.html')

@app.route('/maintenance')
def maintenance():
    return render_template('maintenance.html')

@app.route('/payments')
def payments():
    return render_template('payments.html')

# ── Dashboard API ─────────────────────────────────────────────────────────────

@app.route('/api/dashboard/stats')
def dashboard_stats():
    db = get_db()
    total_properties = db.execute('SELECT COUNT(*) as c FROM properties').fetchone()['c']
    total_units      = db.execute('SELECT COALESCE(SUM(total_units),0) as s FROM properties').fetchone()['s']
    occupied_units   = db.execute('SELECT COALESCE(SUM(occupied_units),0) as s FROM properties').fetchone()['s']
    open_mx          = db.execute("SELECT COUNT(*) as c FROM maintenance_requests WHERE status != 'completed'").fetchone()['c']
    monthly_rev      = db.execute(
        "SELECT COALESCE(SUM(amount),0) as s FROM payments WHERE status='paid' AND strftime('%Y-%m',payment_date)=strftime('%Y-%m','now')"
    ).fetchone()['s']
    mx_stats = db.execute('SELECT status, COUNT(*) as count FROM maintenance_requests GROUP BY status').fetchall()
    recent_pay = db.execute('''
        SELECT py.*, t.name as tenant_name, p.name as property_name
        FROM payments py
        LEFT JOIN tenants t ON py.tenant_id = t.id
        LEFT JOIN properties p ON py.property_id = p.id
        ORDER BY py.created_at DESC LIMIT 8
    ''').fetchall()
    monthly_trend = db.execute('''
        SELECT strftime('%Y-%m', payment_date) as month, COALESCE(SUM(amount),0) as total
        FROM payments WHERE status='paid' AND payment_date IS NOT NULL
        GROUP BY month ORDER BY month DESC LIMIT 6
    ''').fetchall()
    db.close()
    return jsonify({
        'total_properties': total_properties,
        'total_units': total_units,
        'occupied_units': occupied_units,
        'vacancy_rate': round((total_units - occupied_units) / total_units * 100, 1) if total_units else 0,
        'open_maintenance': open_mx,
        'monthly_revenue': monthly_rev,
        'maintenance_stats': [dict(r) for r in mx_stats],
        'recent_payments': [dict(r) for r in recent_pay],
        'monthly_trend': [dict(r) for r in reversed(monthly_trend)],
    })

# ── Properties CRUD ───────────────────────────────────────────────────────────

@app.route('/api/properties', methods=['GET', 'POST'])
def api_properties():
    db = get_db()
    if request.method == 'GET':
        s = request.args.get('search', '')
        t = request.args.get('type', '')
        st = request.args.get('status', '')
        q = 'SELECT * FROM properties WHERE 1=1'
        params = []
        if s:
            q += ' AND (name LIKE ? OR address LIKE ? OR city LIKE ?)'
            params += [f'%{s}%', f'%{s}%', f'%{s}%']
        if t:
            q += ' AND type=?'; params.append(t)
        if st:
            q += ' AND status=?'; params.append(st)
        q += ' ORDER BY created_at DESC'
        rows = db.execute(q, params).fetchall()
        db.close()
        return jsonify([dict(r) for r in rows])
    data = request.json
    cur = db.cursor()
    cur.execute('''INSERT INTO properties (name,address,city,type,status,total_units,occupied_units,rent_amount,description)
                   VALUES (:name,:address,:city,:type,:status,:total_units,:occupied_units,:rent_amount,:description)''', data)
    db.commit()
    row = db.execute('SELECT * FROM properties WHERE id=?', (cur.lastrowid,)).fetchone()
    db.close()
    return jsonify(dict(row)), 201

@app.route('/api/properties/<int:pid>', methods=['GET', 'PUT', 'DELETE'])
def api_property(pid):
    db = get_db()
    if request.method == 'GET':
        row = db.execute('SELECT * FROM properties WHERE id=?', (pid,)).fetchone()
        tenants = db.execute('SELECT * FROM tenants WHERE property_id=? AND status="active"', (pid,)).fetchall()
        db.close()
        if not row: return jsonify({'error': 'Not found'}), 404
        r = dict(row); r['tenants'] = [dict(t) for t in tenants]
        return jsonify(r)
    if request.method == 'PUT':
        d = request.json; d['id'] = pid
        db.execute('''UPDATE properties SET name=:name,address=:address,city=:city,type=:type,
                      status=:status,total_units=:total_units,occupied_units=:occupied_units,
                      rent_amount=:rent_amount,description=:description WHERE id=:id''', d)
        db.commit()
        row = db.execute('SELECT * FROM properties WHERE id=?', (pid,)).fetchone()
        db.close(); return jsonify(dict(row))
    db.execute('DELETE FROM properties WHERE id=?', (pid,))
    db.commit(); db.close()
    return jsonify({'success': True})

# ── Tenants CRUD ──────────────────────────────────────────────────────────────

@app.route('/api/tenants', methods=['GET', 'POST'])
def api_tenants():
    db = get_db()
    if request.method == 'GET':
        s = request.args.get('search', '')
        st = request.args.get('status', '')
        q = '''SELECT t.*, p.name as property_name FROM tenants t
               LEFT JOIN properties p ON t.property_id=p.id WHERE 1=1'''
        params = []
        if s:
            q += ' AND (t.name LIKE ? OR t.email LIKE ? OR t.phone LIKE ?)'
            params += [f'%{s}%', f'%{s}%', f'%{s}%']
        if st:
            q += ' AND t.status=?'; params.append(st)
        q += ' ORDER BY t.created_at DESC'
        rows = db.execute(q, params).fetchall()
        db.close(); return jsonify([dict(r) for r in rows])
    data = request.json; cur = db.cursor()
    cur.execute('''INSERT INTO tenants (name,email,phone,property_id,unit,lease_start,lease_end,status)
                   VALUES (:name,:email,:phone,:property_id,:unit,:lease_start,:lease_end,:status)''', data)
    db.commit()
    row = db.execute('''SELECT t.*, p.name as property_name FROM tenants t
                        LEFT JOIN properties p ON t.property_id=p.id WHERE t.id=?''', (cur.lastrowid,)).fetchone()
    db.close(); return jsonify(dict(row)), 201

@app.route('/api/tenants/<int:tid>', methods=['GET', 'PUT', 'DELETE'])
def api_tenant(tid):
    db = get_db()
    if request.method == 'GET':
        row = db.execute('''SELECT t.*, p.name as property_name FROM tenants t
                            LEFT JOIN properties p ON t.property_id=p.id WHERE t.id=?''', (tid,)).fetchone()
        db.close()
        if not row: return jsonify({'error': 'Not found'}), 404
        return jsonify(dict(row))
    if request.method == 'PUT':
        d = request.json; d['id'] = tid
        db.execute('''UPDATE tenants SET name=:name,email=:email,phone=:phone,property_id=:property_id,
                      unit=:unit,lease_start=:lease_start,lease_end=:lease_end,status=:status WHERE id=:id''', d)
        db.commit()
        row = db.execute('''SELECT t.*, p.name as property_name FROM tenants t
                            LEFT JOIN properties p ON t.property_id=p.id WHERE t.id=?''', (tid,)).fetchone()
        db.close(); return jsonify(dict(row))
    db.execute('DELETE FROM tenants WHERE id=?', (tid,))
    db.commit(); db.close(); return jsonify({'success': True})

# ── Maintenance CRUD ──────────────────────────────────────────────────────────

@app.route('/api/maintenance', methods=['GET', 'POST'])
def api_maintenance():
    db = get_db()
    if request.method == 'GET':
        st = request.args.get('status', '')
        pr = request.args.get('priority', '')
        q = '''SELECT m.*, p.name as property_name, t.name as tenant_name
               FROM maintenance_requests m
               LEFT JOIN properties p ON m.property_id=p.id
               LEFT JOIN tenants t ON m.tenant_id=t.id WHERE 1=1'''
        params = []
        if st: q += ' AND m.status=?'; params.append(st)
        if pr: q += ' AND m.priority=?'; params.append(pr)
        q += ' ORDER BY m.created_at DESC'
        rows = db.execute(q, params).fetchall()
        db.close(); return jsonify([dict(r) for r in rows])
    data = request.json; cur = db.cursor()
    cur.execute('''INSERT INTO maintenance_requests (title,description,property_id,tenant_id,priority,status)
                   VALUES (:title,:description,:property_id,:tenant_id,:priority,:status)''', data)
    db.commit()
    row = db.execute('''SELECT m.*, p.name as property_name, t.name as tenant_name
                        FROM maintenance_requests m
                        LEFT JOIN properties p ON m.property_id=p.id
                        LEFT JOIN tenants t ON m.tenant_id=t.id WHERE m.id=?''', (cur.lastrowid,)).fetchone()
    db.close(); return jsonify(dict(row)), 201

@app.route('/api/maintenance/<int:mid>', methods=['PUT', 'DELETE'])
def api_maintenance_item(mid):
    db = get_db()
    if request.method == 'PUT':
        d = request.json; d['id'] = mid
        db.execute('''UPDATE maintenance_requests SET title=:title,description=:description,
                      property_id=:property_id,tenant_id=:tenant_id,priority=:priority,
                      status=:status,updated_at=CURRENT_TIMESTAMP WHERE id=:id''', d)
        db.commit()
        row = db.execute('''SELECT m.*, p.name as property_name, t.name as tenant_name
                            FROM maintenance_requests m
                            LEFT JOIN properties p ON m.property_id=p.id
                            LEFT JOIN tenants t ON m.tenant_id=t.id WHERE m.id=?''', (mid,)).fetchone()
        db.close(); return jsonify(dict(row))
    db.execute('DELETE FROM maintenance_requests WHERE id=?', (mid,))
    db.commit(); db.close(); return jsonify({'success': True})

# ── Payments CRUD ─────────────────────────────────────────────────────────────

@app.route('/api/payments', methods=['GET', 'POST'])
def api_payments():
    db = get_db()
    if request.method == 'GET':
        st = request.args.get('status', '')
        tp = request.args.get('type', '')
        q = '''SELECT py.*, t.name as tenant_name, p.name as property_name
               FROM payments py
               LEFT JOIN tenants t ON py.tenant_id=t.id
               LEFT JOIN properties p ON py.property_id=p.id WHERE 1=1'''
        params = []
        if st: q += ' AND py.status=?'; params.append(st)
        if tp: q += ' AND py.type=?'; params.append(tp)
        q += ' ORDER BY py.created_at DESC'
        rows = db.execute(q, params).fetchall()
        db.close(); return jsonify([dict(r) for r in rows])
    data = request.json; cur = db.cursor()
    cur.execute('''INSERT INTO payments (tenant_id,property_id,amount,payment_date,due_date,type,status,notes)
                   VALUES (:tenant_id,:property_id,:amount,:payment_date,:due_date,:type,:status,:notes)''', data)
    db.commit()
    row = db.execute('''SELECT py.*, t.name as tenant_name, p.name as property_name
                        FROM payments py LEFT JOIN tenants t ON py.tenant_id=t.id
                        LEFT JOIN properties p ON py.property_id=p.id WHERE py.id=?''', (cur.lastrowid,)).fetchone()
    db.close(); return jsonify(dict(row)), 201

@app.route('/api/payments/<int:pyid>', methods=['PUT', 'DELETE'])
def api_payment(pyid):
    db = get_db()
    if request.method == 'PUT':
        d = request.json; d['id'] = pyid
        db.execute('''UPDATE payments SET tenant_id=:tenant_id,property_id=:property_id,amount=:amount,
                      payment_date=:payment_date,due_date=:due_date,type=:type,status=:status,
                      notes=:notes WHERE id=:id''', d)
        db.commit()
        row = db.execute('''SELECT py.*, t.name as tenant_name, p.name as property_name
                            FROM payments py LEFT JOIN tenants t ON py.tenant_id=t.id
                            LEFT JOIN properties p ON py.property_id=p.id WHERE py.id=?''', (pyid,)).fetchone()
        db.close(); return jsonify(dict(row))
    db.execute('DELETE FROM payments WHERE id=?', (pyid,))
    db.commit(); db.close(); return jsonify({'success': True})

# ── Helper Lists ──────────────────────────────────────────────────────────────

@app.route('/api/properties/list')
def properties_list():
    db = get_db()
    rows = db.execute('SELECT id, name FROM properties ORDER BY name').fetchall()
    db.close(); return jsonify([dict(r) for r in rows])

@app.route('/api/tenants/list')
def tenants_list():
    db = get_db()
    rows = db.execute('SELECT id, name FROM tenants ORDER BY name').fetchall()
    db.close(); return jsonify([dict(r) for r in rows])

# ─────────────────────────────────────────────────────────────────────────────

if __name__ == '__main__':
    init_db()
    app.run(debug=True)
