# -*- coding: utf-8 -*-
"""
Веб-приложение элитного барбершопа «Джентльмен».

Реализует:
  - регистрацию и авторизацию клиентов;
  - онлайн-запись к барберу с автоматическим расчётом стоимости;
  - личный кабинет клиента со списком его визитов;
  - панель администратора со всеми записями барбершопа;
  - страницу аналитики (отчёты по СУБД) для роли admin.

Данные хранятся в СУБД Microsoft Access (файл Барбершоп.mdb).
Весь доступ к базе инкапсулирован в модуле db.py — здесь SQL отсутствует.
"""
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from datetime import datetime

import db

app = Flask(__name__)
# Секретный ключ для подписи сессионных cookie (в учебном проекте условный)
app.secret_key = "barbershop_gentleman_secret_key_123"

# Логин и пароль администратора барбершопа (задаются условно, не в БД)
ADMIN_EMAIL = "admin@gentleman.ru"
ADMIN_PASSWORD = "admin777"


@app.route('/')
def index():
    """Главная страница: витрина услуг и форма онлайн-записи."""
    if 'user_role' not in session:
        session['user_role'] = 'guest'
        session['user_name'] = 'Гость'

    all_bookings = db.get_all_bookings()
    service_prices = db.get_service_prices()
    services = db.get_services()
    barbers = db.get_barbers()
    user_bookings = []

    # Для авторизованного клиента подтягиваем только его визиты
    if session.get('user_role') == 'client_auth':
        client_id = db.get_client_id_by_email(session.get('user_email', ''))
        if client_id is not None:
            user_bookings = db.get_client_bookings(client_id)

    return render_template("index.html",
                           rows=all_bookings,
                           user_bookings=user_bookings,
                           services=services,
                           barbers=barbers,
                           service_prices=service_prices,
                           current_user=session.get('user_name'),
                           user_role=session.get('user_role'))


@app.route('/api/login', methods=['POST'])
def login_user():
    """Авторизация клиента или администратора."""
    try:
        data = request.json
        email = data.get('email', '').strip()
        password = data.get('password', '').strip()

        # Сначала проверяем администратора (данные условные, вне БД)
        if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
            session['user_role'] = 'admin'
            session['user_name'] = 'Администратор'
            session['user_email'] = email
            return jsonify({"status": "success", "role": "admin", "redirect": "/admin"}), 200

        # Затем ищем клиента в базе
        client = db.authenticate_client(email, password)
        if client:
            session['user_role'] = 'client_auth'
            session['user_name'] = client[1] or "Клиент"
            session['user_email'] = str(email)
            return jsonify({"status": "success", "role": "client_auth",
                            "name": session['user_name']}), 200
        return jsonify({"status": "error", "message": "Неверная почта или пароль!"}), 401
    except Exception:
        return jsonify({"status": "error", "message": "Ошибка базы данных."}), 500


@app.route('/admin')
def admin_panel():
    """Панель администратора (доступ только роли admin)."""
    if session.get('user_role') != 'admin':
        return "<script>alert('Доступ заблокирован!'); window.location.href='/';</script>", 403
    return render_template("admin.html", rows=db.get_all_bookings())


@app.route('/analytics')
def analytics_page():
    """Страница аналитики барбершопа (доступ только роли admin)."""
    if session.get('user_role') != 'admin':
        return "<script>alert('Доступ заблокирован!'); window.location.href='/';</script>", 403
    return render_template("analytics.html",
                           summary=db.analytics_summary(),
                           by_barber=db.analytics_by_barber(),
                           top_services=db.analytics_top_services(5),
                           by_category=db.analytics_by_category(),
                           top_clients=db.analytics_top_clients(5),
                           payments=db.analytics_payment_methods(),
                           popular_time=db.analytics_popular_time(),
                           busiest=db.analytics_busiest_barbers())


@app.route('/logout')
def logout():
    """Выход из аккаунта: очистка сессии."""
    session.clear()
    return redirect(url_for('index'))


@app.route('/api/register', methods=['POST'])
def register_client():
    """Регистрация нового клиента барбершопа."""
    try:
        data = request.json
        fio = data.get('fio')
        email = data.get('email')
        password = data.get('password')
        phone = data.get('phone')
        birthday_raw = data.get('birthday')
        birthday = datetime.strptime(birthday_raw, "%Y-%m-%d").date() if birthday_raw else None

        db.register_client(fio, email, password, phone, birthday)

        session['user_role'] = 'client_auth'
        session['user_name'] = fio
        session['user_email'] = email
        return jsonify({"status": "success"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


@app.route('/api/book', methods=['POST'])
def add_booking():
    """Оформление записи к барберу с расчётом суммы из цен СУБД."""
    try:
        # Запись доступна только авторизованному клиенту
        if 'user_role' not in session or session.get('user_role') == 'guest':
            return jsonify({"status": "error", "message": "Необходимо войти в аккаунт!"}), 401

        data = request.json
        visit_date = datetime.strptime(data.get('visitDate'), "%Y-%m-%d").date()
        visit_time = str(data.get('visitTime', '12:00'))
        barber_id = int(data.get('barberId', 1))
        service_id = int(data.get('serviceId', 1))

        # Стоимость берём из БД по коду услуги
        prices = db.get_service_prices()
        total_sum = prices.get(service_id, 2500.0)

        client_id = db.get_client_id_by_email(session.get('user_email', ''))
        if client_id is None:
            return jsonify({"status": "error", "message": "Пользователь не найден!"}), 404

        db.create_booking(client_id, barber_id, service_id, visit_date, visit_time,
                          total_sum, str(data.get('payMethod')))
        return jsonify({"status": "success",
                        "message": "Запись к барберу успешно оформлена!"}), 200
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5002)
