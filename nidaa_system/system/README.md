# نظام نداء – تحليل واستجابة الاستغاثات الطارئة

هذا المشروع تطبيق Flask بواجهة عربية، وقاعدة بيانات MySQL، ويضم استقبال المنشورات، معالجة النص العربي، تصنيف الحالة والخطورة والأولوية، وإدارة البلاغات والمستخدمين.

## المتطلبات
- Python 3.10 أو أحدث.
- MySQL 8.0 أو أحدث (مع دعم `utf8mb4` وقيود CHECK).
- اتصال إنترنت فقط إذا أردت استخدام موصل Facebook المعتمد.

## الإعداد
1. أنشئ بيئة افتراضية وثبّت الحزم:
   ```bash
   python -m venv .venv
   # Windows: .venv\\Scripts\\activate
   # Linux/macOS:
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. أنشئ قاعدة البيانات والجداول والبيانات المرجعية:
   ```bash
   mysql -u root -p < nidaa1.sql
   ```
3. انسخ `.env.example` إلى `.env` واضبط بيانات الاتصال ومفتاح جلسة عشوائياً.
4. أنشئ مستخدم MySQL مخصصاً للتطبيق وامنحه صلاحيات CRUD على `nidaa1`؛ تجنب تشغيل التطبيق بحساب root.
5. أنشئ أول حساب مدير من خلال SQL بعد توليد hash باستخدام Werkzeug:
   ```bash
   python -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('CHANGE_THIS_PASSWORD'))"
   ```
   ثم أدخل الاسم والبريد والـ hash الناتج في جدول `User` مع `role_name='مدير النظام'` و`is_active=1`.
6. شغّل التطبيق:
   ```bash
   python app.py
   ```
   ثم افتح `http://127.0.0.1:5000`.

## ملاحظات تشغيل وأمان
- لا ترفع ملف `.env` أو رموز Facebook أو كلمات المرور إلى Git.
- لا تستخدم بيانات مرضى/مستغيثين حقيقية في العرض؛ استخدم بيانات اصطناعية أو منزوعة الهوية.
- تعرّف نتائج تحليل النص على أنها فرز أولي مساعد وليست قراراً نهائياً؛ يجب مراجعة الحالات الملتبسة بشرياً.
- موصل Facebook لا يعمل إلا عند توافر اعتماد API صالح ومصرح به وسياسات المنصة تسمح بذلك.
- فعّل `COOKIE_SECURE=1` عند النشر خلف HTTPS، واستخدم خادماً إنتاجياً مثل Waitress أو Gunicorn بدلاً من خادم Flask التطويري.

## بنية مختصرة
- `app.py`: مسارات لوحة المتابعة وإدارة البلاغات.
- `auth.py`, `user.py`: الدخول وإدارة الحسابات.
- `intake.py`, `facebook_api.py`: استقبال المنشورات.
- `arabic_processor.py`, `analysis_service.py`: التحليل والتصنيف والحفظ.
- `dataset/`: حساب أولوية البلاغات (`report_priority.py`, `priority_calculator.py`).
- `nidaa1.sql`: مخطط قاعدة البيانات والبيانات المرجعية.
- `templates/`: الواجهات.
