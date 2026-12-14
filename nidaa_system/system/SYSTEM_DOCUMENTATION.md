# التوثيق الكامل لملفات وأكواد نظام «نداء»

هذا الملف يوثق **مهمة كل ملف** في نظام «نداء» (تحليل واستجابة الاستغاثات الطارئة)، ثم يشرح **تفاصيل الأكواد والوظائف الموجودة داخل كل ملف**.

---

## القسم الأول: نظرة عامة على تدفق العمل في النظام

```text
مصدر البلاغ (يدوي / CSV / فيسبوك Graph API / الجلب الدوري التلقائي)
   │
   ▼
[intake.py] استقبال + منع التكرار + حفظ في RescuePost
   │
   ▼
[analysis_service.py] + [arabic_processor.py]
   ├─ توحيد النص العربي، كشف الاستغاثة، استخراج النوع والاحتياج والموقع والنفي
   └─ الحفظ في EmergencyCase و SeverityAssessment و Location
   │
   ▼
[dataset/report_priority.py] + [dataset/priority_calculator.py]
   └─ حساب درجة الأولوية (0–100) وتصنيفها (عاجلة / متوسطة / منخفضة) في Report
   │
   ▼
[intake.py] التوجيه التلقائي بالكلمات المفتاحية
   └─ إسناد للجهة المعنية (ReportOrganization) أو تنبيه مدير النظام (Notification)
   │
   ▼
[app.py] + [templates/dashboard.html]
   └─ عرض الإحصائيات والخريطة والتوجيه اليدوي وتغيير الحالات وسجل المتابعة والتنبيهات
```

---

## القسم الثاني: مهمة كل ملف في النظام

### 1. ملفات الخادم الخلفي (Backend Python)
| الملف | المهمة الأساسية |
|---|---|
| `app.py` | نقطة التشغيل الرئيسية لتطبيق Flask؛ يسجل الـ Blueprints، ويدير مسارات الصفحات، وواجهات API للبلاغات والإحصائيات والخريطة والتوجيه وتغيير الحالات والمتابعة والتنبيهات، ويشغل خيط الجلب الدوري من فيسبوك. |
| `db.py` | مسؤول عن إنشاء وإرجاع اتصال قاعدة بيانات MySQL (`nidaa1`) بترميز `utf8mb4` اعتماداً على متغيرات البيئة أو القيم الافتراضية. |
| `auth.py` | يدير المصادقة وتسجيل الدخول والخروج والتحقق من الجلسة، ويوفر مزخرفات الصلاحيات (`login_required` و`require_role`). |
| `user.py` | يدير عمليات CRUD على حسابات المستخدمين (عرض، إضافة، تعديل، حذف) وربط كل دور بالجهة الخاصة به، مقصور على `مدير النظام`. |
| `intake.py` | يستقبل المنشورات من 3 قنوات (الإدخال اليدوي، استيراد CSV، وفيسبوك)، يمنع التكرار، يشغل التحليل التلقائي، ثم يوجه البلاغ تلقائياً حسب الكلمات المفتاحية ويرسل التنبيهات. |
| `facebook_api.py` | يتصل بـ Facebook Graph API لجلب منشورات الصفحة وتعليقاتها ورسائل الماسنجر الواردة، ويدير حالة الاتصال (`ok` / `error` / `code`) ورسائل انتهاء صلاحية التوكن. |
| `arabic_processor.py` | محرك معالجة اللغة العربية (NLP القائم على القواعد): يوحد النص العربي، يكتشف الاستغاثة أو النفي أو الأخبار، ويستخرج نوع الحالة والخطورة والموقع والاحتياج ومستوى الثقة. |
| `analysis_service.py` | يربط نتائج التحليل اللغوي بقاعدة البيانات: يحول نوع الحالة والموقع إلى معرفات، ويحفظ أو يحدث `EmergencyCase` و`SeverityAssessment` وحدث حالة `RescuePost`، ثم يستدعي حساب الأولوية. |
| `dataset/priority_calculator.py` | المعادلة الرياضية الموزونة لحساب درجة الأولوية (من 0 إلى 100) وتحويلها إلى مستوى (`عاجلة` / `متوسطة` / `منخفضة`). |
| `dataset/report_priority.py` | يستخرج مؤشرات الأولوية من البلاغ المحفوظ (الاستعجال، عدد المتأثرين، عمر البلاغ، اكتمال المعلومات)، يحسب الدرجة عبر `priority_calculator.py`، ويحدث عمود `priority` في جدول `Report`. |

