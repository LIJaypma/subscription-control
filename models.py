from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Transaction(db.Model):
    __tablename__ = 'transaction'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.DateTime, nullable=False)
    amount = db.Column(db.Float, nullable=False)
    merchant = db.Column(db.String(200), nullable=False)
    description = db.Column(db.String(500))
    category = db.Column(db.String(100))
    
    # ВАЖНО: внешний ключ на subscription
    subscription_id = db.Column(db.Integer, db.ForeignKey('subscription.id'), nullable=True)

class Subscription(db.Model):
    __tablename__ = 'subscription'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    merchant = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    frequency_days = db.Column(db.Integer, default=30)
    next_payment_date = db.Column(db.DateTime)
    is_trial = db.Column(db.Boolean, default=False)
    trial_end_date = db.Column(db.DateTime)
    price_history = db.Column(db.Text)
    confidence = db.Column(db.Float, default=0.0)
    is_hidden = db.Column(db.Boolean, default=False)
    is_rejected = db.Column(db.Boolean, default=False)
    category = db.Column(db.String(50), default='entertainment')
    trial_status = db.Column(db.String(500))
    price_change_info = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Связь с транзакциями
    transactions = db.relationship('Transaction', backref='subscription', lazy=True)