**قواعد کلی:**

- تاریخها همیشه بهصورت میلادی و استاندارد (`YYYY-MM-DD`) ذخیره میشوند. تبدیل به شمسی فقط موقع نمایش انجام میشود.
- مبلغها عدد صحیح (`INTEGER`) هستند، به کوچکترین واحد پول (تومان یا سنت).
- مقدار بله/خیر بهصورت `INTEGER` با ۰ و ۱ ذخیره میشود.

---

### ۱) `settings` — تنظیمات برنامه

|نام|نوع|توضیح|
|---|---|---|
|`calendar`|TEXT|تقویم نمایش: `jalali` یا `gregorian`|
|`currency`|TEXT|واحد پول نمایش: `toman`، `usd` یا `eur`|
|`language`|TEXT|زبان: `fa` یا `en` (جهت صفحه، راستبهچپ یا چپبهراست، هم از همین تعیین میشود)|

### ۲) `items` — کالاها

|نام|نوع|توضیح|
|---|---|---|
|`id`|INTEGER PK|شناسه|
|`name`|TEXT UNIQUE|نام کالا|
|`unit`|TEXT|تنها واحد کالا (لیتر، گرم، عدد…)|
|`current_stock`|REAL|موجودی فعلی|
|`avg_cost`|REAL|میانگین وزنی هزینه|
|`last_price`|INTEGER|آخرین قیمت خرید، که بهعنوان پیشنهاد استفاده میشود|
|`sale_price`|INTEGER|قیمت فروش؛ فقط وقتی سود اعمال شود تغییر میکند|
|`is_active`|INTEGER|۰ یعنی کالا حذف شده (حذف نرم، رکورد باقی میماند)|
|`created_at`|TEXT|زمان ایجاد کالا|

### ۳) `purchases` — سربرگ هر خرید

|نام|نوع|توضیح|
|---|---|---|
|`id`|INTEGER PK|شناسه خرید|
|`purchase_date`|TEXT|تاریخ خرید که دستی وارد میشود|
|`purchase_time`|TEXT|ساعت خرید (`HH:MM`)|
|`entered_at`|TEXT|زمان واقعی ثبت توسط سیستم|
|`total`|INTEGER|جمع کل خرید|
|`cash_amount`|INTEGER|جمع ردیفهای نقدی|
|`credit_amount`|INTEGER|جمع ردیفهای نسیه|
|`currency`|TEXT|واحد پول در لحظهٔ ثبت|
|`status`|TEXT|`active` یا `deleted`|
|`deleted_at`|TEXT|زمان حذف (اگر حذف شده باشد)|

### ۴) `purchase_items` — ردیفهای هر خرید

|نام|نوع|توضیح|
|---|---|---|
|`id`|INTEGER PK|شناسه ردیف|
|`purchase_id`|INTEGER FK|خریدی که این ردیف به آن تعلق دارد|
|`item_id`|INTEGER FK|کالا|
|`item_name`|TEXT|نام کالا در لحظهٔ خرید (اگر بعداً نام عوض شود، این ثابت میماند)|
|`unit`|TEXT|واحد در لحظهٔ خرید|
|`quantity`|REAL|تعداد یا مقدار|
|`unit_price`|INTEGER|قیمت واحد|
|`line_total`|INTEGER|تعداد × قیمت|
|`payment_type`|TEXT|`cash` یا `credit`؛ برای هر ردیف جداگانه|
|`margin_pct`|REAL|درصد سود (اگر خالی باشد یعنی سودی اعمال نشده)|
|`sale_price_before`|INTEGER|قیمت فروش قبل از اعمال سود|
|`sale_price_after`|INTEGER|قیمت فروش بعد از اعمال سود|

### ۵) `price_history` — تاریخچه قیمت

|نام|نوع|توضیح|
|---|---|---|
|`id`|INTEGER PK|شناسه|
|`item_id`|INTEGER FK|کالا|
|`purchase_item_id`|INTEGER FK|ردیف خریدی که این قیمت از آن آمده|
|`price`|INTEGER|قیمت خرید در آن تاریخ|
|`avg_cost_after`|REAL|میانگین هزینه بعد از این خرید|
|`recorded_at`|TEXT|تاریخ و ساعت خرید|

### ۶) `stock_movements` — دفتر ورود و خروج موجودی

|نام|نوع|توضیح|
|---|---|---|
|`id`|INTEGER PK|شناسه|
|`item_id`|INTEGER FK|کالا|
|`type`|TEXT|`purchase` (خرید) یا `reversal` (برگشت خرید حذفشده)|
|`quantity`|REAL|مثبت برای ورود، منفی برای برگشت|
|`reference_id`|INTEGER|شناسه خرید مرتبط|
|`created_at`|TEXT|زمان|

> نسخهٔ فعلی صفحه وقتی خریدی حذف میشود، موجودی را برنمیگرداند. این جدول همین مشکل را حل میکند.

### ۷) `credit_settlements` — تسویهٔ نسیه

|نام|نوع|توضیح|
|---|---|---|
|`id`|INTEGER PK|شناسه|
|`purchase_id`|INTEGER FK|خرید مرتبط|
|`purchase_item_id`|INTEGER FK|ردیف نسیهٔ مشخص (اختیاری)|
|`amount`|INTEGER|مبلغ پرداختشده|
|`settled_at`|TEXT|زمان پرداخت|

> بدهی فعلی هر خرید از این فرمول بهدست میآید: `credit_amount` منهای جمع مبلغهای این جدول.

### ۸) `event_log` — رویدادها (در صفحه نمایش داده نمیشود)

|نام|نوع|توضیح|
|---|---|---|
|`id`|INTEGER PK|شناسه|
|`event_type`|TEXT|`add`، `delete`، `edit`، `save`، `settle`|
|`entity`|TEXT|موضوع رویداد: `row`، `item`، `purchase` یا `settings`|
|`entity_id`|INTEGER|شناسه همان موضوع|
|`description`|TEXT|پیام کوتاه، مثلاً «نسیه به مبلغ ۵۰۰,۰۰۰ پرداخت شد»|
|`payload`|TEXT (JSON)|مقدار قبل و بعد از تغییر|
|`created_at`|TEXT|زمان دقیق|

### ۹) `drafts` — پیشنویس خودکار

|نام|نوع|توضیح|
|---|---|---|
|`id`|INTEGER PK|همیشه یک رکورد|
|`data`|TEXT (JSON)|ردیفها، تاریخ، ساعت و روش پرداخت در حال ورود|
|`updated_at`|TEXT|آخرین ذخیرهٔ خودکار|

---

**دو نکته:**
- هیچ رکوردی واقعاً پاک نمیشود. حذف فقط وضعیت را عوض میکند و در `event_log` ثبت میشود، پس تاریخچه کامل میماند.
- انتخاب دلار یا یورو فعلاً فقط برچسب نمایش را عوض میکند و تبدیل نرخ انجام نمیدهد. اگر تبدیل واقعی بخواهید، یک جدول `exchange_rates` لازم میشود.