### 2. قاعدة البيانات (SQL)
| الملف | المهمة الأساسية |
|---|---|
| `nidaa1.sql` | مخطط قاعدة بيانات MySQL الكامل (16 جدولاً مع القيود والمفاتيح الخارجية) بالإضافة إلى البيانات المرجعية الأولية للمصادر وأنواع الحالات والجهات السبع. |

### 3. واجهات المستخدم والملفات الثابتة (`templates/` و`static/`)
| الملف | المهمة الأساسية |
|---|---|
| `templates/login.html` | صفحة تسجيل الدخول وتوجيه المستخدم بعد الدخول حسب دوره. |
| `templates/dashboard.html` | لوحة المتابعة الرئيسية: الإحصائيات، الرسوم البيانية، خريطة السودان التفاعلية، جدول البلاغات والفلاتر، نوافذ التفاصيل والتوجيه وتغيير الحالة وسجل المتابعة والتنبيهات وإضافة المستخدمين. |
| `templates/user.html` | صفحة مستقلة لإدارة المستخدمين (عرض، إضافة، تعديل، حذف). |
| `templates/intake.html` | نموذج الإدخال اليدوي لمنشور استغاثة جديد. |
| `templates/import_posts.html` | صفحة رفع واستيراد ملفات CSV تحتوي على منشورات استغاثة. |
| `templates/facebook_intake.html` | صفحة جلب المنشورات يدوياً من صفحة فيسبوك عبر Page ID وAccess Token. |
| `static/login-bg.jpg` | صورة الخلفية المستخدمة في صفحة تسجيل الدخول `login.html`. |

### 4. ملفات الإعدادات والتوثيق والملفات المرفقة
| الملف | المهمة الأساسية |
|---|---|
| `requirements.txt` | قائمة حزم بايثون المطلوبة لتشغيل التطبيق (`Flask`, `mysql-connector-python`, `python-dotenv`, `requests`). |
| `.env` | ملف متغيرات البيئة المحلية الحساسة (معرف التطبيق، معرف الصفحة، رمز الوصول لفيسبوك، إصدار الـ API، وفترة الجلب الدوري). |
| `.env.example` | نموذج توضيحي لملف `.env` يوضح أسماء المتغيرات المطلوب ضبطها قبل النشر. |
| `.gitignore` | يحدد الملفات والمجلدات المستبعدة من Git مثل `.env` و`__pycache__` و`.venv`. |
| `README.md` | دليل التشغيل المختصر ومتطلبات الإعداد وملاحظات الأمان. |
| `الفصل_الرابع_التطبيق.docx` | مستند وورد توثيقي (فصل التطبيق) غير مستخدم برمجياً أثناء تشغيل الخادم. |

---

## القسم الثالث: شرح الأكواد داخل كل ملف ووظيفتها

---

### 1. ملف `db.py`
- **`get_connection()`**:
  - يقرأ إعدادات الاتصال من متغيرات البيئة: `DB_HOST` (الافتراضي `localhost`)، `DB_USER` (الافتراضي `root`)، `DB_NAME` (الافتراضي `nidaa1`)، و`DB_PASSWORD`.
  - إذا لم يُضبط `DB_PASSWORD` في البيئة، يجرب كلمتي المرور `["1234", ""]` بالتتابع؛ إذا فشل برقم خطأ `1045` (رفض دخول) يجرب التالية، وأي خطأ آخر يرفعه فوراً.
  - يفتح الاتصال بترميز `utf8mb4` ومقارنة `utf8mb4_unicode_ci` لدعم النصوص العربية والإيموجي بشكل سليم.
- **`if __name__ == "__main__":`**: كتلة فحص سريع للاتصال بقاعدة البيانات عند تشغيل الملف مباشرة (`python db.py`).

---

### 2. ملف `auth.py`
ينشئ Blueprint باسم `auth` لإدارة الجلسات والصلاحيات:
- **`_wants_json()`**: دالة مساعدة تحدد هل الطلب يتوقع استجابة JSON (إذا بدأ المسار بـ `/api/` أو `/users`، أو كان الطلب JSON، أو كان ترويسة `Accept` تفضل `application/json`).
- **`login_required(f)`**: مزخرف (Decorator) يتحقق من وجود `user_id` داخل `session`. إذا لم يكن مسجلاً يرجع `401` JSON لطلبات الـ API أو يعيد التوجيه إلى `/login` للصفحات.
- **`require_role(*roles)`**: مزخرف يتحقق من تسجيل الدخول أولاً (`401`) ثم يتحقق أن `session.get("role_name")` ضمن الأدوار المسموحة، وإلا يرجع `403`.
- **`login()` — مسار `POST /login`**:
  - يستقبل `email` و`password` بصيغة JSON.
  - يستعلم عن المستخدم من جدول `User`، ويتحقق من وجوده، ومن أن `is_active` مفعّل (وإلا يرجع `403`)، ثم يتحقق من كلمة المرور المشفرة عبر `check_password_hash`.
  - يمسح أي جلسة قديمة (`session.clear()`) ويخزن `user_id`, `full_name`, `email`, `role_name` و`organization_id` (إن وجد) في الجلسة، ويعيد بيانات المستخدم برمز `200`.
