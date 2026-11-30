from datetime import datetime, timedelta
from collections import defaultdict

class SubscriptionDetector:
    def __init__(self):
        self.SUBSCRIPTION_KEYWORDS = [
            'яндекс', 'плюс', 'vk', 'вк', 'музыка', 'кинопоиск', 'сбер',
            'прайм', 'мтс', 'premium', 'okko', 'mybook', 'букмейт', 'литрес',
            'ivi', 'start', 'premier', 'more.tv', 'wink', 'амедиатека',
            'icloud', 'apple', 'chatgpt', 'openai', 'midjourney',
            'spotify', 'netflix', 'youtube', 'google', 'amazon', 'prime',
            'подписка', 'subscription', 'monthly', 'ежемесячно'
        ]
        
        self.REGULAR_PAYMENT_KEYWORDS = [
            'жкх', 'коммунальн', 'аренда', 'rent', 'utilities',
            'перевод', 'transfer', 'маме', 'папе', 'брату', 'сестре'
        ]
    
    def detect_subscriptions(self, transactions):
        # Группировка по merchant
        groups = defaultdict(list)
        for t in transactions:
            groups[t['merchant']].append(t)
        
        subscriptions = []
        
        for merchant, txns in groups.items():
            if len(txns) < 2:
                continue
            
            # Сортировка по дате
            txns.sort(key=lambda x: x['date'])
            
            # Парсинг дат
            dates = []
            for t in txns:
                d = t['date']
                if isinstance(d, str):
                    d = datetime.fromisoformat(d)
                dates.append(d)
            
            # Анализ интервалов
            intervals = [(dates[i+1] - dates[i]).days for i in range(len(dates)-1)]
            
            if not intervals:
                continue
            
            mean_interval = sum(intervals) / len(intervals)
            
            # Проверка регулярности (стандартное отклонение < 5 дней)
            variance = sum((x - mean_interval) ** 2 for x in intervals) / len(intervals)
            std_interval = variance ** 0.5
            
            is_regular = std_interval < 5 and 25 <= mean_interval <= 35
            
            # Проверка по ключевым словам
            is_subscription_keyword = any(
                keyword in merchant.lower() 
                for keyword in self.SUBSCRIPTION_KEYWORDS
            )
            
            is_regular_payment = any(
                keyword in merchant.lower() 
                for keyword in self.REGULAR_PAYMENT_KEYWORDS
            )
            
            # Расчет уверенности
            confidence = 0.0
            if is_regular:
                confidence += 0.4
            if is_subscription_keyword:
                confidence += 0.4
            if not is_regular_payment:
                confidence += 0.2
            
            if confidence >= 0.6:
                # Прогноз следующей даты
                last_date = dates[-1]
                next_date = last_date + timedelta(days=int(mean_interval))
                
                # История цен
                prices = [t['amount'] for t in txns]
                price_history = [
                    {'date': t['date'] if isinstance(t['date'], str) else t['date'].isoformat(), 
                     'amount': t['amount']}
                    for t in txns
                ]
                
                # Проверка пробного периода
                is_trial = prices[0] == 0 and prices[-1] > 0
                
                # Статус пробного периода
                trial_status = None
                if is_trial:
                    last_payment_date = dates[-1]  # последний платёж
                    next_payment = last_payment_date + timedelta(days=int(mean_interval))
                    now = datetime.now()
                    
                    days_since_last = (now - last_payment_date).days
                    days_until_next = (next_payment - now).days
                
                    if days_since_last < 35 and days_until_next > 0:
                        trial_status = "⚠️ Пробный период только что закончился!"
                    elif days_until_next <= 7 and days_until_next > 0:
                        trial_status = f"⚠️ Пробный период заканчивается через {days_until_next} дн."
                    elif days_since_last >= 35:
                        trial_status = "✅ Пробный период завершён"
                    else:
                        trial_status = "ℹ️ Пробный период активен"

                # Проверка роста цены
                price_increase = False
                price_change_info = None

                if len(prices) >= 2:
                    if prices[-1] > prices[0] and prices[0] > 0:
                        price_increase = True
                        change_percent = ((prices[-1] - prices[0]) / prices[0]) * 100
                        last_date_str = txns[-1]['date'][:10] if isinstance(txns[-1]['date'], str) else txns[-1]['date'].strftime('%d.%m.%Y')
                        price_change_info = f"📈 Цена изменилась: {prices[0]}₽ → {prices[-1]}₽ (+{change_percent:.0f}%) с {last_date_str}"
                    elif prices[-1] > prices[0] and prices[0] == 0:
                        price_increase = True
                        price_change_info = f"📈 Пробный период завершён: 0₽ → {prices[-1]}₽"

                subscription = {
                    'merchant': merchant,
                    'name': self._extract_name(merchant),
                    'amount': prices[-1],
                    'frequency_days': int(mean_interval),
                    'next_payment_date': next_date,
                    'confidence': confidence,
                    'price_history': price_history,
                    'price_increase': price_increase,
                    'is_trial': is_trial,
                    'trial_status': trial_status,
                    'price_change_info': price_change_info,
                    'transaction_count': len(txns)
                }
                
                subscriptions.append(subscription)
        
        return sorted(subscriptions, key=lambda x: x['confidence'], reverse=True)
    
    def _extract_name(self, merchant):
        return merchant.title()