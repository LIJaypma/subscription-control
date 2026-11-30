from flask import Flask, render_template, request, jsonify
from models import db, Transaction, Subscription
from subscription_detector import SubscriptionDetector
from datetime import datetime
import json
import os

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///subscriptions.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
detector = SubscriptionDetector()

# Создание таблиц при запуске
with app.app_context():
    db.create_all()

@app.route('/')
def index():
    subscriptions = Subscription.query.filter_by(
        is_hidden=False, 
        is_rejected=False
    ).order_by(Subscription.confidence.desc()).all()
    
    return render_template('index.html', subscriptions=subscriptions)

@app.route('/api/detect', methods=['POST'])
def detect_subscriptions():
    transactions = request.json.get('transactions', [])
    
    detected = detector.detect_subscriptions(transactions)
    
    existing_merchants = {s.merchant for s in Subscription.query.all()}
    
    for sub_data in detected:
        if sub_data['merchant'] in existing_merchants:
            continue

        category = 'entertainment'
        merchant_lower = sub_data['merchant'].lower()
        if any(k in merchant_lower for k in ['mybook', 'букмейт', 'литрес']):
            category = 'education'
        elif 'icloud' in merchant_lower or 'cloud' in merchant_lower:
            category = 'cloud'
        elif any(k in merchant_lower for k in ['chatgpt', 'openai', 'midjourney']):
            category = 'ai'

        subscription = Subscription(
            name=sub_data['name'],
            merchant=sub_data['merchant'],
            amount=sub_data['amount'],
            frequency_days=sub_data['frequency_days'],
            next_payment_date=sub_data['next_payment_date'],
            confidence=sub_data['confidence'],
            price_history=json.dumps(sub_data['price_history']),
            is_trial=sub_data['is_trial'],
            category=category,
            trial_status=sub_data.get('trial_status'),
            price_change_info=sub_data.get('price_change_info')
        )
        db.session.add(subscription)
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'subscriptions': detected,
        'count': len(detected)
    })

@app.route('/subscription/<int:subscription_id>')
def subscription_detail(subscription_id):
    subscription = Subscription.query.get_or_404(subscription_id)
    price_history = json.loads(subscription.price_history) if subscription.price_history else []
    
    return render_template(
        'subscription_detail.html',
        subscription=subscription,
        price_history=price_history
    )

@app.route('/subscription/<int:subscription_id>/hide', methods=['POST'])
def hide_subscription(subscription_id):
    subscription = Subscription.query.get_or_404(subscription_id)
    subscription.is_hidden = True
    db.session.commit()
    return jsonify({'success': True})

@app.route('/subscription/<int:subscription_id>/reject', methods=['POST'])
def reject_subscription(subscription_id):
    subscription = Subscription.query.get_or_404(subscription_id)
    subscription.is_rejected = True
    db.session.commit()
    return jsonify({'success': True})

@app.route('/subscription/<int:subscription_id>/edit', methods=['POST'])
def edit_subscription(subscription_id):
    subscription = Subscription.query.get_or_404(subscription_id)
    data = request.json
    if 'amount' in data:
        subscription.amount = data['amount']
    if 'next_payment_date' in data:
        subscription.next_payment_date = datetime.fromisoformat(data['next_payment_date'])
    if 'name' in data:
        subscription.name = data['name']
    db.session.commit()
    return jsonify({'success': True})

@app.route('/subscription/add', methods=['GET', 'POST'])
def add_subscription():
    if request.method == 'POST':
        data = request.json
        subscription = Subscription(
            name=data['name'],
            merchant=data['merchant'],
            amount=data['amount'],
            frequency_days=data.get('frequency_days', 30),
            next_payment_date=datetime.fromisoformat(data['next_payment_date']),
            confidence=1.0
        )
        db.session.add(subscription)
        db.session.commit()
        return jsonify({'success': True, 'id': subscription.id})
    
    return render_template('add_subscription.html')

@app.route('/api/transactions')
def get_transactions():
    # Загружаем тестовые данные из файла
    data_file = os.path.join(os.path.dirname(__file__), 'data', 'sample_transactions.json')
    if os.path.exists(data_file):
        with open(data_file, 'r', encoding='utf-8-sig') as f:
            transactions = json.load(f)
    else:
        transactions = []
    
    return jsonify(transactions)

if __name__ == '__main__':
    app.run(debug=True, port=5000)