- **`current_user()` — مسار `GET /me`**: يعيد بيانات المستخدم المسجل حالياً من `session` أو `401` إذا لم يسجل الدخول.
- **`logout()` — مسار `POST /logout`**: يفرغ الجلسة (`session.clear()`) ويعيد رسالة نجاح.

---

### 3. ملف `user.py`
ينشئ Blueprint باسم `user` لإدارة الحسابات (جميع مساراته محمية بـ `@login_required` و`@require_role("مدير النظام")`):
- **`ROLE_ORG_MAP`**: قاموس يربط أسماء الأدوار السبعة بأرقام الجهات (`organization_id`) من 1 إلى 7 المطابقة لجدول `Organization`.
- **`_resolve_org_id(cursor, role_name)`**: يحصل على `organization_id` من `ROLE_ORG_MAP` أو يبحث عنه بالاسم في جدول `Organization`.
- **`show_users()` — مسار `GET /users`**: يجلب قائمة المستخدمين (`user_id, full_name, email, phone, role_name, is_active`) ويعيدها بصيغة JSON.
- **`add_user()` — مسار `POST /users`**:
  - يتحقق من الحقول المطلوبة (`full_name`, `email`, `password`) ومن صحة صيغة البريد الإلكتروني.
  - يحدد `organization_id` عبر `_resolve_org_id`، ويشفر كلمة المرور عبر `generate_password_hash`، ثم يضيف السجل إلى جدول `User` بحالة `is_active = 1`.
- **`update_user(user_id)` — مسار `PUT /users/<user_id>`**:
  - يحدّث الحقول المرسلة فقط باستخدام `COALESCE(NULLIF(%s,''), ...)` للحفاظ على القيم القديمة للحقول غير المعدّلة، ويشفر كلمة المرور الجديدة إن أُرسلت. يرجع `404` إذا لم يوجد المستخدم.
- **`delete_user(user_id)` — مسار `DELETE /users/<user_id>`**: يحذف المستخدم من `User`، وإذا كان مرتبطاً بسجلات متابعة أو تنبيهات (مفتاح خارجي) يلتقط الخطأ ويعيد رسالة توضيحية برمز `400`.

---

### 4. ملف `arabic_processor.py`
وحدة التحليل اللغوي للنصوص العربية (بدون اعتماد على قاعدة البيانات):
- **`normalize_text(text)`**: دالة تطبيع مشتركة بين عدة ملفات؛ تزيل التطويل وتوحد الألف (`أ إ آ ٱ` ← `ا`) والياء (`ى` ← `ي`) والتاء المربوطة (`ة` ← `ه`) والمسافات وتصغّر الحروف الإنجليزية.
- **`safe_log(tag, msg, content=None)`**: دالة تسجيل آمنة تطبع رسالة مع هاش `SHA-256` (أول 12 محرفاً) وأول 30 محرفاً مطبّعاً فقط لحماية خصوصية النص الكامل في السجلات.
- **القواميس والقوائم الثابتة**:
  - `CASE_CATEGORIES`: 8 فئات طوارئ معتمدة (`الإجلاء`، `الإسعاف والحالات الطبية`، `الغذاء والمياه`، `المأوى والإيواء`، `البحث عن المفقودين`، `الحالات الأمنية`، `الأجسام الغريبة ومخلفات الحرب`، `أخرى`) مع الكلمات المفتاحية لكل فئة.
  - `DISTRESS_WORDS`: عبارات تدل صراحة على الاستغاثة وطلب المساعدة.
  - `NEGATION_WORDS`: عبارات النفي (مثل: `لا يوجد`، `ما محتاجين`، `بدون اصابات`).
  - `NEWS_WORDS`: مؤشرات الأخبار والتصريحات الرسمية لتمييزها عن الاستغاثات.
  - `SUDAN_LOCATIONS`: قائمة بمدن ومناطق السودان (مثل الخرطوم، أم درمان، بحري، عطبرة، الفاشر...).
