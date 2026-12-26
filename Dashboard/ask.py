"""Ask the data: turns a question into a SQL query by matching words. No AI model is involved, so the same question and context
always give the same query, and the query is shown with every answer.

understand(question, before)   the plan behind a question. before is the plan of the last answer, for follow-ups such as "and in Mumbai?"
to_sql(plan)                   the query for a plan
follow_ups(plan)               what could be asked next
check_ask.py, in the project folder, asks a list of questions and compares every answer with a separately written query.
"""
import difflib
import re

# name: (words that ask for it, SQL, number format, True if a high value is bad)
METRICS = {
    'Night share': (['share of orders', 'share of night', 'night share', 'percentage of orders', 'percent of orders', '% of orders', 'proportion'], "100.0 * AVG((day_part = 'Night')::INT)", '{:,.2f}%', False),
    'Orders per store per night': (['orders per store', 'orders a store', 'orders does a store', 'orders does each store'], "COUNT(*) FILTER (WHERE day_part = 'Night') * 1.0 / COUNT(DISTINCT (store_id, order_date)) FILTER (WHERE day_part = 'Night')", '{:,.1f}', False),
    'Orders per customer': (['orders per customer', 'orders per user', 'orders does a customer', 'orders each customer', 'how often', 'more often'], 'COUNT(*) * 1.0 / COUNT(DISTINCT customer_id)', '{:,.2f}', False),
    'Total margin': (['total margin', 'total loss', 'total profit', 'margin in total', 'lose in total', 'lost in total', 'loss in total', 'make in total', 'earn in total', 'overall loss', 'overall profit'], 'SUM(contribution_margin)', '₹{:,.0f}', False),
    'Share of orders': ([], '', '{:,.2f}%', False),   # its SQL depends on what the share is of, see to_sql
    'Orders a day': ([], 'COUNT(*) * 1.0 / COUNT(DISTINCT order_date)', '{:,.1f}', False),
    'GMV a day': ([], 'SUM(gmv) / COUNT(DISTINCT order_date)', '₹{:,.0f}', False),
    'Margin a day': ([], 'SUM(contribution_margin) / COUNT(DISTINCT order_date)', '₹{:,.0f}', False),
    'Orders per rider': ([], 'COUNT(*) * 1.0 / COUNT(DISTINCT rider_id)', '{:,.1f}', False),
    'GMV per customer': ([], 'SUM(gmv) / COUNT(DISTINCT customer_id)', '₹{:,.2f}', False),
    'Margin per customer': ([], 'SUM(contribution_margin) / COUNT(DISTINCT customer_id)', '₹{:,.2f}', False),
    'Repeat customers': ([], 'COUNT(DISTINCT customer_id) FILTER (WHERE customer_orders >= 2)', '{:,.0f}', False),
    'Refunds': ([], 'SUM(refund_amount)', '₹{:,.0f}', True),
    'Orders refunded': ([], 'COUNT(*) FILTER (WHERE refund_amount > 0)', '{:,.0f}', True),
    'Share of orders refunded': ([], '100.0 * AVG((refund_amount > 0)::INT)', '{:,.2f}%', True),
    'Delivery fee per order': (['delivery fee'], 'AVG(delivery_fee)', '₹{:,.2f}', False),
    'Total delivery fees': ([], 'SUM(delivery_fee)', '₹{:,.2f}', False),
    'Total discount': ([], 'SUM(discount)', '₹{:,.0f}', True),
    'Total rider cost': ([], 'SUM(rider_cost)', '₹{:,.0f}', True),
    'Total store cost': ([], 'SUM(store_cost_share)', '₹{:,.0f}', True),
    'Orders needed to break even': (['break even', 'break-even', 'breakeven', 'cover the store cost', 'cover its cost', 'store need', 'store needs'],
                                    "2300 / AVG(contribution_margin + store_cost_share) FILTER (WHERE day_part = 'Night')", '{:,.1f} a night', True),
    'Riders': (['how many riders', 'number of riders'], 'COUNT(DISTINCT rider_id)', '{:,.0f}', False),
    'Stores': (['how many stores', 'number of stores', 'how many night stores'], 'COUNT(DISTINCT store_id)', '{:,.0f}', False),
    'Store cost per order': (['store cost'], 'AVG(store_cost_share)', '₹{:,.2f}', True),
    'Rider cost per order': (['rider'], 'AVG(rider_cost)', '₹{:,.2f}', True),
    'Discount per order': (['discount'], 'AVG(discount)', '₹{:,.2f}', True),
    'Margin per order': (['margin', 'profit', 'loss', 'lose', 'losing', 'lost', 'money', 'earn'], 'AVG(contribution_margin)', '₹{:,.2f}', False),
    'Average order value': (['aov', 'order value', 'basket', 'average order', 'spend', 'order size'], 'AVG(gmv)', '₹{:,.2f}', False),
    'Repeat rate': (['repeat', 'come back', 'came back', 'coming back', 'order again', 'loyal', 'returning'],
                    '100.0 * COUNT(DISTINCT customer_id) FILTER (WHERE customer_orders >= 2) / COUNT(DISTINCT customer_id)', '{:,.2f}%', False),
    'On-time rate': (['on time', 'on-time', 'ontime', 'late deliver', 'late order', 'are late', 'were late', 'arrive late', 'punctual', 'delayed'], '100.0 * AVG(is_on_time)', '{:,.2f}%', False),
    'Delivery minutes': (['minute', 'fast', 'slow', 'delivery time', 'how long', 'quick'], 'MEDIAN(delivered_minutes)', '{:,.0f} min', True),
    'Refund rate': (['refund'], '100.0 * SUM(refund_amount) / SUM(gmv)', '{:,.2f}%', True),
    'Net GMV': (['net gmv', 'net sales'], 'SUM(net_gmv)', '₹{:,.2f}', False),
    'Net revenue': (['net revenue'], 'SUM(net_revenue)', '₹{:,.2f}', False),
    'GMV': (['gmv', 'sales', 'revenue', 'turnover'], 'SUM(gmv)', '₹{:,.0f}', False),
    'Customers': (['customer', 'users', 'people', 'shoppers'], 'COUNT(DISTINCT customer_id)', '{:,.0f}', False),
    'Orders': (['order', 'demand', 'busy', 'busiest', 'busier', 'quiet', 'volume', 'popular', 'sell', 'sold'], 'COUNT(*)', '{:,.0f}', False),
}
# Apply the accounting adjustments first, then aggregate at the requested grain.
TOTALS = {'Delivery fee per order': 'Total delivery fees', 'Margin per order': 'Total margin', 'Discount per order': 'Total discount', 'Rider cost per order': 'Total rider cost', 'Store cost per order': 'Total store cost', 'Refund rate': 'Refunds'}
for suffix, expression in (
    ('after refunds', 'contribution_margin - refund_amount'),
    ('before store cost', 'contribution_margin + store_cost_share'),
    ('after refunds before store cost', 'contribution_margin + store_cost_share - refund_amount'),
):
    average, total = 'Margin ' + suffix, 'Total margin ' + suffix
    METRICS[average] = ([], f'AVG({expression})', '₹{:,.2f}', False)
    METRICS[total] = ([], f'SUM({expression})', '₹{:,.2f}', False)
    TOTALS[average] = total
for label, column in [('Net revenue', 'net_revenue'), ('Net GMV', 'net_gmv')]:
    METRICS[label + ' per order'] = ([], f'AVG({column})', '₹{:,.2f}', False)
    METRICS[label + ' per customer'] = ([], f'SUM({column}) / COUNT(DISTINCT customer_id)', '₹{:,.2f}', False)
    METRICS[label + ' a day'] = ([], f'SUM({column}) / COUNT(DISTINCT order_date)', '₹{:,.2f}', False)
    TOTALS[label + ' per order'] = label
RUPEES = tuple(name for name in METRICS if 'margin' in name.lower())


