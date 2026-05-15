# ############################################################
# #   SUBITUP CLONE – MAIN APPLICATION                       #
# #                                                          #
# #   📚 SECTIONS:                                           #
# #     1. SETUP & IMPORTS                                   #
# #     2. AUTHENTICATION                                    #
# #     3. DASHBOARD                                         #
# #     4. CALENDAR VIEWS (daily/weekly/monthly)             #
# #     5. SHIFT MANAGEMENT (create/edit/delete/duplicate)   #
# #     6. SUB / DROP / PICKUP                               #
# #     7. MANAGER APPROVAL                                  #
# #     8. TASKS                                             #
# #     9. TIME-OFF                                          #
# #    10. APP STARTUP                                       #
# ############################################################

# ============================================================
# SECTION 1: SETUP & IMPORTS
# ============================================================
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import (LoginManager, login_user, logout_user,
                         login_required, current_user)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta, date
import calendar as pycal

from config import Config
from models import (db, User, Shift, SubRequest,
                    Availability, TimeOffRequest, Task)

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ============================================================
# HELPER: Check if current user is a manager
# ============================================================
def is_manager():
    return current_user.is_authenticated and current_user.role == 'manager'


# ============================================================
# SECTION 2: AUTHENTICATION
# ============================================================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        new_user = User(
            username      = request.form['username'],
            email         = request.form['email'],
            password_hash = generate_password_hash(request.form['password']),
            role          = request.form.get('role', 'staff'),
            position      = request.form.get('position', '')
        )
        db.session.add(new_user)
        db.session.commit()
        flash('Account created! Please log in.')
        return redirect(url_for('login'))
    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(username=request.form['username']).first()
        if user and check_password_hash(user.password_hash, request.form['password']):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid username or password')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


# ============================================================
# SECTION 3: DASHBOARD
# ============================================================
@app.route('/')
@login_required
def dashboard():
    my_shifts = Shift.query.filter_by(assigned_user_id=current_user.id)\
                           .filter(Shift.start_time >= datetime.utcnow())\
                           .order_by(Shift.start_time).limit(5).all()
    open_shifts = Shift.query.filter_by(status='open')\
                             .filter(Shift.start_time >= datetime.utcnow())\
                             .order_by(Shift.start_time).limit(5).all()
    return render_template('dashboard.html',
                           my_shifts=my_shifts,
                           open_shifts=open_shifts)


# ============================================================
# SECTION 4: CALENDAR VIEWS
# ============================================================

# ---- 4A: DAILY VIEW ----
@app.route('/calendar/daily')
@app.route('/calendar/daily/<string:date_str>')
@login_required
def calendar_daily(date_str=None):
    if date_str:
        view_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    else:
        view_date = date.today()

    day_start = datetime.combine(view_date, datetime.min.time())
    day_end   = day_start + timedelta(days=1)

    shifts = Shift.query.filter(Shift.start_time >= day_start,
                                Shift.start_time < day_end)\
                        .order_by(Shift.start_time).all()

    prev_day = (view_date - timedelta(days=1)).isoformat()
    next_day = (view_date + timedelta(days=1)).isoformat()

    return render_template('calendar_daily.html',
                           shifts=shifts,
                           view_date=view_date,
                           prev_day=prev_day,
                           next_day=next_day,
                           is_manager=is_manager())


# ---- 4B: WEEKLY VIEW ----
@app.route('/calendar/weekly')
@app.route('/calendar/weekly/<string:date_str>')
@login_required
def calendar_weekly(date_str=None):
    if date_str:
        ref_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    else:
        ref_date = date.today()

    week_start = ref_date - timedelta(days=ref_date.weekday())
    week_end   = week_start + timedelta(days=7)

    shifts = Shift.query.filter(Shift.start_time >= datetime.combine(week_start, datetime.min.time()),
                                Shift.start_time <  datetime.combine(week_end,   datetime.min.time()))\
                        .order_by(Shift.start_time).all()

    days = []
    for i in range(7):
        d = week_start + timedelta(days=i)
        day_shifts = [s for s in shifts if s.start_time.date() == d]
        days.append({'date': d, 'shifts': day_shifts})

    prev_week = (week_start - timedelta(days=7)).isoformat()
    next_week = (week_start + timedelta(days=7)).isoformat()

    return render_template('calendar_weekly.html',
                           days=days,
                           week_start=week_start,
                           week_end=week_end - timedelta(days=1),
                           prev_week=prev_week,
                           next_week=next_week,
                           is_manager=is_manager())