- **`normalize_arabic(text)`**: تنظيف متكامل للنص للاستخراج؛ يزيل التشكيل (`Mn`) والتطويل، يوحد الحروف العربية، يزيل الروابط وعلامات الترقيم والهاشتاج.
- **`extract_negations(text)`**: يطابق عبارات `NEGATION_WORDS` على مستوى الكلمات المتجاورة داخل النص المطبّع.
- **`extract_case_type(text)`**: يبحث عن تطابق الفئات في `CASE_CATEGORIES`؛ يرجع الفئة إذا تطابقت فئة واحدة فقط، أو `None` مع قائمة الفئات إذا تعددت أو انعدمت.
- **`extract_location(text, inferred_location=None)`**: يبحث عن أي موقع من `SUDAN_LOCATIONS` بحالة `mentioned`، وإلا يستخدم `inferred_location` بحالة `inferred`، أو يرجع `unavailable`.
- **`extract_need(text)`**: يستخرج كلمات الاحتياج (إسعاف، دواء، مياه، غذاء، مأوى، إجلاء...).
- **`is_news(text)`**: يتحقق من وجود مؤشرات الأخبار في النص.
- **`detect_distress(text, negations, case_matches)`**: يحدد نتيجة الكشف (`استغاثة محتملة` أو `غير استغاثة` أو `تحتاج مراجعة`) مع قائمة قرائن الاستغاثة، مع إعطاء أولوية للنفي المباشر والأخبار.
- **`classify_severity(case_type, text)`**: يصنف الخطورة إلى `عاجلة` (كلمات مثل نزيف/محاصرين/قصف)، أو `متوسطة` (نحتاج/مياه/دواء...)، أو `منخفضة`.
- **`analyze_post(original_text, inferred_location=None)`**: الدالة الرئيسية للتحليل؛ تحفظ النص الأصلي دون تعديل في `original_text`، وتشغل جميع دوال الاستخراج أعلاه، وتحدد حالة المراجعة `review_status` (مثلاً إذا تعددت الفئات أو وُجد نفي أو غاب الموقع) ونسبة الثقة `confidence_score` (`0.40` إلى `0.85`).

---

### 5. ملف `analysis_service.py`
يربط نتائج `arabic_processor.py` بقاعدة البيانات:
- **`_safe_log(msg, content=None)`**: يستدعي `safe_log("ANALYSIS", ...)`.
- **`prepare_value(value)`**: يحول القوائم والقواميس إلى نص JSON بترميز عربي واضح لحفظها في الأعمدة النصية.
- **`TYPE_MAP` و`ID_TO_TYPE`**: قواميس تربط الكلمات المفتاحية وأسماء الفئات بأرقام `type_id` (من 1 إلى 7).
- **`infer_type_id_from_text(text)`**: يستنتج `type_id` من النص عبر `TYPE_MAP` باستخدام `normalize_text`.
- **`_resolve_type_id_in_db(cursor, type_name, fallback_id=None)`**: يبحث عن `type_id` الفعلي في جدول `CaseType` بالاسم الكامل أو الجزئي.
- **`get_type_id(cursor, case_type, content="", needs=None, evidence=None)`**: يحدد أنسب `type_id` سواء من `case_type` المستخرج أو بالاستنتاج من النص والاحتياجات والقرائن.
- **`fix_case_type(case_type, type_id)`**: يستبدل القيم العامة مثل `"حالة طارئة"` بالاسم المعتمد المقابل لـ `type_id` أو `"غير محدد"`.
- **`map_severity(raw)`**: يطابق مستوى الخطورة مع القيم المعتمدة في قاعدة البيانات (`عاجلة`، `متوسطة`، `منخفضة`).
- **`is_distress_value(result, severity)`**: يحول نتيجة الكشف إلى قيمة منطقية (`1` أو `0`) لعمود `is_distress`.
- **`normalize_location(text)` و`get_or_create_location_id(cursor, location_text)`**: يفحص أعمدة جدول `Location` ديناميكياً، ويبحث عن موقع مطابق أو مشابه لتجنب التكرار، وإلا يدرج موقعاً جديداً ويعيد `location_id`.
- **`process_post(post_id, conn=None, cursor=None)`**:
  - يقرأ المنشور من `RescuePost`.
  - يشغل `analyze_post(content)` ويضبط النوع والخطورة والموقع.
  - يجهز كائن JSON لحفظه في عمود `description` بجدول `EmergencyCase` (يحدث السجل إن كان موجوداً أو يدرج جديداً).
  - يحفظ أو يحدث تقييم الخطورة في `SeverityAssessment`.
  - يحدث حالة المنشور في `RescuePost` إلى `'processed'`.
  - يستدعي `calculate_priority_for_case(case_id)` لإنشاء/تحديث البلاغ في `Report` وحساب أولويته.