BASKET = "CASE WHEN gmv < 250 THEN '1. Under ₹250' WHEN gmv < 500 THEN '2. ₹250 to 499' WHEN gmv < 750 THEN '3. ₹500 to 749' ELSE '4. ₹750 and over' END"
SPLITS = {
    # name: (words that ask for it, SQL, keeps its own order)
    'City': (['by city', 'each city', 'every city', 'per city', 'which city', 'what city', 'cities', 'city wise', 'citywise', 'where'], 'city', False),
    'Store': (['by store', 'each store', 'every store', 'which store', 'what store', 'which night store', 'stores', 'per store'], 'store_id', False),
    'Hour band': (['hour band', 'part of the day', 'time of day', 'time slot'], 'hour_band', True),
    'Hour': (['by hour', 'each hour', 'every hour', 'per hour', 'which hour', 'what hour', 'what time', 'when do', 'when are', 'hourly', 'hour by hour'], 'order_hour', True),
    'Weekday': (['weekday', 'day of the week', 'days of the week', 'which day', 'what day', 'weekend'], 'isodow(order_date)', True),
    'Before and after launch': (['before and after', 'before or after', 'before vs after', 'before versus after', 'since launch vs', 'after the launch vs'], 'period', False),
    'Week': (['by week', 'each week', 'every week', 'per week', 'weekly', 'which week', 'what week', 'over time', 'trend', 'week by week', 'changed', 'growing', 'growth', 'falling', 'going up', 'going down', 'rising', 'drop', 'declin', 'decreas'], 'week_no', True),
    'Group': (['by group', 'each group', 'experiment', 'free delivery or', 'free delivery and', 'free delivery vs', 'free delivery versus', 'against control', 'vs control', 'versus control', 'and control', 'control group and', 'free or paying', 'free or paid', 'paying or free', 'paid or free', 'free and paying', 'paying and free', 'free vs paying', 'free vs paid', 'paying vs free', 'free customers or', 'paying customers or', 'free customers and', 'paying customers and'], 'experiment_group', False),
    'Promo code': (['promo', 'coupon', 'offer code'], 'promo_code', False),
    'Basket size': (['basket size', 'size of basket', 'by basket', 'small basket', 'small orders', 'big basket', 'big orders', 'large basket', 'large orders', 'bigger basket', 'bigger orders', 'larger basket', 'larger orders', 'smaller basket', 'smaller orders'], BASKET, True),
    'Day or night': (['day and night', 'night and day', 'day or night', 'night or day', 'day vs night', 'night vs day', 'night versus day', 'day versus night', 'against day', 'than day', 'than by day', 'than during the day', 'than at night', 'compared to day', 'compared with day', 'compare with day', 'compare to day', 'compare it with day', 'compare it to day', 'compare with night', 'compare to night', 'vs day', 'versus day', 'vs night', 'versus night', 'against night'], 'day_part', False),
}
FILTER_OF = {'City': 'city', 'Store': 'store', 'Hour band': 'band', 'Hour': 'hour', 'Before and after launch': 'when', 'Week': 'when', 'Weekday': 'weekday', 'Promo code': 'promo', 'Basket size': 'size', 'Group': 'group', 'Day or night': 'part'}

CITIES = {'bengaluru': 'Bengaluru', 'bangalore': 'Bengaluru', 'blr': 'Bengaluru', 'mumbai': 'Mumbai', 'bombay': 'Mumbai',
          'gurugram': 'Gurugram', 'gurgaon': 'Gurugram', 'hyderabad': 'Hyderabad', 'hyd': 'Hyderabad'}
ELSEWHERE = ['delhi', 'pune', 'chennai', 'kolkata', 'noida', 'ahmedabad', 'jaipur', 'lucknow', 'kochi', 'chandigarh', 'indore']
NOT_IN_DATA = {'weather': 'the weather', 'rain': 'the weather', 'competitor': 'competitors', 'swiggy': 'competitors', 'blinkit': 'competitors', 'zepto': 'competitors', 'rating': 'ratings',
               'complaint': 'complaints', 'product': 'products', 'item': 'products', 'category': 'products', 'drink': 'products', 'food': 'products', 'snack': 'products', 'grocery': 'products', 'groceries': 'products', 'brand': 'products', 'sku': 'products', 'gender': "customers' gender", 'salary': 'salaries', 'marketing': 'marketing', 'phone': 'personal details', 'email': 'personal details', 'name': 'personal details', 'old': "customers' age", 'age': "customers' age",
               'income': "customers' income", 'payment': 'payments', 'upi': 'payments', 'cash': 'payments', 'credit card': 'payments', 'app': 'where an order was placed', 'website': 'where an order was placed', 'satisfaction': 'ratings', 'feedback': 'ratings',
               'quit': 'riders who left', 'resign': 'riders who left', 'hire': 'riders who joined', 'stock': 'stock', 'inventory': 'stock', 'cancellation': 'cancelled orders, which were removed in the cleaning',
               'new customer': 'new customers', 'best customer': 'single customers', 'top customer': 'single customers'}
BANDS = ['00-04 Night', '06-10 Morning', '10-14 Midday', '14-18 Afternoon', '18-22 Evening', '22-24 Late']
MONTHS = {'august': 8, 'september': 9, 'october': 10, 'november': 11}
WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

