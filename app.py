import math
import os
import requests
from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY') or os.urandom(32)
database_url = os.getenv('DATABASE_URL', 'sqlite:///delivery.db')
if database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql://', 1)
app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Mikroservis manzili (III bob)
PRICING_API_URL = os.getenv('PRICING_API_URL', '')


class Courier(db.Model):
    __tablename__ = 'couriers'
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    vehicle_type = db.Column(db.String(30), default='Skuter')
    orders = db.relationship('Order', backref='courier', lazy=True)


class Address(db.Model):
    __tablename__ = 'addresses'
    id = db.Column(db.Integer, primary_key=True)
    pickup_point = db.Column(db.String(150), nullable=False)
    dropoff_point = db.Column(db.String(150), nullable=False)
    distance_km = db.Column(db.Float, nullable=False)
    orders = db.relationship('Order', backref='address', lazy=True)


class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(100), nullable=False, index=True)
    weight_kg = db.Column(db.Float, default=1.0)
    delivery_cost = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(30), default='Yangi', index=True)
    courier_id = db.Column(db.Integer, db.ForeignKey('couriers.id'), nullable=False)
    address_id = db.Column(db.Integer, db.ForeignKey('addresses.id'), nullable=False)


def calculate_delivery_price(distance_km: float, weight_kg: float) -> float:
    """Monolit lokal hisoblash algoritmi (I bob va fallback)"""
    if not math.isfinite(distance_km) or distance_km <= 0:
        raise ValueError("Masofa musbat va chekli son bo'lishi kerak")
    if not math.isfinite(weight_kg) or weight_kg <= 0:
        raise ValueError("Yuk og'irligi musbat va chekli son bo'lishi kerak")

    base_fare = 8000.0
    per_km_rate = 2500.0
    weight_surcharge = 1500.0 if weight_kg > 5.0 else 0.0
    return base_fare + (distance_km * per_km_rate) + weight_surcharge


def fetch_delivery_cost(distance_km: float, weight_kg: float, is_rush_hour: bool = False):
    """Mikroservis orqali narx hisoblash (III bob) + Fallback mexanizmi"""
    if PRICING_API_URL:
        try:
            res = requests.post(
                PRICING_API_URL,
                json={
                    "distance_km": distance_km,
                    "weight_kg": weight_kg,
                    "is_rush_hour": is_rush_hour
                },
                timeout=2.0
            )
            res.raise_for_status()
            data = res.json()
            cost = float(data["delivery_cost"])
            if not math.isfinite(cost) or cost < 0:
                raise ValueError("Mikroservis noto'g'ri narx qaytardi")
            return cost, data.get("engine", "pricing-microservice-v1")
        except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
            app.logger.warning("Pricing microservice failed; using local fallback: %s", exc)

    cost = calculate_delivery_price(distance_km, weight_kg)
    if is_rush_hour:
        cost *= 1.2
    return round(cost, 2), "monolit-fallback"


def seed_initial_data():
    """Boshlang'ich Samarqand shahri bo'yicha namuna ma'lumotlar"""
    if Courier.query.count() == 0:
        couriers = [
            Courier(full_name="Courier 1", phone="+998 00 000-00-01", vehicle_type="Skuter 60V"),
            Courier(full_name="Courier 2", phone="+998 00 000-00-02", vehicle_type="Elektroskuter"),
            Courier(full_name="Courier 3", phone="+998 00 000-00-03", vehicle_type="Velosiped"),
        ]
        db.session.add_all(couriers)
        db.session.commit()

    if Address.query.count() == 0:
        addresses = [
            Address(pickup_point="Registon", dropoff_point="Universitet xiyoboni", distance_km=4.2),
            Address(pickup_point="Siyob bozori", dropoff_point="Sartepa", distance_km=6.8),
            Address(pickup_point="Vokzal", dropoff_point="Rudakiy ko'chasi", distance_km=3.5),
            Address(pickup_point="Mirzo Ulug'bek", dropoff_point="Namozgoh", distance_km=5.1),
            Address(pickup_point="Gagarin", dropoff_point="Dagbitskiy", distance_km=2.4),
        ]
        db.session.add_all(addresses)
        db.session.commit()

    if Order.query.count() == 0:
        sample_orders = [
            Order(customer_name="Customer 1", weight_kg=2.5, delivery_cost=18500.0, status="Yo'lda", courier_id=1, address_id=1),
            Order(customer_name="Customer 2", weight_kg=6.0, delivery_cost=26500.0, status="Yetkazildi", courier_id=2, address_id=2),
            Order(customer_name="Customer 3", weight_kg=1.2, delivery_cost=16750.0, status="Yangi", courier_id=3, address_id=3),
            Order(customer_name="Customer 4", weight_kg=3.0, delivery_cost=20750.0, status="Yo'lda", courier_id=1, address_id=4),
            Order(customer_name="Customer 5", weight_kg=1.0, delivery_cost=14000.0, status="Yetkazildi", courier_id=2, address_id=5),
        ]
        db.session.add_all(sample_orders)
        db.session.commit()