- **`analyze_saved_posts(limit=20)`**: يشغل `process_post` على أحدث `limit` منشور محفوظ في `RescuePost` (يُستدعى من زر التحليل `/analyze` في لوحة التحكم أو عند تشغيل الملف مباشرة).

---

### 6. ملف `dataset/priority_calculator.py`
- **`calculate_priority(severity, urgency, affected_people, report_age, information_completeness)`**:
  - يتحقق أن جميع القيم الخمس أرقام بين `0` و`1` (وإلا يرفع `ValueError`).
  - يحسب المجموع الموزون حسب الأوزان المعتمدة:
    - الخطورة (`severity`): **50**
    - الاستعجال (`urgency`): **20**
    - عدد المتأثرين (`affected_people`): **15**
    - عمر البلاغ (`report_age`): **10**
    - اكتمال المعلومات (`information_completeness`): **5**
  - يحول النتيجة (`0–100`) إلى مستوى أولوية متوافق مع قيد قاعدة البيانات `Report`:
    - `>= 60` ← `عاجلة`
    - `>= 30` ← `متوسطة`
    - `< 30` ← `منخفضة`
  - يعيد قاموساً يحتوي `priority_score` و`priority_level` و`score`.

---

### 7. ملف `dataset/report_priority.py`
يحسب الأولوية الفعلية لبلاغ أو حالة محفوظة في قاعدة البيانات:
- **`_safe_log(msg, content=None)`**: يستدعي `safe_log("PRIORITY", ...)`.
- **`SEVERITY_VALUES`**: يحول مستوى الخطورة النصي إلى رقم (`عاجلة: 1.0`, `متوسطة: 0.6`, `منخفضة: 0.2`).
- **`extract_urgency(text)`**: يفحص وجود كلمات استعجال مثل `عاجل`، `فوري`، `محاصرين`، `نزيف`... ويعيد `1.0` عند وجودها أو `0.5` افتراضياً.
- **`extract_affected_people(text)`**: يحول الأرقام الهندية (`٠–٩`) إلى إنجليزية ويبحث بتعبير نمطي عن رقم متبوع بكلمة تدل على أشخاص/أسر/مصابين.
- **`affected_to_score(count)`**: يحول العدد المستخرج إلى درجة من `0.4` إلى `1.0` (أو `0.5` إذا لم يُذكر العدد).
- **`calculate_report_age_score(published_at)`**: يقيس الفرق بالساعات بين وقت النشر والوقت الحالي (`<1h: 1.0`, `<6h: 0.8`, `<24h: 0.6`, `>=24h: 0.3`).
- **`calculate_completeness(location, needs, evidence, post_content)`**: يحسب نسبة الحقول المتوفرة من أصل 4 حقول.
- **`score_to_level(score)` و`parse_description(description)`**: تحويل الدرجة إلى مستوى، وتحليل JSON الخاص بوصف الحالة.
- **`calculate_saved_report_priority(report_id)`**: يجلب بيانات البلاغ والحالة والتقييم والمنشور عبر `JOIN`، يحسب المؤشرات الخمسة، يستدعي `calculate_priority(...)`، يحدّث عمود `priority` في جدول `Report`، ويعيد تفاصيل الحساب مع مؤشر `needs_review`.
- **`calculate_priority_for_case(case_id)`**: يتأكد من وجود سجل في `Report` مرتبط بـ `case_id` (أو ينشئه بأولوية مبدئية `منخفضة`) ثم يستدعي `calculate_saved_report_priority(report_id)`.

---

### 8. ملف `facebook_api.py`
مسؤول عن الاتصال المباشر بواجهة Graph API الخاصة بفيسبوك:
- **`FacebookAuthError(RuntimeError)`**: استثناء مخصص يرفع عند انتهاء صلاحية التوكن أو رفض الصلاحية (`code=190` أو HTTP `401/403`).
- **`set_fb_sync_status(ok, error=None, code=None)` و`get_fb_sync_status()`**: إدارة حالة المزامنة بشكل آمن للخيوط (`threading.Lock`) مع وقت آخر فحص لعرض تنبيهات الربط في لوحة المتابعة.
- **`get_facebook_config()`**: يقرأ `FB_ACCESS_TOKEN` و`FB_PAGE_ID` و`FB_API_VERSION` من البيئة.
- **`_get_page_numeric_id(api_version, access_token)`**: يجلب المعرف الرقمي للصفحة عبر `/me` لتجاهل الردود الصادرة من الصفحة نفسها في المحادثات.
- **`fetch_facebook_posts(page_id=None, access_token=None, limit=20, retries=3)`**:
  - يجلب المنشورات والتعليقات عبر `/{page_id}/posts` مع إعادة المحاولة عند أخطاء الشبكة (`retries=3` بانتظار متصاعد `2 * attempt` ثانية).
  - يجلب رسائل الماسنجر الواردة عبر `/{page_id}/conversations` مع استبعاد رسائل الصفحة نفسها.
  - يوحد جميع العناصر (منشورات `facebook_post`، تعليقات `facebook_comment`، ورسائل `facebook_message`) في قائمة موحدة وإعادة ضبط حالة المزامنة إلى `True`.