# ---- 4C: MONTHLY VIEW ----
@app.route('/calendar/monthly')
@app.route('/calendar/monthly/<int:year>/<int:month>')
@login_required
def calendar_monthly(year=None, month=None):
    today = date.today()
    if not year:  year  = today.year
    if not month: month = today.month

    cal = pycal.Calendar(firstweekday=0)
    month_days = list(cal.itermonthdates(year, month))

    range_start = datetime.combine(month_days[0], datetime.min.time())
    range_end   = datetime.combine(month_days[-1] + timedelta(days=1), datetime.min.time())
    shifts = Shift.query.filter(Shift.start_time >= range_start,
                                Shift.start_time <  range_end).all()

    weeks = []
    week = []
    for d in month_days:
        day_shifts = [s for s in shifts if s.start_time.date() == d]
        week.append({'date': d, 'shifts': day_shifts, 'in_month': d.month == month})
        if len(week) == 7:
            weeks.append(week)
            week = []

    prev_month = month - 1; prev_year = year
    if prev_month < 1: prev_month = 12; prev_year -= 1
    next_month = month + 1; next_year = year
    if next_month > 12: next_month = 1; next_year += 1

    return render_template('calendar_monthly.html',
                           weeks=weeks,
                           month_name=pycal.month_name[month],
                           year=year,
                           month=month,
                           prev_year=prev_year, prev_month=prev_month,
                           next_year=next_year, next_month=next_month,
                           is_manager=is_manager())


# ============================================================
# SECTION 5: SHIFT MANAGEMENT
# ============================================================

# ---- 5A: VIEW SHIFT DETAILS ----
@app.route('/shift/<int:shift_id>')
@login_required
def shift_detail(shift_id):
    shift = Shift.query.get_or_404(shift_id)
    return render_template('shift_detail.html',
                           shift=shift,
                           is_manager=is_manager())


# ---- 5B: CREATE SHIFT ----
@app.route('/shifts/create', methods=['GET', 'POST'])
@login_required
def create_shift():
    if not is_manager():
        flash('Only managers can create shifts.')
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        new_shift = Shift(
            title            = request.form['title'],
            location         = request.form['location'],
            start_time       = datetime.fromisoformat(request.form['start_time']),
            end_time         = datetime.fromisoformat(request.form['end_time']),
            assigned_user_id = request.form.get('assigned_user_id') or None,
            notes            = request.form.get('notes', '')
        )
        db.session.add(new_shift)
        db.session.commit()
        flash('Shift created!')
        return redirect(url_for('calendar_weekly'))

    staff_list = User.query.filter_by(role='staff').all()
    return render_template('create_shift.html', users=staff_list)