@app.route('/')
def index():
    q = request.args.get('q', '').strip()
    if q:
        orders = Order.query.filter(Order.customer_name.ilike(f'%{q}%')).order_by(Order.id.desc()).all()
    else:
        orders = Order.query.order_by(Order.id.desc()).all()

    total_orders = Order.query.count()
    active_couriers = Courier.query.count()
    total_revenue = sum(o.delivery_cost for o in Order.query.all())
    mode_label = "Mikroservis (FastAPI API)" if PRICING_API_URL else "Monolit (Lokal)"

    return render_template(
        'index.html',
        orders=orders,
        couriers=Courier.query.all(),
        addresses=Address.query.all(),
        q=q,
        total_orders=total_orders,
        active_couriers=active_couriers,
        total_revenue=total_revenue,
        mode_label=mode_label
    )


@app.route('/order/create', methods=['POST'])
def create_order():
    customer_name = request.form.get('customer_name', '').strip()
    if not customer_name:
        flash("Mijoz F.I.Sh. kiritilishi shart!", "danger")
        return redirect(url_for('index'))
    if len(customer_name) > 100:
        flash("Mijoz F.I.Sh. 100 ta belgidan oshmasligi kerak.", "danger")
        return redirect(url_for('index'))

    try:
        address_id = int(request.form.get('address_id', ''))
        courier_id = int(request.form.get('courier_id', ''))
        weight = float(request.form.get('weight_kg', '1.0'))
    except (TypeError, ValueError):
        flash("Manzil, kuryer va yuk og'irligi qiymatlarini tekshiring.", "danger")
        return redirect(url_for('index'))

    if not math.isfinite(weight) or weight <= 0:
        flash("Yuk og'irligi musbat son bo'lishi kerak!", "danger")
        return redirect(url_for('index'))

    address = db.session.get(Address, address_id)
    courier = db.session.get(Courier, courier_id)
    if address is None or courier is None:
        flash("Tanlangan manzil yoki kuryer topilmadi.", "danger")
        return redirect(url_for('index'))

    is_rush_hour = request.form.get('is_rush_hour') == 'on'

    cost, engine = fetch_delivery_cost(address.distance_km, weight, is_rush_hour)

    order = Order(
        customer_name=customer_name,
        weight_kg=weight,
        delivery_cost=cost,
        status='Yangi',
        courier_id=courier.id,
        address_id=address.id
    )
    db.session.add(order)
    db.session.commit()
    flash(f"Buyurtma qo'shildi! Narx: {cost:,.0f} so'm (Manba: {engine})", "success")
    return redirect(url_for('index'))


@app.route('/order/update/<int:id>', methods=['POST'])
def update_status(id):
    order = Order.query.get_or_404(id)
    new_status = request.form.get('status')
    if new_status in ['Yangi', "Yo'lda", 'Yetkazildi']:
        order.status = new_status
        db.session.commit()
        flash(f"#{order.id} buyurtma holati '{new_status}' ga o'zgartirildi.", "info")
    return redirect(url_for('index'))


@app.route('/order/delete/<int:id>', methods=['POST'])
def delete_order(id):
    order = Order.query.get_or_404(id)
    db.session.delete(order)
    db.session.commit()
    flash(f"#{id} buyurtma o'chirildi.", "warning")
    return redirect(url_for('index'))


@app.route('/health')
def health():
    return {"status": "healthy", "service": "express-delivery-samdu"}, 200


with app.app_context():
    db.create_all()
    seed_initial_data()

if __name__ == '__main__':
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=os.getenv('FLASK_DEBUG', '').lower() == 'true'
    )