---

### 9. ملف `intake.py`
ينشئ Blueprint باسم `intake` لإدارة استقبال البلاغات وتوجيهها الآلي:
- **`KEYWORD_ROUTING_RULES`**: قائمة قواعد التوجيه الآلي (7 مجالات: قصف/حوادث أمنية، حريق/دفاع مدني، طوارئ طبية، كهرباء، مياه وسيول، إنقاذ وعالقين، إغاثة ودعم إنساني)، كل قاعدة تحدد الكلمات المفتاحية وتلميحات أسماء الجهات (`org_hints`).
- **`_parse_datetime(value, formats)`**: يحاول تحليل التاريخ بعدة صيغ شائعة.
- **`get_source(cursor, method)`**: يجلب `source_id` لطريقة الاستقبال من جدول `Source` أو ينشئ صفاً جديداً لها.
- **`_match_keyword_rule(content)`**: يطبع النص ويطبق تعبيراً نمطياً يراعي السوابق العربية (`و، ف، ب، ك، ل، ال، وال...`) لمطابقة أول قاعدة توجيه مناسبة.
- **`_find_org_by_hints(cur, hints)` و`_get_admin_user_ids(cur)`**: البحث عن الجهة المستهدفة في `Organization` وعن حسابات مدراء النظام النشطين في `User`.
- **`_send_notification(cur, report_id, title, content, notification_type, recipient_ids)`**: دالة موحدة لإنشاء إشعار في `Notification` وتوزيعه في `NotificationRecipient` بدون تكرار للمستلمين.
- **`_auto_route_by_keywords(post_id, content)`**:
  - يجلب البلاغ الناتج عن `post_id`.
  - إذا طابقت الكلمات جهة محددة: يربط البلاغ بالجهة في `ReportOrganization` بحالة `active`، يحول حالة البلاغ من `new` إلى `in_progress`، يسجل متابعة `auto_assign` في `CaseFollowUp`، ويرسل تنبيهاً للجهة (`assigned`) وتنبيهاً إعلامياً لمدير النظام (`auto_routed_info`).
  - إذا لم يطابق قاعدة محددة (بلاغ عام): يرسل تنبيهاً لمدير النظام (`new_report`) لتوجيهه يدوياً.
- **`_run_auto_analysis(post_id, content)`**: يستدعي `process_post(post_id)` وعند نجاحه يستدعي `_auto_route_by_keywords`.
- **`save_post(content, post_url=None, published_at=None, method="manual")`**:
  - يتحقق من عدم فراغ النص.
  - يمنع التكرار بفحص `post_url` أولاً، ثم بفحص تطابق النص المطبّع مع آخر 500 منشور في `RescuePost`.
  - يحفظ المنشور بحالة `'pending'` ثم يشغل `_run_auto_analysis`.
- **مسارات الويب**:
  - `manual_intake()` (`/intake`): عرض نموذج الإدخال اليدوي واستقباله.
  - `import_posts()` (`/intake/import`): قراءة ملف CSV بترميز `utf-8-sig` (يشترط وجود عمود `content`) واستيراد الصفوف عبر `save_post` مع عدّ المحفوظ والمكرر وغير الصالح.
  - `import_from_facebook(...)` و`facebook_intake()` (`/intake/facebook`): جلب المنشورات والتعليقات والرسائل من فيسبوك وتمريرها إلى `save_post`.

---

### 10. ملف `app.py`
التطبيق الرئيسي للنظام:
- **تهيئة Flask والجلسة**: ينشئ `app`، يضبط `SECRET_KEY` وإعدادات الكوكيز (`HTTPONLY`, `SAMESITE="Lax"`, `SECURE`, `MAX_CONTENT_LENGTH=10MB`)، ويسجل الـ Blueprints الثلاثة (`auth`, `user_bp`, `intake_bp`).
- **ثوابت وقواعد الصلاحيات والتوجيه**:
  - `ALLOWED_TRANSITIONS`: يحدد انتقالات الحالة المسموحة (`new` ← `in_progress` أو `closed`؛ `in_progress` ← `responded` أو `closed`؛ `responded` ← `closed`؛ `closed` نهائية).
  - `ORG_TYPE_IDS`: يحدد أنواع الحالات التي تراها كل جهة تلقائياً إذا لم يُسند البلاغ لجهة أخرى.