NUMBER_WORDS = {'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'ten': 10}

MEANINGS = {
    'Contribution margin': (['contribution margin', 'margin per order', 'margin', 'profit'], 'What an order earns: 22% of GMV after discount, plus the delivery fee, minus the rider, ₹7 packaging and, at night, a share of the ₹2,300 store cost.'),
    'Net revenue': (['net revenue'], 'Zippto earns 22% of GMV after discounts plus delivery fees. Net GMV measures merchandise value after refunds.'),
    'Net GMV': (['net gmv'], 'GMV minus refunds.'),
    'GMV': (['gmv', 'gross merchandise value'], 'The value of the goods ordered, before discounts and refunds.'),
    'Average order value': (['aov', 'average order value', 'order value'], 'GMV divided by the number of orders.'),
    'Repeat rate': (['repeat rate', 'repeat'], 'Of the customers who ordered at least once, the share who ordered twice or more.'),
    'On-time rate': (['on time rate', 'on-time rate', 'on time', 'on-time'], 'The share of orders delivered within the promised minutes: 15 at night and 10 by day.'),
    'Refund rate': (['refund rate', 'refund'], 'Refunded GMV as a share of GMV.'),
    'Break-even': (['break even', 'break-even', 'breakeven'], 'The orders a night store needs before what they earn covers its ₹2,300 a night.'),
    'Hour band': (['hour band'], 'Part of the day: 00–04, 06–10, 10–14, 14–18, 18–22 and 22–24. No orders were placed from 04:00 to 06:00.'),
    'Control group': (['control group', 'control'], 'The 20,902 customers, chosen at random, who paid ₹25 for night delivery. The other 21,098 got it free.'),
    'Night': (['night', 'night order'], 'Ordered from 00:00 to 04:00 IST. Everything else is day.'),
}
EXAMPLES = ['Which city loses the most money at night?', 'Why does night delivery lose money?', 'How many night orders are coming?',
            'Did free delivery work?', 'Night orders by week in Mumbai', 'What should Zippto do?']
KINDS = {
    # questions that are answered from a saved result of the notebooks: words that must all be there, one word from each list
    'cleaning': [['duplicate', 'utc', 'time zone', 'timezone', 'clean the data', 'clean data', 'cleaning', 'cleaned', 'data quality', 'raw data', 'raw rows', 'test orders', 'cancelled', 'spelling']],
    'decision': [['should', 'recommend', 'decision', 'decide', 'advice', 'options', 'next step', 'what to do', 'fix the', 'close', 'closing', 'shut', 'focus', 'priorit', 'risk', 'our plan', 'worth it', 'worth keeping', 'worth doing', 'stop', 'keep night', 'continue', 'fee for everyone', 'everyone paid', 'charge everyone', 'charged everyone', 'with the fee', 'the fee change']],
    'forecast': [['forecast', 'predict', 'next week', 'next month', 'next four', 'next 4', 'coming', 'expect', 'future', 'december', 'will there', 'will we', 'will be']],
    'novelty': [['novelty', 'wear off', 'wore off', 'fade', 'did it last', 'last over', 'lift by week', 'lift each week', 'lift over', 'effect last', 'lift last', 'lift change']],
    'experiment': [['free delivery', 'experiment', 'free night delivery', 'test'], ['work', 'effect', 'result', 'lift', 'change', 'impact', 'significant', 'help', 'worth', 'pay off', 'do to', 'raise', 'increase', 'assigned', 'look', 'more often', 'order more', 'bring', 'attract', 'new customer', 'fair', 'random', 'conversion', 'success', 'say', 'tell', 'show', 'happen', 'cost us', 'good idea', 'convert', 'because of', 'due to', 'waste', 'useful', 'good', 'bad']],
    'significance': [['p value', 'p-value', 'significant', 'significance', 'confidence interval']],
    'habit': [['habit', 'night users', 'night customers', 'night shoppers', 'people who order at night', 'customers who order at night'], ['during the day', 'day too', 'by day', 'day orders', 'in the day', 'daytime', 'day as well']],
}
SOURCES = {
    'cleaning': 'SELECT fix, rows_before, rows_removed, rows_after, values_changed\nFROM data_quality\nORDER BY step',
    'novelty': 'SELECT week_no, control_per_100, free_per_100, lift_pct, range_low, range_high\nFROM experiment_by_week\nORDER BY week_no',
    'experiment': 'SELECT measure, control, free_delivery, change_pct, range_95, p_value\nFROM experiment_results',
    'habit': ("SELECT night_orders_since_launch > 0       AS night_customer,\n       COUNT(*)                            AS customers,\n       AVG(orders_before_launch)           AS day_orders_before,\n"
              '       AVG(day_orders_since_launch)        AS day_orders_since\nFROM users\nGROUP BY 1\nORDER BY 1 DESC'),
}


def tidy(question):
    # Preserve decimal percentages while stripping punctuation from ordinary words.
    question = re.sub(r'(\d+)\.(\d+)\s*(%|percent)', r'\1dot\2\3', question, flags=re.I)
    text = re.sub(r"[^a-z0-9%\-: ]", ' ', question.lower().replace("'s", '').replace('’s', '').replace('–', '-').replace('₹', ' '))
    text = re.sub(r'(?<=\d)dot(?=\d)', '.', text)
    text = text.replace('free-delivery', 'free delivery')
    # Normalize paired time periods even if a noun or a preposition is repeated.
    text = re.sub(r'\b(night|day)(?: orders?| deliveries)? (and|vs|versus) (?:for |of |by |during )?(?:the )?(day|night)\b',
                  r'\1 \2 \3', text)
    text = re.sub(r'\b(post|pre|after|net)[-](refunds?|gmv|revenue)\b', r'\1 \2', text)
    return ' ' + ' '.join(_spelled(word) for word in text.split()) + ' '


# Words that carry no meaning of their own here, and words that _filters and _measure read
PLAIN = set("""a about across actually after ago all also altogether always am among amount an and any apart are as at average available be been before being below between big biggest both bottom but by came can come comes
    compare compared comparison could count data day days deliver delivered deliveries delivery did do does doing done down during each either else ever every exactly except excluding fare fewer fewest figure figures find first
    for from full gap get gets getting give given gives go goes going got group had has have having he hello help her here hey hi high higher highest his hour hours how i if in inside into is it its just kind know largest last
    latest launch launched least less let like list look low lower lowest made make makes making many may me mean median might minus more most much my near need needs new next nights no noon not now number of off on once one
    only open opening or other others our out over overall own part particular past percent percentage period place placed please pm portion possible proportion put quietest rate rates ratio really recent recently right rough
    roughly rs rupee rupees same say see seen share she should show shows since single size slot smallest so some still sum take taken tell than thank thanks that the their them then there these they thing this those through
    till time times to today together top total towards trying two three four five ten twice type typical typically under until up us use used uses using usual usually value versus via vs want was we week weeks weekend well went were what when where
    whether which while who whole whose will with within without work works working would year yes yet you your zippto placing happen happened happens midnight better best worse worst perform performing performance far earlier
    good bad big small large great real current currently main split breakdown broken wise area region location place places outlet outlets branch shop shops purchase purchases bought buy buys amount cost costs worth spent spending
    rupee inr money cash-flow per an each hour-wise compare it does change changes changed whats many-times again tried try fraction unique distinct rank ranked ranking sort sorted daily nightly above below instead waste clean cleaning only order orders liability liable liabilities coverage bears bear borne half quarter absorbs assume absorbs absorb store stores pilot projection rollout alternating retention retain retained consolidation consolidated fewer fee applies reduced negative positive happens pays deducted deducting subtract subtracting deduct net excluding post adjusted accounting cutting reducing reduced halving""".split())


def _vocabulary():
    phrases = [word for table in (METRICS, SPLITS, MEANINGS) for words, *_ in table.values() for word in words]
    phrases += [word for groups in KINDS.values() for words in groups for word in words] + list(CITIES) + list(NOT_IN_DATA) + ELSEWHERE + list(MONTHS) + [day.lower() for day in WEEKDAYS]
    phrases += ['night', 'morning', 'midday', 'afternoon', 'evening', 'daytime', 'control', 'paying', 'profitable', 'percentage', 'excluding', 'free', 'paid', 'launch', 'store', 'night15', 'save15']
    return {part for phrase in phrases for part in phrase.replace('-', ' ').split() if len(part) > 2}


def _known(word):
    return word in PLAIN or any(word == known if len(known) < 4 else word.startswith(known) for known in VOCABULARY)


def _spelled(word):
    """The word itself, or the word it is a near miss of: 'hydrabad' is read as 'hyderabad'."""
    if len(word) < 5 or _known(word) or any(char.isdigit() for char in word):
        return word
    city = difflib.get_close_matches(word, [name for name in CITIES if len(name) > 4], 1, 0.75)
    return next(iter(city or difflib.get_close_matches(word, [known for known in VOCABULARY if len(known) > 4], 1, 0.84)), word)


def left_out(question, plan):
    """The words of a question that the plan does not use, so that the answer can say so."""
    numbered = plan.get('top') or any(name in plan['filters'] for name in ('when', 'hour', 'band', 'size', 'store', 'promo'))
    known = lambda word: _known(word) or word.endswith('s') and _known(word[:-1]) or re.fullmatch(r'\d+(st|nd|rd|th|am|pm)?|\d+:\d+|\d+-\d+|s[a-z]{3}\d\d', word) and numbered
    return [word for word in dict.fromkeys(tidy(question).replace('%', ' ').split()) if not known(word.strip('-:'))]


def has(text, phrase):
    return re.search(r'(?<![a-z0-9])' + re.escape(phrase), text) is not None


def _first(text, table):
    return next((name for name, (words, *_) in table.items() if any(has(text, word) for word in words)), None)


def _metric(text):
    """The measure a question asks for. Combinations, such as "percent" with "refunded", come before single words."""
    text = re.sub(r'\bbefore (any |the )?discounts?( and refunds?)?\b', ' ', text)
    said = lambda pattern: re.search(pattern, text) is not None
    share, total, count = said(r'%|\b(share|percent|percentage|proportion|portion|fraction)\b'), said(r'\b(total|altogether|sum)\b'), said(r'\b(how many|number of|count of)\b')
    margin, per_order = said(r'\b(margin|profit\w*|loss|losses|lose|loses|losing|lost|earn\w*|money|make|made|cost us|cost zippto)\b'), said(r'\b(per|an|each|every|a|average) (\w+ )?order\b')
    # Match accounting phrases before the generic word "refund" or "discount".
    net_sales = said(r'\bnet (?:night |day )?(?:gmv|sales)\b|\b(?:gmv|sales|merchandise value) (?:after|net of|less|minus|excluding|post|adjusted for|without) (?:(?:deducting|subtracting|accounting for|removing) )?(?:all |the )?refunds?\b|\brefund.adjusted (?:gmv|sales)\b')
    if not said(r'\b(margin|profit|loss)\b') and (net_sales or said(r'\bnet (?:night |day |delivery )?revenue\b|\brevenue (?:net of|after) discounts?\b')):
        measure = 'Net GMV' if net_sales else 'Net revenue'
        if per_order or said(r'\b(average|avg|mean)\b'):
            return measure + ' per order'
        if said(r'\b(?:per|each) (user|customer)\b'):
            return measure + ' per customer'
        if said(r'\b(per day|daily|nightly|per night)\b'):
            return measure + ' a day'
        return measure
    if said(r'\bdelivery fees?\b') and not said(r'\b(free|margin|profit|contribution|revenue|refund|gmv)\b'):
        return 'Total delivery fees' if total or said(r'\bcollected\b') else 'Delivery fee per order'
    if not margin and said(r'\bgross revenue\b'):
        return 'GMV'
    if margin and said(r'\b(before|excluding|without) (any |the )?refunds?\b'):
        text = re.sub(r'\b(before|excluding|without) (any |the )?refunds?\b', ' ', text)
    money_total = not per_order and (total or said(r'\b(most money|biggest loss|largest loss|how much)\b'))
    before_store = said(r'\b(without|before|excluding|ignoring|leaving out) (the |a )?(night )?store( costs?)?\b')
    if margin and (before_store or said(r'\brefund') and said(r'\b(margin|profit\w*|loss|losses|lose|loses|lost|losing|earn\w*|made)\b')):
        suffix = (' after refunds' if said(r'\brefund') else '') + (' before store cost' if before_store else '')
        return ('Total margin' if money_total else 'Margin') + suffix
    if margin and not per_order and said(r'\b(most money|biggest loss|largest loss)\b'):
        return 'Total margin'
    if said(r'\brefund'):
        if said(r'\b(margin|profit\w*|loss|losses|lose|losing|earn\w*)\b'):
            return 'Margin after refunds'
        if said(r'\brefund rate'):
            return 'Refund rate'
        if share and said(r'\borders?\b'):
            return 'Share of orders refunded'
        if count or said(r'\brefunded orders\b'):
            return 'Orders refunded'
        return 'Refunds' if total or said(r'\b(how much|amount|value|money)\b') else 'Refund rate'
    if (margin or per_order) and said(r'\b(without|before|excluding|ignoring|leaving out) (the |a )?(night )?store( cost)?\b'):
        return 'Margin before store cost'
    if any(has(text, word) for word in METRICS['On-time rate'][0]):
        return 'On-time rate'
    if said(r'\bcustomers?\b.*\b(more than once|twice|two or more|2 or more|again)\b') and count and not share:
        return 'Repeat customers'
    if share and said(r'\b(ordered|order|placed|customers?|users?)\b') and said(r'\b(twice|two or more|2 or more|more than once)\b'):
        return 'Repeat rate'
    if share and said(r'\borders?\b') and not said(r'\b(night share|repeat|again|customers? order)\b') and not margin:
        other = [name for name in _filters(text) if name not in ('part', 'when')] or said(r'\b(promo|coupon|code)\b') or not _filters(text).get('part') and not said(r'\bnight\b')
        if other and not said(r'\b(are|is|were|was|come|comes|came|placed|happen\w*|ordered) (at |during |in the |for |from )?night\b'):
            return 'Share of orders'
    if count and margin and said(r'\b(stores|cities)\b'):
        return 'Margin per order'
    if has(text, 'orders per store') or has(text, 'orders a store') or _first(text, {'Orders per store per night': METRICS['Orders per store per night'], 'Orders needed to break even': METRICS['Orders needed to break even']}) == 'Orders per store per night':
        return 'Orders per store per night'
    if said(r'\borders?\b.*\brider\b') and said(r'\b(per|each|a|every|average) (night |day )?rider\b'):
        return 'Orders per rider'
    if said(r'\b(per|each|a|every|average|typical) (night |day )?(customer|user|person|shopper)\b') and not said(r'\border (value|size)\b'):
        if margin and not said(r'\border'):
            return 'Margin per customer'
        if said(r'\b(gmv|spend|spends|spent|spending|sales|revenue|worth)\b'):
            return 'GMV per customer'
        if said(r'\borders?\b'):
            return 'Orders per customer'
    if said(r'\b(customers?|users?|people|shoppers?)( who)? order (more|most|the most|less|least)\b') and not said(r'\b(what time|when|which (hour|day|week)|what (hour|day|week))\b'):
        return 'Orders per customer'
    if said(r'\b(per|a|each|every) (single )?(night|day)\b(?! (orders?|deliver\w*|stores?|customers?|users?|riders?|time|of the week)\b)|\b(daily|nightly)\b') and not per_order and _first(text, {'Orders needed to break even': METRICS['Orders needed to break even']}) is None:
        if margin and not said(r'\border'):
            return 'Margin a day'
        if said(r'\b(gmv|sales|revenue)\b'):
            return 'GMV a day'
        if said(r'\borders?\b') and not said(r'\border (value|size)\b'):
            return 'Orders a day'
    if total or said(r'\bhow much (discount|did we discount)'):
        for word, name in (('discount', 'Total discount'), ('rider', 'Total rider cost'), ('store cost', 'Total store cost')):
            if has(text, word) and not per_order and not said(r'\bnumber\b'):
                return name
    if margin and not per_order and (total or said(r'\b(how much|what) (money )?(did|do|does|have|has|is|are|was|were)\b.*\b(lose|lost|losing|earn|earned|make|made|making|cost us|cost zippto)\b')):
        return 'Total margin'
    name = _first(text, METRICS)
    if name == 'Customers' and said(r'\b(people|customers|users) order\b') and said(r'\b(what time|when)\b'):
        return 'Orders'
    return 'Orders' if name in ('Customers', 'Discount per order') and said(r'\b(how many|number of|count of) (\w+ ){0,2}?orders\b') else name   # "how many orders did paying customers place"


_HOUR = r'(\d{1,2})(?::00)? ?(am|pm)?'


def _clock(number, half):
    return int(number) % 12 + 12 * (half == 'pm') if half else int(number)


def _hours(text):
    """A stretch of hours, such as "after 10 pm" or "between 1 and 3 am": (SQL condition, words)."""
    text = re.sub(r'\bmidnight\b', '12 am', re.sub(r'\bnoon\b', '12 pm', text))
    both = re.search(rf'\b(?:between|from)? ?{_HOUR} (?:and|to|till|until|-) {_HOUR}\b', text)
    if both and (both.group(4) or re.search(r'\d:00', both.group())):
        start, end = _clock(both.group(1), both.group(2) or both.group(4)), _clock(both.group(3), both.group(4))
        if start < 24 and end <= 24 and start != end:
            return (f'order_hour >= {start} AND order_hour < {end}' if start < end else f'order_hour >= {start}' if end == 0 else f'(order_hour >= {start} OR order_hour < {end})', f'from {start:02d}:00 to {end:02d}:00')
    one = re.search(rf'\b(after|from|since|before|until|till) {_HOUR}\b', text)
    if one and (one.group(3) or ':00' in one.group()):
        hour = _clock(one.group(2), one.group(3))
        if one.group(1) in ('after', 'from', 'since'):
            return (f'order_hour >= {hour}' + (' AND order_hour < 4' if hour < 4 else ''), f'from {hour:02d}:00' + (' to 04:00' if hour < 4 else ''))
        return ("day_part = 'Day'", 'before midnight') if hour == 0 else (f'order_hour < {hour}', f'before {hour:02d}:00')
    return None


def _dates(text):
    """A day or a stretch of days, such as "from 5 to 11 October": (SQL condition, words)."""
    names = '|'.join(f'{name[:3]}(?:{name[3:]})?' for name in MONTHS)
    text = re.sub(rf'\b({names}) (\d{{1,2}})(?:st|nd|rd|th)?\b', r'\2 \1', re.sub(r'(\d)(st|nd|rd|th)\b', r'\1', text).replace(' of ', ' '))
    month = lambda word: next(number for name, number in MONTHS.items() if word.startswith(name[:3]))
    write, show = lambda day, name: f"DATE '2026-{month(name):02d}-{int(day):02d}'", lambda day, name: f'{int(day)} {list(MONTHS)[month(name) - 8].title()}'
    both = re.search(rf'\b(\d{{1,2}})(?: ({names}))? (?:and|to|till|until|through|-) (\d{{1,2}}) ({names})\b', text) or re.search(rf'\b(\d{{1,2}}) ({names}) (?:and|to|till|until|through|-) (\d{{1,2}})()\b(?! ?(?:am|pm))', text)
    if both and 0 < int(both.group(1)) <= 31 and 0 < int(both.group(3)) <= 31:
        start, end = (both.group(1), both.group(2) or both.group(4)), (both.group(3), both.group(4) or both.group(2))
        return f'order_date BETWEEN {write(*start)} AND {write(*end)}', f'{show(*start)} to {show(*end)}'
    one = re.search(rf'\b(?:(since|from|after|before|until|till) )?(\d{{1,2}}) ({names})\b', text)
    if one and 0 < int(one.group(2)) <= 31:
        day = (one.group(2), one.group(3))
        sign, word = {'since': ('>=', 'from '), 'from': ('>=', 'from '), 'after': ('>', 'after '), 'before': ('<', 'before '), 'until': ('<=', 'up to '), 'till': ('<=', 'up to ')}.get(one.group(1), ('=', ''))
        return f'order_date {sign} {write(*day)}', word + show(*day)
    return None


def _filters(text):
    """What the question limits the answer to: {name: (SQL condition, words for the answer)}."""
    found = {}
    cities = list(dict.fromkeys(city for word, city in CITIES.items() if re.search(rf'\b{word}\b', text)))
    without = re.search(r'\b(excluding|exclude|except|without|other than|apart from|but not|besides|leaving out|leave out|ignoring|not in|outside)\b(?: for| in)?((?: and| or' + ''.join(f'| {word}' for word in CITIES) + r')+)', text)
    if without:
        cut = list(dict.fromkeys(city for word, city in CITIES.items() if re.search(rf'\b{word}\b', without.group(2))))
        kept = [city for city in dict.fromkeys(CITIES.values()) if city not in cut] if set(cut) >= set(cities) else [city for city in cities if city not in cut]
        if cut and kept:
            found['city'] = (f"city IN ({', '.join(map(repr, kept))})", 'without ' + ' or '.join(cut))
    if cities and 'city' not in found:
        found['city'] = (f"city IN ({', '.join(repr(city) for city in cities)})", ' and '.join(cities))
    store = re.search(r'\bs(ben|mum|gur|hyd)\d\d\b', text)
    if store:
        found['store'] = (f"store_id = '{store.group().upper()}'", f'store {store.group().upper()}')
    stretch = _hours(text)
    clock = re.search(r'\b(\d\d?):00\b', text) or re.search(r'\b(\d\d?) ?(am|pm)\b', text)
    if stretch:
        found['hour'] = stretch
    elif clock and int(clock.group(1)) < 24:
        hour = int(clock.group(1))
        if clock.lastindex == 2:
            hour = hour % 12 + 12 * (clock.group(2) == 'pm')
        found['hour'] = (f'order_hour = {hour}', f'at {hour:02d}:00')
    band = next((name for name in BANDS if has(text, name[:5])), None) or next((name for name in BANDS[1:5] if has(text, f'in the {name[6:].lower()}') or has(text, f'{name[6:].lower()} orders')), None)
    if band and 'hour' not in found:
        found['band'] = (f"hour_band = '{band}'", f'{band[:2]}:00 to {band[3:5]}:00')
    if re.search(r'\b(by day|for (?:the )?day|during the day|day (?:margin|profit|loss|repeat|gmv|aov|refund|orders|net|revenue)|daytime|day time|day only|only day|in the day|day deliver\w*)\b', text):
        found['part'] = ("day_part = 'Day'", 'day')
    elif re.search(r'\b(night|nights|midnight|nighttime)\b', text):
        found['part'] = ("day_part = 'Night'", 'night')
    if re.search(r'\b(free delivery|free group|free night delivery|get it free)\b', text):
        found['group'] = ("experiment_group = 'free_delivery'", 'free delivery group')
    elif re.search(r'\b(control|paying|paid|who pay|pays)\b', text):
        found['group'] = ("experiment_group = 'control'", 'paying group')
    between = re.search(r'\bbetween (?:rs |inr )?(\d{3,5}) (?:and|to) (?:rs |inr )?(\d{3,5})\b', text)
    if between:
        found['size'] = (f'gmv BETWEEN {between.group(1)} AND {between.group(2)}', f'baskets from ₹{int(between.group(1)):,} to ₹{int(between.group(2)):,}')
    size = re.search(r'\b(under|below|less than|smaller than|over|above|more than|bigger than|at least) (?:rs |inr |rupees )?(\d{2,5})\b(?! ?(?:%|orders|minutes|min|percent|times|am|pm|a m|p m|aug|sep|oct|nov))', text)
    if size:
        sign = '<' if size.group(1) in ('under', 'below', 'less than', 'smaller than') else '>=' if size.group(1) == 'at least' else '>'
        found['size'] = (f'gmv {sign} {size.group(2)}', f'baskets {size.group(1)} ₹{int(size.group(2)):,}')
    promo = re.search(r'\b(night15|save15)\b', text)
    if promo:
        found['promo'] = (f"promo_code = '{promo.group().upper()}'", f'promo code {promo.group().upper()}')
    elif re.search(r'\b(with|had|have|has|got|get|use|uses|used|using) (a |any |the )?(discount|promo|promo code|coupon)\b', text):
        found['promo'] = ("promo_code <> 'NO_PROMO'", 'with a promo code')
    elif re.search(r'\b(without|no) (a |any )?(discount|promo|promo code|coupon)\b', text):
        found['promo'] = ("promo_code = 'NO_PROMO'", 'without a promo code')

    days = [number for number, name in enumerate(WEEKDAYS, 1) if re.search(rf'\b{name.lower()}s?\b', text)]
    if days:
        found['weekday'] = (f"isodow(order_date) IN ({', '.join(map(str, days))})", ' and '.join(WEEKDAYS[number - 1] + 's' for number in days))

    stretch = re.search(r'\b(from |between )?weeks? (\d{1,2}) (to|till|until|through|-|and) (?:week )?(\d{1,2})\b', text) or re.search(r'\b(from |between )?weeks? (\d{1,2})(-)(\d{1,2})\b', text)
    ends = re.search(r'\b(first|last|past|latest|recent|final|opening) (\d\d?|two|three|four|five|six|seven|eight|ten) weeks\b', text)
    weeks = list(dict.fromkeys(int(number) for number in re.findall(r'\bweeks? (\d{1,2})\b', text)))
    month = next((number for name, number in MONTHS.items() if re.search(rf'\b{name[:3]}(?:{name[3:]})?\b', text)), None)
    if stretch and (stretch.group(1) or stretch.group(3) != 'and'):
        found['when'] = (f'week_no BETWEEN {stretch.group(2)} AND {stretch.group(4)}', f'weeks {stretch.group(2)} to {stretch.group(4)}')
    elif ends and 0 < int(NUMBER_WORDS.get(ends.group(2), ends.group(2) if ends.group(2).isdigit() else 0)) <= 8:
        number = int(NUMBER_WORDS.get(ends.group(2), ends.group(2)))
        start = 9 if ends.group(1) in ('first', 'opening') else 17 - number
        found['when'] = (f'week_no BETWEEN {start} AND {start + number - 1}', f"the {'first' if start == 9 and number < 8 else 'last'} {ends.group(2)} weeks" + (' of night delivery' if start == 9 else ''))
    elif len(weeks) > 1:
        found['when'] = (f"week_no IN ({', '.join(map(str, weeks))})", 'weeks ' + ' and '.join(map(str, weeks)))
    elif weeks:
        found['when'] = (f'week_no = {weeks[0]}', f'week {weeks[0]}')
    elif month and re.search(r'\b(first|last) week of\b', text):
        first, name = ' first week of' in text, list(MONTHS)[month - 8].title()
        end = {8: 31, 9: 30, 10: 31, 11: 22}[month]
        found['when'] = (f"order_date BETWEEN DATE '2026-{month:02d}-{1 if first else end - 6:02d}' AND DATE '2026-{month:02d}-{7 if first else end:02d}'", f'{1 if first else end - 6} to {7 if first else end} {name}')
    elif re.search(r'\b(last|latest|most recent) week\b', text):
        found['when'] = ('week_no = 16', 'the last week')
    elif re.search(r'(?<!after the )(?<!after )\b(first|opening|launch) week\b', text):
        found['when'] = ('week_no = 9', 'the first week of night delivery')
    elif _dates(text):
        found['when'] = _dates(text)
    elif month:
        found['when'] = (f'month(order_date) = {month}', list(MONTHS)[month - 8].title())
    elif re.search(r'\b(all weeks|16 weeks|sixteen weeks|all time|whole period|before and after|before or after|before vs after|before versus after)\b', text):
        found['when'] = ('TRUE', 'all 16 weeks')
    elif re.search(r'\bbefore (the )?(night )?(delivery )?launch', text):
        found['when'] = ("period = 'Before launch'", 'before the launch')
    elif re.search(r'\b(since|after) (the )?launch', text):
        found['when'] = ("period = 'Since launch'", 'since the launch')
    return found


ONE_OF = {'city': 'City', 'store': 'Store', 'hour': 'Hour', 'week': 'Week', 'weekday': 'Weekday', 'day': 'Weekday', 'group': 'Group', 'promo': 'Promo code', 'hour band': 'Hour band', 'experiment group': 'Group'}
BEST = r'\b(highest|lowest|most|least|best|worst|top|bottom|biggest|largest|smallest|fewest|busiest|quietest|slowest|fastest|quickest|strongest|weakest)\b'


def _measure(text, before):
    """The plan of a question about the orders. A question that only changes part of the last one keeps the rest of it."""
    metric, swapped = _metric(text), False
    if metric is None and before and before.get('kind') == 'measure':   # "in total instead", "per order instead"
        metric = TOTALS.get(before['metric']) if re.search(r'\b(total|altogether)\b', text) else {total: each for each, total in TOTALS.items()}.get(before['metric']) if re.search(r'\b(average|per order|each order)\b', text) else None
        swapped = metric is not None
    elif before and before.get('metric') in TOTALS.values() and re.search(r'^ (and |now |as )?(the )?(average|per order|an order|each order)( instead)? $', text):
        metric, swapped = {total: each for each, total in TOTALS.items()}[before['metric']], True
    # "at the store" and "per store" name a place, and "night vs day" names a split, so those words alone do not ask for a measure
    splits = [name for name, (words, *_) in SPLITS.items() if any(has(text, word) for word in words)]
    pair = re.search(r'\bby (hour band|experiment group|\w+) and (?:by )?(hour band|experiment group|\w+)', text)
    named = re.search(r'\b(city|store|hour|week|weekday|day) (?:with|that has|has|having) the\b', text)   # "the store with the highest GMV"
    if named and ONE_OF[named.group(1)] not in splits:
        splits.append(ONE_OF[named.group(1)])
    best = re.search(BEST[:-2] + r' (?:\w+ ){0,2}?(city|store|hour|week|weekday|day)\b', text)   # "the busiest hour", "worst night store"
    for word in (pair.groups() if pair else ()) + ((best.group(2),) if best and not re.search(r'\bper (night|day)\b', best.group()) else ()):
        if word in ONE_OF and ONE_OF[word] not in splits and not (word == 'day' and 'Day or night' in splits):
            splits.append(ONE_OF[word])
    city = _filters(text).get('city', ('', ''))[1]
    if metric is None and re.search(r'\b(better|worse|doing|perform\w*|fare|faring|compare|compared|weak|weaker|strong|stronger)\b', text) and (splits and 'Day or night' not in splits or _filters(text)) and not before:
        metric = 'Margin per order'
    if metric is None and re.search(r'\b(best|worst)\b', text) and splits:
        metric = 'Margin per order'
    elif metric is None and re.search(r'\b(most|least|used|use)\b', text) and splits:
        metric = 'Orders'
    if metric == 'Stores' and 'Store' in splits:
        splits.remove('Store')
    filters = _filters(text)
    if 'promo' in filters and 'Promo code' in splits and not re.search(r'\b(by|each|which|per|with and without) (a )?(promo|coupon)', text):   # "what share of orders use a promo code"
        splits.remove('Promo code')
    if re.search(r'\bwith and without\b', text):
        filters.pop('promo', None)
    if metric == 'Share of orders' and not splits and not set(filters) - {'part', 'when'}:
        metric = 'Night share'
    if metric == 'Orders needed to break even':
        filters['part'] = ("day_part = 'Night'", 'night')
        if 'Store' in splits and not re.search(r'\b(by|each|every|which) (night )?store|\bstores\b', text):
            splits.remove('Store')
    if metric in ('Orders a day', 'GMV a day', 'Margin a day') and not re.search(r'\b(by week|week by week|weekly|trend|over time|each week|per week)\b', text):
        splits = [name for name in splits if name != 'Week']
    if 'Orders per store per night' == metric and 'Store' in splits and not re.search(r'\b(by|each|every|which) (night )?store', text):
        splits.remove('Store')
    if 'Hour band' in splits and 'Hour' in splits:
        splits.remove('Hour')
    if 'Week' in splits and 'Weekday' in splits and not re.search(r'\b(week|weekly)\b', text.replace('of the week', '')):
        splits.remove('Week')
    if 'Before and after launch' in splits and 'Week' in splits:
        splits.remove('Week')
    if len(filters.get('city', ('', ''))[1].split(' and ')) > 1 and 'City' not in splits and metric != 'Share of orders':
        splits.append('City')
    if ' and ' in filters.get('when', ('', ''))[1] and filters['when'][1].startswith('weeks ') and 'Week' not in splits:
        splits.append('Week')
    if 'Group' in splits:
        filters.pop('group', None)
    if 'Day or night' in splits or metric == 'Night share':
        filters.pop('part', None)
    everywhere = not city.startswith('without') and re.search(r'\b(all cities|all four cities|every city|overall|everywhere)\b', text)
    if everywhere and 'City' in splits and not re.search(r'\b(each|which|by|per) (city|cities)\b', text):
        splits.remove('City')
    # A lower bound like "at least one" is not a request for the lowest-ranked city.
    text = re.sub(r'\bat (?:least|most)\b', '', text)
    top = re.search(r'\b(?:top|best|worst|bottom|highest|lowest|busiest|quietest) (\d\d?|two|three|four|five|ten)\b', text)
    low = bool(re.search(r'\b(most negative|lowest|least|smallest|bottom|quietest|fewest|fastest|quickest|weakest)\b', text))
    if metric:
        bad = METRICS[metric][3]
        if re.search(r'\b(worst|loses|lose|losing|lost|loss)\b', text) and not bad or re.search(r'\bbest\b', text) and bad:
            low = True
    elif before and before.get('metric') and re.search(r'\b(worst|best)\b', text):
        low = (re.search(r'\bworst\b', text) is not None) != METRICS[before['metric']][3]
    if not top:
        top = re.search(r'\b(?:which|the|show|what) (\d\d?|two|three|four|five|ten) (?:night )?(?:stores|hours|weeks|cities)\b', text) if re.search(BEST, text) else None
    superlative = bool(re.search(BEST, text))
    sorting = low or superlative

    if len(filters.get('weekday', ('', ''))[1].split(' and ')) > 1 and 'Weekday' not in splits:
        splits.append('Weekday')

    narrows = lambda name: FILTER_OF.get(name) in filters and not (name == 'City' and city.startswith('without'))   # "without Mumbai" keeps a list of cities
    carries = before and before.get('kind') == 'measure' and (metric is None or swapped or re.match(r' (and|what about|how about|now|only|just|same|also|but|then|show)\b', text))
    if carries and (metric or splits or filters or sorting or everywhere):
        merged = {**before['filters'], **filters}
        kept = [name for name in before['splits'] if not narrows(name)]
        if everywhere:
            merged.pop('city', None), merged.pop('store', None)
        if 'city' in filters and 'store' in before['filters'] and 'store' not in filters:
            merged.pop('store')
        for name in splits:
            if FILTER_OF.get(name) not in filters:
                merged.pop(FILTER_OF.get(name), None)
        new = splits if splits else kept
        return {'kind': 'measure', 'metric': metric or before['metric'], 'splits': new[:2], 'filters': merged, 'low': low if sorting else before['low'],
                'top': int(NUMBER_WORDS.get(top.group(1), top.group(1))) if top else None}
    if metric is None:
        return None
    if superlative and not splits and not re.search(r'\b(at most|most of)\b', text):
        return {'kind': 'measure', 'metric': metric, 'splits': ['City'], 'filters': filters, 'low': low, 'top': int(NUMBER_WORDS.get(top.group(1), top.group(1))) if top else None}
    return {'kind': 'measure', 'metric': metric, 'splits': splits[:2], 'filters': filters, 'low': low, 'top': int(NUMBER_WORDS.get(top.group(1), top.group(1))) if top else None}


def _place(text):
    """The city or cities a saved answer is asked for."""
    city = _filters(text).get('city')
    return (city[0], 'the cities other than' + city[1][7:]) if city and city[1].startswith('without') else city


BASELINE = 'As it is now'
FEE = '₹25 fee for everyone'
ROLLOUT = '₹25 fee and fewer stores'
PILOT = 'Alternating pilot'


def _scenario(text, before):
    """Resolve scenario assumptions before 'pays', 'stores' or 'refunds' become filters."""
    prior = before or {}
    city = _place(text)
    said = lambda pattern: re.search(pattern, text) is not None
    def clarify(message):
        return {'kind': 'unknown', 'why': message}

    numbers = re.findall(r'(?<![\d-])(\d+(?:\.\d+)?)\s*(?:%|percent\b)', text)
    share = float(numbers[0]) if numbers else 50 if said(r'\bhalf\b') else 25 if said(r'\bquarter\b') else None
    if said(r'\bper assigned (user|customer)\b') and said(r'\b(gmv|revenue|sales)\b'):
        return clarify('The experiment reports order value per order. Ask for net revenue or GMV per active customer, or for night orders per assigned user.')
    if len(numbers) > 1 or said(r'-\d+\s*(%|percent)') or share is not None and share > 100:
        return clarify('Use one percentage between 0% and 100% and specify whether it refers to refunds or demand retention.')
    refund = said(r'\brefund\w*')
    forecast = any(has(text, w) for w in KINDS['forecast'][0]) or said(r'\b(projected|projection|outlook)\b')
    pilot = said(r'\b(pilot|alternating|matched weekdays)\b')
    rollout = said(r'\b(two|2|twelve|12)[ -](?:night )?stores?\b|\b(fewer stores|consolidat\w*|rollout|reduced footprint|halving (?:the )?stores|(?:stores? )?from (?:4|four) to (?:2|two))\b')
    fee = said(r'\b(?:25 (?:night |delivery )?fee|(?:at|with|charge|charging) (?:rs |inr )?25|25 for (?:all|everyone)|universal fee|fee for (?:all|everyone)|everyone (pays|paid)|charge everyone|with the fee|all paying|16[ -]stores?)\b')
    baseline = said(r'\b(baseline|status quo|nothing changes|as it is now|current plan)\b')
    retained = said(r'\b(retention|retained|retain|kept|keep demand|demand stays)\b')
    if said(r'\b(net revenue|gmv|net sales)\b') and said(r'\b(margin|profit|loss)\b') and not said(r'\brefund rate\b'):
        return clarify('Please ask about one measure at a time, such as net revenue, net GMV or contribution margin.')
    if refund and said(r'\b(revenue|gmv|sales)\b') and said(r'\b(margin|revenue and|and revenue)\b'):
        return clarify('Please choose one measure at a time. Try net GMV, net revenue or total margin after refunds.')
    if refund and said(r'\brevenue\b'):
        return clarify('Do you mean net GMV (GMV less refunds), net revenue (22% of the discounted basket plus fees), or margin after refunds?')
    liability = refund and (said(r'\b(liabilit\w*|absorbs?|bears?|borne|liable|zippto pays|pay for|covers?|exposure|break.even)\b')
                            or share is not None and said(r'\b(margin|profit|loss|of (the )?refunds?)\b'))
    if not liability and refund and said(r'\b(gmv|sales|merchandise value)\b') and _metric(text) not in ('Refund rate', 'Orders refunded') and not _metric(text).startswith('Net GMV'):
        return clarify('Do you want GMV after refunds, total refunds or the refund rate?')
    if share is not None and refund and not liability:
        return clarify('Please specify a share of refunds borne by Zippto, or ask for the observed refund rate.')
    if liability or (prior.get('kind') == 'liability' and share is not None and not retained and not forecast):
        if city or pilot or forecast or retained or said(r'\b(16|sixteen|four|4)[ -](stores?|weeks?)\b|\b(per order|daytime|by city|control)\b'):
            return clarify('Refund liability is modelled for all four cities combined over the historical eight weeks, with 12 stores, ₹25 and full retention. Ask for one refund share on that basis.')
        if said(r'\b(third|quarters|thirds|fourth|fifth)\b'):
            return clarify('Please specify the refund liability as a percentage.')
        if share is None and said(r'\b(all|full|fully|every)\b'):
            share = 100
        if share is None and said(r'\b(no|zero|none)\b'):
            share = 0
        if share is None and said(r'\d') and not rollout:
            return clarify('Please express the refund share as a percentage from 0 to 100.')
        return {'kind': 'liability', 'share': share}
    prior_forecast = prior.get('kind') == 'forecast'
    follow = prior_forecast and (city and _metric(text) is None or said(r'^ (and|what about|how about|instead|now|with|only|same|by city|all cities)\b'))
    if follow and not (forecast or pilot or rollout or fee or retained or baseline) and _metric(text) not in (None, 'Orders', 'Total margin', 'Margin per order'):
        follow = False
    if (forecast or pilot or rollout) and said(r'\b(save|saving|savings|saves)\b'):
        return clarify('Savings depend on the comparison schedule. Decision compares the full four-week pilot, 16 stores and 12 stores at the same fee.')
    if forecast and said(r'\b(\d+)\s+(?:delivery |night )?fee\b') and not said(r'\b25 (?:delivery |night )?fee\b'):
        return clarify('Only the current fee mix and the universal ₹25 fee are modelled.')
    if forecast or pilot or rollout or retained or follow:
        if said(r'\b(why|how much demand|how many more|probability|confidence interval)\b') or said(r'\b(pilot|rollout)\b') and said(r'\b(compare|versus|vs)\b'):
            return clarify('Choose one plan and ask for its four-week orders or contribution. Decision compares the pilot and rollout.')
        if said(r'\b(?:next|over|for) (?:the )?(?:two|2|three|3|five|5|six|6|eight|8|12) weeks?\b|\bnext year\b'):
            return clarify('The forecast is for 23 November to 20 December 2026. Ask for that four-week period.')
        if refund or said(r'\b(revenue|gmv|aov|repeat|rider|discount|on.time|daytime|day orders|by hour|per customer|per order|by store|per store|refunds?)\b'):
            return clarify('The forecast covers total night orders and contribution by city. For other measures, ask about observed orders since launch.')
        counts = re.findall(r'\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|twelve|sixteen)[ -](?:night )?stores?\b', text)
        if any(count not in ('2','two','4','four','12','twelve','16','sixteen') for count in counts):
            return clarify('The plans cover four stores per city, or two in Gurugram and Hyderabad with a ₹25 fee. Which plan do you want?')
        if follow and said(r'\b(four|4)[ -]stores?\b') and not (pilot or rollout or baseline):
            fee = prior.get('scenario') != BASELINE or fee
        if (baseline and (pilot or rollout or fee)) or (rollout or pilot) and said(r'\b(free delivery|no fee|16[ -]stores?)\b'):
            return clarify('Please choose one plan. Consolidation and the alternating pilot both assume a ₹25 fee for everyone.')
        if follow and not city and not said(r'\b(all cities|everywhere|by city|overall)\b'):
            city = prior.get('city')
        default = prior.get('scenario', BASELINE) if follow else BASELINE
        scenario = PILOT if pilot else ROLLOUT if rollout else FEE if fee else BASELINE if baseline else default
        if scenario == ROLLOUT and city and city[1] in ('Bengaluru','Mumbai') and said(r'\b(two|2)[ -](?:night )?stores?\b'):
            return clarify('Only Gurugram and Hyderabad have a two-store scenario. Bengaluru and Mumbai each keep four stores.')
        if retained or share is not None:
            if not retained or share not in (80,85,90,95,100) or city or scenario not in (PILOT,ROLLOUT) or said(r'\b(by city|next week)\b') or (said(r'\borders\b') and not said(r'\b(margin|loss|profit|contribution)\b')):
                return clarify('Ask for network margin under the pilot or rollout at 80%, 85%, 90%, 95% or 100% retention in the two test cities.')
            return {'kind': 'retention', 'scenario': scenario, 'share': int(share)}
        next_week = said(r'\bnext week\b')
        if next_week and (scenario != BASELINE or said(r'\b(margin|profit|loss)\b')):
            return clarify('Only baseline demand is available for next week. Ask for four-week totals to compare plans or margin.')
        return {'kind': 'forecast', 'city': city, 'scenario': scenario, 'next_week': next_week}
    return None


def understand(question, before=None):
    """The plan behind a question: {'kind': ..., ...}. kind is 'unknown', with a reason, when there is no answer in the data."""
    # A parenthetical cost build-up defines contribution, not a second metric.
    if re.search(r'\b(?:contribution )?margin\b', question, re.I):
        question = re.sub(r'\(\s*net revenue after discounts?[^()]*\bminus\b[^()]*\bstore costs?[^()]*\)', '', question, flags=re.I)
    text = tidy(question)
    if len(text) < 3:
        return {'kind': 'unknown', 'why': 'Type a question first.'}
    away = next((word.title() for word in ELSEWHERE if re.search(rf'\b{word}\b', text)), None)
    if away:
        return {'kind': 'unknown', 'why': f'Zippto delivers in Bengaluru, Mumbai, Gurugram and Hyderabad. There are no orders from {away}.'}
    missing = next((what for word, what in NOT_IN_DATA.items() if re.search(rf'\b{word}s?\b', text) and not (word == 'new customer' and has(text, 'free'))), None)
    if re.search(r'\bmedian\b', text) and _metric(text) != 'Delivery minutes':
        return {'kind': 'unknown', 'why': 'Only delivery time uses a median here. Order value and margin are averages, so ask for the average instead.'}
    if missing:
        return {'kind': 'unknown', 'why': f'There is no answer here about {missing}. The page covers orders, customers, stores, times, costs, discounts and refunds.'}

    if re.search(r'\bwhich (customer|user|person|people|rider)s?\b(?! group)', text):
        return {'kind': 'unknown', 'why': 'This page does not single out customers or riders. Ask how many there are, or how much they order on average.'}
    scenario = _scenario(text, before)
    if scenario:
        return scenario
    strange = re.search(r'\b(?:which|what) (\w+)\b', text)
    if strange and not _known(strange.group(1)) and not _known(strange.group(1).rstrip('s')) and not strange.group(1)[0].isdigit():
        return {'kind': 'unknown', 'why': f'There is nothing here about “{strange.group(1)}”. The page covers orders, customers, stores, times, costs, discounts and refunds.'}

    meaning = re.match(r' (?:what is|what are|what does|define|explain|meaning of|what do you mean by)(?: a| an| the)? (.+?)(?: mean| means| stand for)? $', text)
    if meaning and not (re.match(r' what (is|are) the ', text) and _metric(text)):   # "what is the order value" asks for the number
        term = meaning.group(1).strip()
        name = next((name for name, (words, _) in MEANINGS.items() if term in words or term.rstrip('s') in words), None)
        if name:
            return {'kind': 'meaning', 'term': name}

    if re.match(r' (and )?why\b', text) or has(text, 'reason') or has(text, 'cause'):
        measure = _measure(text, before) or before or {}
        if measure.get('kind') != 'measure':
            measure = {'kind': 'measure', 'metric': 'Margin per order', 'splits': [], 'filters': {}, 'low': True, 'top': None}
        if measure['metric'] in ('Margin per order', 'Total margin', 'Orders per store per night'):
            return {'kind': 'why', 'city': measure['filters'].get('city'), 'before': measure}
        if measure['metric'] == 'On-time rate':
            return {'kind': 'why late'}
        return {'kind': 'unknown', 'why': f"The data shows where {measure['metric'].lower()} differs, but not why. Try it by city, hour or week.", 'before': measure}

    if re.search(r'\b(difference between|compare|against) (a )?(night|day)( orders?| delivery)? (and|with|to|against) (a )?(night|day)\b', text) and _metric(text.replace('orders', '').replace('order', '')) is None:
        return {'kind': 'why', 'city': _filters(text).get('city'), 'before': None}
    if re.search(r'\b(take|took|taken|taking|steal|stole|cannibali[sz]\w*)\b', text) and re.search(r'\b(day|daytime)\b', text):
        return {'kind': 'measure', 'metric': 'Orders', 'splits': ['Before and after launch'], 'filters': {'part': ("day_part = 'Day'", 'day'), 'when': ('TRUE', 'eight weeks before and eight weeks after the launch')}, 'low': False, 'top': None}
    for kind, groups in KINDS.items():
        if all(any(has(text, word) for word in words) for words in groups):
            if kind == 'decision' and (re.search(r'\bclose (to|by)\b', text) or has(text, 'free') and has(text, 'worth')) or kind == 'habit' and has(text, 'margin'):
                continue
            return {'kind': 'experiment' if kind == 'significance' else kind, 'city': _place(text)}
    if before and before['kind'] in ('forecast', 'decision') and _metric(text) is None and 'city' in _filters(text):
        return {'kind': before['kind'], 'city': _place(text)}
    plan = _measure(text, before)
    return plan or {'kind': 'unknown', 'why': 'That did not match anything in the data. Name something to measure, such as orders, margin, order value, repeat rate, delivery time or refunds.'}


def scope(plan):
    """The filters of a plan in words, such as 'night, Mumbai, since the launch'."""
    filters = plan['filters']
    return ', '.join([filters[name][1] for name in ('part', 'city', 'store', 'hour', 'band', 'weekday', 'group', 'size', 'promo') if name in filters] + [filters.get('when', ('', 'since the launch'))[1]])


def to_sql(plan):
    if plan['kind'] in SOURCES:
        return SOURCES[plan['kind']]
    where_city = lambda word='WHERE': f"\n{word} {plan['city'][0]}" if plan.get('city') else ''
    if plan['kind'] == 'liability':
        if plan['share'] is None:
            return 'SELECT liability_pct, margin, break_even_pct FROM refund_sensitivity ORDER BY liability_pct'
        pct = float(plan['share'])
        if pct in (0,25,50,75,100):
            return f'SELECT * FROM refund_sensitivity WHERE liability_pct = {pct}'
        return (f'SELECT {pct} AS liability_pct, ROUND(MAX(margin) - (MAX(margin) - MIN(margin)) * {pct}/100, 2) AS margin,\n'
                '       MAX(break_even_pct) AS break_even_pct FROM refund_sensitivity')
    if plan['kind'] == 'retention':
        return f"SELECT * FROM pilot_sensitivity WHERE retained_pct = {int(plan['share'])}"
    if plan['kind'] == 'forecast':
        scenario = plan.get('scenario', BASELINE)
        if scenario == PILOT:
            return 'SELECT city, orders, pilot_margin AS margin FROM pilot_budget' + where_city() + '\nORDER BY orders DESC'
        if scenario in (FEE, ROLLOUT):
            return (f"SELECT city, orders, margin FROM forecast_plans\nWHERE plan = '{scenario}'"
                    + where_city('AND') + '\nORDER BY orders DESC')
        if not plan.get('next_week'):
            return ("SELECT city, SUM(forecast_orders) AS orders, SUM(low) AS low, SUM(high) AS high, MAX(margin) AS margin\n"
                    "FROM night_forecast JOIN forecast_plans USING (city) WHERE plan = 'As it is now'"
                    + where_city('AND') + '\nGROUP BY city\nORDER BY orders DESC')
        return ("SELECT city, forecast_orders AS orders, low, high FROM night_forecast\nWHERE week_no = 17"
                + (where_city('AND') if plan.get('city') else " AND city <> 'All cities'") + '\nORDER BY orders DESC')
    if plan['kind'] == 'decision':
        return 'SELECT plan, city, orders, orders_per_store_night, needed_to_break_even, margin\nFROM forecast_plans' + where_city()
    if plan['kind'] == 'why':
        focus = (plan['city'][0] + ' AND ' if plan['city'] else '')
        night = f"{focus}day_part = 'Night'"
        return (f"SELECT CASE WHEN {night} THEN 'Night' ELSE 'Compared with' END AS orders_are,\n       AVG(net_revenue)          AS net_revenue,\n       -AVG(rider_cost)          AS rider,\n       -AVG(packaging_cost)      AS packaging,\n"
                f"       -AVG(store_cost_share)    AS night_store,\n       AVG(contribution_margin)  AS margin,\n       COUNT(*) * 1.0 / COUNT(DISTINCT (store_id, order_date))  AS orders_per_store\nFROM orders\nWHERE period = 'Since launch'" + ("\n  AND day_part = 'Night'" if plan['city'] else '') + '\nGROUP BY 1\nORDER BY 1 DESC')
    if plan['kind'] == 'why late':
        return ("SELECT day_part,\n       MIN(promised_minutes)                             AS promised_minutes,\n       MEDIAN(delivered_minutes)                         AS usual_minutes,\n       100.0 * AVG(is_on_time)                           AS on_time_pct,\n"
                "       100.0 * AVG((delivered_minutes <= 10)::INT)       AS within_10_minutes_pct\nFROM orders\nWHERE period = 'Since launch'\nGROUP BY day_part\nORDER BY day_part DESC")

    filters = {'when': ("period = 'Since launch'", ''), **plan['filters']}
    where = '\nWHERE ' + '\n  AND '.join(condition for condition, _ in filters.values() if condition != 'TRUE') if any(condition != 'TRUE' for condition, _ in filters.values()) else ''
    measure, columns, source = METRICS[plan['metric']][1], [SPLITS[name][1] for name in plan['splits']], 'orders'
    names = ['split', 'second'][:len(columns)]
    if plan['metric'] == 'Share of orders':   # a share of the orders that match the time and part of the day
        inner = [condition for name, (condition, _) in filters.items() if name not in ('part', 'when')]
        outer = [condition for name, (condition, _) in filters.items() if name in ('part', 'when') and condition != 'TRUE']
        where = '\nWHERE ' + '\n  AND '.join(outer) if outer else ''
        measure = f"100.0 * AVG(({' AND '.join(inner)})::INT)" if inner else '100.0 * COUNT(*) / SUM(COUNT(*)) OVER ()'
    if plan['metric'] in ('Repeat rate', 'Repeat customers'):
        source = '(\n    SELECT *, COUNT(*) OVER (PARTITION BY ' + ', '.join(['customer_id'] + columns) + ') AS customer_orders\n    FROM orders' + where.replace('\n', '\n    ') + '\n)'
        where = ''
    if not columns:
        return f'SELECT {measure} AS answer\nFROM {source}{where}'
    own_order = SPLITS[plan['splits'][0]][2] and not plan['top']
    order = ', '.join(names) if own_order or len(columns) > 1 else f"answer {'ASC' if plan['low'] else 'DESC'}, split"
    return ('SELECT ' + ',\n       '.join(f'{column} AS {name}' for column, name in zip(columns, names)) + f',\n       {measure} AS answer\nFROM {source}{where}\nGROUP BY {", ".join(names)}\nORDER BY {order}'
            + (f"\nLIMIT {plan['top']}" if plan['top'] and len(columns) == 1 else ''))


def words_for(split, value):
    """How a clicked bar is put into words, so that the click is a question like any other."""
    return {'City': f'only {value}', 'Store': f'only store {value}', 'Hour band': f'only {str(value)[:5]}', 'Hour': f'only at {int(value):02d}:00' if split == 'Hour' else '', 'Week': f'only week {value}',
            'Group': 'only the free delivery group' if value == 'free_delivery' else 'only the paying group', 'Day or night': 'only at night' if value == 'Night' else 'only by day',
            'Weekday': f'only {WEEKDAYS[int(value) - 1]}s' if split == 'Weekday' else '', 'Promo code': f'only {value}' if value != 'NO_PROMO' else '', 'Before and after launch': 'only before the launch' if value == 'Before launch' else 'only since the launch'}.get(split, '')


def inside(plan, split, value):
    """The question behind a clicked bar: the same measure for that bar only, split by the next useful thing. '' if there is none."""
    words = words_for(split, value)
    if not words:
        return ''
    if plan['metric'] == 'Share of orders':
        return ''
    known = set(plan['filters']) | {FILTER_OF.get(split)}
    then = next((name for name in ('Store', 'Hour', 'Week') if FILTER_OF[name] not in known and not (name == 'Store' and split not in ('City', 'Group', 'Week', 'Day or night', 'Weekday')) and not (name == 'Hour' and 'band' in known)), None)
    return f'{words[0].upper()}{words[1:]}' + (f', by {then.lower()}' if then else '')


def follow_ups(plan):
    """Up to four questions that make sense next."""
    if plan['kind'] != 'measure':
        return {'liability': ['What if Zippto bears 25% of refunds?', 'What should Zippto do?'],
                'retention': ['Pilot margin at 90% retention', 'Rollout margin at 90% retention'],
                'forecast': ['What should Zippto do?', 'Night orders by week', 'Orders per store at night by city'], 'decision': ['Why does night delivery lose money?', 'How many night orders are coming?', 'Did free delivery work?'],
                'experiment': ['Did the lift last?', 'Repeat rate at night by experiment group', 'What should Zippto do?'], 'novelty': ['Did free delivery work?', 'Night orders by week and experiment group', 'What should Zippto do?'],
                'why': ['Orders per store at night by city', 'Did free delivery work?', 'What should Zippto do?'], 'why late': ['On-time rate by city', 'Delivery minutes night vs day'],
                'habit': ['Orders per customer night vs day', 'How many night orders are coming?'], 'cleaning': ['How many orders in all 16 weeks?', 'Orders before the launch by city'],
                'meaning': ['Margin per order at night by city', 'Repeat rate at night'], 'unknown': EXAMPLES[:4]}[plan['kind']]
    known, ideas = set(plan['filters']) | {FILTER_OF.get(name) for name in plan['splits']}, []
    if plan['metric'] in ('Margin per order', 'Total margin') and 'part' in known:
        ideas.append('Why?')
    for name, idea in (('part', 'Night vs day'), ('city', 'By city'), ('when', 'By week'), ('hour', 'By hour'), ('group', 'By experiment group')):
        if name not in known and not (name == 'hour' and 'band' in known):
            ideas.append(idea)
    if plan['metric'] == 'Night share':
        ideas = [idea for idea in ideas if idea not in ('Night vs day', 'By hour')]
    if plan['metric'] in ('Orders per store per night', 'Orders needed to break even'):
        ideas = [idea for idea in ideas if idea != 'Night vs day']
    return ideas[:4] or ['What should Zippto do?']


VOCABULARY = _vocabulary()