# ---- 5C: EDIT SHIFT ----
@app.route('/shift/<int:shift_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_shift(shift_id):
    if not is_manager():
        flash('Only managers can edit shifts.')
        return redirect(url_for('dashboard'))

    shift = Shift.query.get_or_404(shift_id)

    if request.method == 'POST':
        shift.title            = request.form['title']
        shift.location         = request.form['location']
        shift.start_time       = datetime.fromisoformat(request.form['start_time'])
        shift.end_time         = datetime.fromisoformat(request.form['end_time'])
        shift.assigned_user_id = request.form.get('assigned_user_id') or None
        shift.notes            = request.form.get('notes', '')
        db.session.commit()
        flash('Shift updated!')
        return redirect(url_for('shift_detail', shift_id=shift.id))

    staff_list = User.query.filter_by(role='staff').all()
    return render_template('edit_shift.html', shift=shift, users=staff_list)


# ---- 5D: DELETE SHIFT ----
@app.route('/shift/<int:shift_id>/delete', methods=['POST'])
@login_required
def delete_shift(shift_id):
    if not is_manager():
        flash('Only managers can delete shifts.')
        return redirect(url_for('dashboard'))

    shift = Shift.query.get_or_404(shift_id)
    Task.query.filter_by(shift_id=shift.id).delete()
    SubRequest.query.filter_by(shift_id=shift.id).delete()
    db.session.delete(shift)
    db.session.commit()
    flash('Shift deleted.')
    return redirect(url_for('calendar_weekly'))


# ---- 5E: DUPLICATE SHIFT ----
@app.route('/shift/<int:shift_id>/duplicate', methods=['POST'])
@login_required
def duplicate_shift(shift_id):
    if not is_manager():
        flash('Only managers can duplicate shifts.')
        return redirect(url_for('dashboard'))

    original = Shift.query.get_or_404(shift_id)
    # Duplicate it 7 days later by default
    new_shift = Shift(
        title            = original.title,
        location         = original.location,
        notes            = original.notes,
        start_time       = original.start_time + timedelta(days=7),
        end_time         = original.end_time   + timedelta(days=7),
        assigned_user_id = original.assigned_user_id,
        status           = 'scheduled'
    )
    db.session.add(new_shift)
    db.session.commit()
    flash('Shift duplicated to next week!')
    return redirect(url_for('shift_detail', shift_id=new_shift.id))


# ============================================================
# SECTION 6: SUB / DROP / PICKUP
# ============================================================
@app.route('/shift/<int:shift_id>/drop', methods=['POST'])
@login_required
def drop_shift(shift_id):
    shift = Shift.query.get_or_404(shift_id)
    if shift.assigned_user_id != current_user.id:
        flash('This is not your shift.')
        return redirect(url_for('dashboard'))
    new_request = SubRequest(
        shift_id     = shift.id,
        requester_id = current_user.id,
        request_type = 'drop'
    )
    db.session.add(new_request)
    db.session.commit()
    flash('Drop request sent for manager approval.')
    return redirect(url_for('dashboard'))


@app.route('/shift/<int:shift_id>/offer', methods=['POST'])
@login_required
def offer_shift(shift_id):
    """Staff offers their shift to be picked up by others."""
    shift = Shift.query.get_or_404(shift_id)
    if shift.assigned_user_id != current_user.id:
        flash('You can only offer your own shifts.')
        return redirect(url_for('dashboard'))
    shift.status = 'open'
    db.session.commit()
    flash('Shift offered to other staff!')
    return redirect(url_for('dashboard'))


@app.route('/shift/<int:shift_id>/pickup', methods=['POST'])
@login_required
def pickup_shift(shift_id):
    shift = Shift.query.get_or_404(shift_id)
    if shift.status != 'open':
        flash('This shift is not available.')
        return redirect(url_for('dashboard'))
    new_request = SubRequest(
        shift_id         = shift.id,
        requester_id     = shift.assigned_user_id or current_user.id,
        covering_user_id = current_user.id,
        request_type     = 'pickup'
    )
    db.session.add(new_request)
    db.session.commit()
    flash('Pickup request submitted!')
    return redirect(url_for('dashboard'))


# ============================================================
# SECTION 7: MANAGER APPROVAL
# ============================================================
@app.route('/manager/requests')
@login_required
def manager_requests():
    if not is_manager():
        flash('Manager access only.')
        return redirect(url_for('dashboard'))
    pending = SubRequest.query.filter_by(status='pending').all()
    return render_template('manager_requests.html', requests=pending)


@app.route('/manager/approve/<int:req_id>', methods=['POST'])
@login_required
def approve_request(req_id):
    if not is_manager():
        return redirect(url_for('dashboard'))
    req = SubRequest.query.get_or_404(req_id)
    req.status = 'approved'
    if req.request_type == 'drop':
        req.shift.assigned_user_id = None
        req.shift.status = 'open'
    elif req.request_type == 'pickup':
        req.shift.assigned_user_id = req.covering_user_id
        req.shift.status = 'covered'
    db.session.commit()
    flash('Request approved.')
    return redirect(url_for('manager_requests'))


@app.route('/manager/deny/<int:req_id>', methods=['POST'])
@login_required
def deny_request(req_id):
    if not is_manager():
        return redirect(url_for('dashboard'))
    req = SubRequest.query.get_or_404(req_id)
    req.status = 'denied'
    db.session.commit()
    flash('Request denied.')
    return redirect(url_for('manager_requests'))


# ============================================================
# SECTION 8: TASKS (managers add to-do items to shifts)
# ============================================================
@app.route('/shift/<int:shift_id>/task/add', methods=['POST'])
@login_required
def add_task(shift_id):
    if not is_manager():
        flash('Only managers can add tasks.')
        return redirect(url_for('dashboard'))
    new_task = Task(
        shift_id    = shift_id,
        description = request.form['description']
    )
    db.session.add(new_task)
    db.session.commit()
    flash('Task added.')
    return redirect(url_for('shift_detail', shift_id=shift_id))


@app.route('/task/<int:task_id>/toggle', methods=['POST'])
@login_required
def toggle_task(task_id):
    task = Task.query.get_or_404(task_id)
    task.completed = not task.completed
    db.session.commit()
    return redirect(url_for('shift_detail', shift_id=task.shift_id))


@app.route('/task/<int:task_id>/delete', methods=['POST'])
@login_required
def delete_task(task_id):
    if not is_manager():
        return redirect(url_for('dashboard'))
    task = Task.query.get_or_404(task_id)
    shift_id = task.shift_id
    db.session.delete(task)
    db.session.commit()
    return redirect(url_for('shift_detail', shift_id=shift_id))


# ============================================================
# SECTION 9: TIME-OFF
# ============================================================
@app.route('/timeoff', methods=['GET', 'POST'])
@login_required
def time_off():
    if request.method == 'POST':
        new_tor = TimeOffRequest(
            user_id    = current_user.id,
            start_date = datetime.strptime(request.form['start_date'], '%Y-%m-%d').date(),
            end_date   = datetime.strptime(request.form['end_date'],   '%Y-%m-%d').date(),
            reason     = request.form.get('reason', '')
        )
        db.session.add(new_tor)
        db.session.commit()
        flash('Time-off request submitted.')
    my_requests = TimeOffRequest.query.filter_by(user_id=current_user.id)\
                                      .order_by(TimeOffRequest.created_at.desc()).all()
    return render_template('timeoff.html', requests=my_requests)


# ============================================================
# SECTION 10: APP STARTUP
# ============================================================
import os

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG', 'False') == 'True')