- **دوال مساعدة**:
  - `is_admin_user(user)` و`is_coordinator(user)`: التحقق من صلاحيات المدير/المنسق.
  - `_attach_assignments_and_filter(cur, rows, user)`: يربط كل بلاغ بالجهات المسند إليها من `ReportOrganization`، ويعرض كل البلاغات للمدير بينما يفلتر لبقية الجهات البلاغات المسندة إليها أو المطابقة لتخصصها غير المسندة لغيرها.
  - `get_current_user()`: يجلب سجل المستخدم الحالي الكامل من جدول `User` اعتماداً على الجلسة.
  - `log_followup(...)` و`create_notification(...)` و`get_org_users(...)` و`get_coordinator_users(...)`: تسجيل خطوات المتابعة في `CaseFollowUp` وإنشاء الإشعارات وتحديد مستلميها.
- **مسارات الصفحات**:
  - `/` و`/login` ← `login.html`
  - `/dashboard` و`/reports` ← `dashboard.html`
  - `/user-page` ← `user.html`
- **مسارات التحليل والأولوية**:
  - `POST /analyze`: تشغيل `analyze_saved_posts()`.
  - `POST /priority/<report_id>` و`POST /api/priority/<report_id>`: إعادة حساب أولوية بلاغ محدد.
- **واجهات الـ API للبلاغات والتنبيهات**:
  - `GET /api/dashboard-stats`: إحصائيات الإجمالي والخطورة (`urgent, medium, low`) والتوزيع حسب النوع والحالة بعد الفلترة حسب صلاحية المستخدم.
  - `GET /api/reports`: جلب أحدث 100 بلاغ مع تفاصيل الحالة وتقييم الخطورة وإحداثيات الموقع (من جدول `Location` أو من قاموس `city_map` المدمج لمدن السودان) ومفلترة حسب الجهة.
  - `POST /api/reports/<report_id>/assign`: توجيه بلاغ من المنسق/المدير لجهة محددة، وتحديث الحالة إلى `in_progress` إن كانت `new`، وتسجيل متابعة وإشعار الجهة، وتعليم إشعار `new_report` الخاص بالمنسق كمقروء.
  - `POST /api/reports/<report_id>/status`: تحديث حالة البلاغ وفق `ALLOWED_TRANSITIONS` (الإغلاق محصور بالمنسق)، وحفظ الملاحظات، وتسجيل متابعة، وإرسال إشعار للجهة أو للمنسقين.
  - `GET /api/reports/<report_id>/followups`: جلب سجل المتابعة للبلاغ.
  - `GET /api/notifications` و`POST /api/notifications/<nid>/read`: عرض تنبيهات المستخدم وتعليمها كمقروءة.
  - `GET /api/organizations`: جلب قائمة الجهات من جدول `Organization`.
  - `GET /api/facebook-status`: إرجاع حالة مزامنة فيسبوك لمدير النظام.
- **المزامنة الدورية في الخلفية**:
  - `_facebook_background_poller()`: خيط خلفي يعمل كل `FB_POLL_INTERVAL` ثانية (الافتراضي 60 ثانية) لاستدعاء `import_from_facebook(limit=20)` وتحديث حالة التوكن والمزامنة عند وجود خطأ.

---

### 11. ملف `nidaa1.sql`
ينشئ قاعدة البيانات `nidaa1` والجداول الـ 16 بالترتيب التالي:
1. `Source`: مصادر المنشورات (مقيد بـ `platform_name = 'Facebook'`).
2. `RescuePost`: نصوص المنشورات الخام وتاريخ نشرها ورابطها وحالة معالجتها (`processing_status`).
3. `Media`: جدول مرفقات الوسائط المرتبطة بالمنشور.
4. `Keyword` و`PostKeyword`: جداول الكلمات المفتاحية وربطها بالمنشورات.
5. `CaseType`: أنواع الحالات الطارئة السبعة.
6. `Location`: المواقع الجغرافية وإحداثياتها (`latitude`, `longitude`) مع قيود النطاق الجغرافي.
7. `EmergencyCase`: الحالة المستخرجة من المنشور (`type_id`, `title`, `description`, `verification_status`, `is_distress`).
8. `SeverityAssessment`: تقييم الخطورة (`عاجلة`/`متوسطة`/`منخفضة`)، ونسبة الثقة، والسبب، و`location_id`.
9. `Organization`: الجهات المستجيبة السبع.
10. `Report`: البلاغ الرسمي المرتبط بالحالة (`case_id` فريد)، مع أولويته وحالته وملاحظاته.
11. `ReportOrganization`: جدول الربط بين البلاغ والجهة المسند إليها (`assignment_status`, `notes`).
12. `User`: حسابات المستخدمين وربطها بـ `Organization` و`role_name` و`password_hash`.
13. `CaseFollowUp`: سجل تاريخي لكل إجراء توجيه أو تغيير حالة على البلاغ.
14. `Notification` و`NotificationRecipient`: سجل التنبيهات وحالة استلام وقراءة كل مستخدم لها.
- **البيانات الأولية** في نهاية الملف: تدرج مصدراً افتراضياً في `Source`، وأنواع الحالات السبعة في `CaseType`، والجهات السبع في `Organization`.

---

### 12. ملفات القوالب والواجهات (`templates/`)
- **`templates/login.html`**:
  - نموذج البريد الإلكتروني وكلمة المرور يرسل طلب `POST /login` عبر دالة `doLogin()`.
  - دوال `getHomeByRole(role)` و`roleLabel(role)` تعرض دور المستخدم وتوجه المدير إلى `/dashboard` وبقية الجهات إلى `/reports`.
- **`templates/dashboard.html`**:
  - يعتمد على مكتبتي **Leaflet** (للخريطة التفاعلية) و**Chart.js** (للرسوم البيانية الدائرية).
  - **`loadMe()`**: يستدعي `/me` ويضبط واجهة الصفحة (إخفاء أزرار الإدخال والتحليل وإدارة المستخدمين والتوجيه عن غير المدير).
  - **`loadOrganizations()` و`loadFacebookStatus()`**: تحميل قائمة الجهات لقائمة التوجيه، وعرض تنبيه أحمر للمدير إذا كان توكن فيسبوك منتهياً أو مفقوداً.
  - **`loadStats()` و`loadReports()`**: جلب `/api/reports` وحساب الأرقام في البطاقات ورسم `typeChart` و`sevChart` وفلترة الجدول بالبحث والنوع والخطورة والحالة، مع استخدام `escapeHtml()` لمنع ثغرات XSS.
  - **`loadMap()`**: رسم نقاط دائرية ملونة على خريطة السودان حسب الخطورة (`red` / `orange` / `green`) مع نافذة منبثقة لكل بلاغ.
  - **`showDetails(id)` و`suggestOrgId(r)` و`doAssign()` و`doChangeStatus()` و`loadFollowups()`**: فتح نافذة تفاصيل البلاغ، واقتراح الجهة المناسبة، وتوجيه البلاغ أو تحديث حالته وعرض سجل المتابعة.
  - **`loadNotifCount()` و`loadNotifications()` و`markRead()` و`addUser()` و`doLogout()`**: تحديث التنبيهات كل 20 ثانية، وإضافة مستخدم سريعاً من النافذة المنبثقة، وتسجيل الخروج.
- **`templates/user.html`**:
  - واجهة مستقلة لإدارة المستخدمين تستدعي `/users` (`GET`, `POST`, `PUT`, `DELETE`) عبر دوال `loadUsers()`, `showForm()`, `hideForm()`, `editUser()`, `saveUser()`, `deleteUser()` مع حماية النصوص بـ `escapeHtml()`.
- **`templates/intake.html`**: نموذج HTML/Bootstrap يرسل `POST /intake` لحفظ منشور نصي ورابطه وتاريخ نشره.
- **`templates/import_posts.html`**: نموذج رفع ملف `.csv` يرسل `POST /intake/import` بترميز `multipart/form-data`.
- **`templates/facebook_intake.html`**: نموذج جلب منشورات فيسبوك يرسل `POST /intake/facebook` مع `page_id` و`access_token` (ويشير تلقائياً إذا كان التوكن مضبوطاً في `.env`).

---

### 13. ملفات الإعدادات والاعتماديات
- **`requirements.txt`**: يحدد الإصدارات المتوافقة من `Flask` و`mysql-connector-python` و`python-dotenv` و`requests`.
- **`.env` و`.env.example`**: يضبطان مفاتيح الاتصال بقاعدة البيانات وإعدادات الجلسة ومفاتيح Facebook Graph API (دون تضمين قيم حساسة داخل الأمثلة أو المستودع).
- **`.gitignore`**: يمنع تتبع `.env` والبيئات الافتراضية ومجلدات الكاش والسجلات.
- **`README.md`**: يوثق متطلبات التشغيل (Python 3.10+ وMySQL 8.0+) وخطوات الإعداد وتشغيل الخادم.
