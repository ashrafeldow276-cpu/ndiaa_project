-- ============================================================
-- بيانات تجريبية للعرض في المناقشة (نظام نداء)
-- كل النصوص اصطناعية وليست لأشخاص حقيقيين.
-- التشغيل بعد nidaa1.sql:   mysql -u root -p nidaa1 < demo_data.sql
-- ينشئ حساب مدير تجريبي:  admin@nidaa.local  /  Nidaa@2026
-- ============================================================
USE nidaa1;
SET NAMES utf8mb4;

INSERT IGNORE INTO `User` (organization_id, full_name, email, password_hash, role_name, is_active)
VALUES (1, 'مدير النظام (تجريبي)', 'admin@nidaa.local', 'scrypt:32768:8:1$ri70vFqTriYA57dV$c3e0561c5f299c3f0227deaa66a8c87d415f3dcc143794620dd45559b387f7886267e9f3d71015f8d5e39d3b138239098cee3065848c19f0ae7995e55c2d079f', 'مدير النظام', 1);

SET @src = (SELECT source_id FROM Source WHERE platform_name='Facebook' ORDER BY source_id LIMIT 1);

-- 1) الخرطوم بحري - الإسعاف والحالات الطبية - عاجلة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'الحقونا في الحاج يوسف في جرحى كتار من القصف ومحتاجين اسعاف عاجل', NOW() - INTERVAL 1 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('الخرطوم بحري', 'تحديد يدوي على الخريطة', 15.64, 32.6);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 1, 'الإسعاف والحالات الطبية', '{"original_text": "الحقونا في الحاج يوسف في جرحى كتار من القصف ومحتاجين اسعاف عاجل", "processed_text": "الحقونا في الحاج يوسف في جرحى كتار من القصف ومحتاجين اسعاف عاجل", "case_type": "الإسعاف والحالات الطبية", "location": "الخرطوم بحري", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 1 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'عاجلة', 0.92, '[]', NOW() - INTERVAL 1 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 1 HOUR, 'عاجلة', 'new');

-- 2) أم درمان - الإجلاء - عاجلة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'أسرة عالقة في بيت وقع سقفه في أمبدة فيهم أطفال ومحتاجين إنقاذ', NOW() - INTERVAL 3 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('أم درمان', 'تحديد يدوي على الخريطة', 15.64, 32.42);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 2, 'الإجلاء', '{"original_text": "أسرة عالقة في بيت وقع سقفه في أمبدة فيهم أطفال ومحتاجين إنقاذ", "processed_text": "أسرة عالقة في بيت وقع سقفه في أمبدة فيهم أطفال ومحتاجين إنقاذ", "case_type": "الإجلاء", "location": "أم درمان", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 3 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'عاجلة', 0.92, '[]', NOW() - INTERVAL 3 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 3 HOUR, 'عاجلة', 'in_progress');
SET @r = LAST_INSERT_ID();
INSERT INTO ReportOrganization (report_id, organization_id, assignment_status, notes) VALUES (@r, 4, 'active', 'توجيه تجريبي');

-- 3) الخرطوم - الأجسام الغريبة ومخلفات الحرب - عاجلة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'في دانة ما انفجرت جنب المدرسة في الحي التاني الأطفال بيلعبوا جنبها', NOW() - INTERVAL 2 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('الخرطوم', 'تحديد يدوي على الخريطة', 15.56, 32.53);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 7, 'الأجسام الغريبة ومخلفات الحرب', '{"original_text": "في دانة ما انفجرت جنب المدرسة في الحي التاني الأطفال بيلعبوا جنبها", "processed_text": "في دانة ما انفجرت جنب المدرسة في الحي التاني الأطفال بيلعبوا جنبها", "case_type": "الأجسام الغريبة ومخلفات الحرب", "location": "الخرطوم", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 2 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'عاجلة', 0.92, '[]', NOW() - INTERVAL 2 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 2 HOUR, 'عاجلة', 'new');

-- 4) الفاشر - الإسعاف والحالات الطبية - عاجلة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'مستشفى الفاشر محتاج أكسجين ودم فصيلة O سالب حالات حرجة', NOW() - INTERVAL 5 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('الفاشر', 'تحديد يدوي على الخريطة', 13.63, 25.35);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 1, 'الإسعاف والحالات الطبية', '{"original_text": "مستشفى الفاشر محتاج أكسجين ودم فصيلة O سالب حالات حرجة", "processed_text": "مستشفى الفاشر محتاج أكسجين ودم فصيلة O سالب حالات حرجة", "case_type": "الإسعاف والحالات الطبية", "location": "الفاشر", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 5 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'عاجلة', 0.92, '[]', NOW() - INTERVAL 5 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 5 HOUR, 'عاجلة', 'in_progress');
SET @r = LAST_INSERT_ID();
INSERT INTO ReportOrganization (report_id, organization_id, assignment_status, notes) VALUES (@r, 2, 'active', 'توجيه تجريبي');

-- 5) نيالا - المأوى والإيواء - متوسطة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'نازحين في مركز إيواء في نيالا محتاجين خيام وبطاطين وأكل', NOW() - INTERVAL 8 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('نيالا', 'تحديد يدوي على الخريطة', 12.06, 24.9);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 4, 'المأوى والإيواء', '{"original_text": "نازحين في مركز إيواء في نيالا محتاجين خيام وبطاطين وأكل", "processed_text": "نازحين في مركز إيواء في نيالا محتاجين خيام وبطاطين وأكل", "case_type": "المأوى والإيواء", "location": "نيالا", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 8 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'متوسطة', 0.81, '[]', NOW() - INTERVAL 8 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 8 HOUR, 'متوسطة', 'new');

-- 6) الجنينة - البحث عن المفقودين - عاجلة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'طفلة عمرها 9 سنين مفقودة من امبارح في سوق الجنينة لابسة فستان أزرق', NOW() - INTERVAL 10 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('الجنينة', 'تحديد يدوي على الخريطة', 13.45, 22.45);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 5, 'البحث عن المفقودين', '{"original_text": "طفلة عمرها 9 سنين مفقودة من امبارح في سوق الجنينة لابسة فستان أزرق", "processed_text": "طفلة عمرها 9 سنين مفقودة من امبارح في سوق الجنينة لابسة فستان أزرق", "case_type": "البحث عن المفقودين", "location": "الجنينة", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 10 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'عاجلة', 0.92, '[]', NOW() - INTERVAL 10 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 10 HOUR, 'عاجلة', 'in_progress');
SET @r = LAST_INSERT_ID();
INSERT INTO ReportOrganization (report_id, organization_id, assignment_status, notes) VALUES (@r, 4, 'active', 'توجيه تجريبي');

-- 7) ود مدني - الغذاء والمياه - متوسطة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'الموية مقطوعة في حي الدرجة من 5 أيام والناس عطشانين', NOW() - INTERVAL 20 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('ود مدني', 'تحديد يدوي على الخريطة', 14.41, 33.52);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 3, 'الغذاء والمياه', '{"original_text": "الموية مقطوعة في حي الدرجة من 5 أيام والناس عطشانين", "processed_text": "الموية مقطوعة في حي الدرجة من 5 أيام والناس عطشانين", "case_type": "الغذاء والمياه", "location": "ود مدني", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 20 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'متوسطة', 0.81, '[]', NOW() - INTERVAL 20 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 20 HOUR, 'متوسطة', 'responded');
SET @r = LAST_INSERT_ID();
INSERT INTO ReportOrganization (report_id, organization_id, assignment_status, notes) VALUES (@r, 7, 'active', 'توجيه تجريبي');

-- 8) الأبيض - الحالات الأمنية - عاجلة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'اشتباكات وإطلاق نار جنب السوق الكبير والناس محاصرين في البيوت', NOW() - INTERVAL 4 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('الأبيض', 'تحديد يدوي على الخريطة', 13.18, 30.21);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 6, 'الحالات الأمنية', '{"original_text": "اشتباكات وإطلاق نار جنب السوق الكبير والناس محاصرين في البيوت", "processed_text": "اشتباكات وإطلاق نار جنب السوق الكبير والناس محاصرين في البيوت", "case_type": "الحالات الأمنية", "location": "الأبيض", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 4 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'عاجلة', 0.92, '[]', NOW() - INTERVAL 4 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 4 HOUR, 'عاجلة', 'new');

-- 9) كسلا - الغذاء والمياه - متوسطة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'معسكر نازحين في كسلا محتاج دقيق وزيت وحليب أطفال', NOW() - INTERVAL 30 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('كسلا', 'تحديد يدوي على الخريطة', 15.46, 36.39);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 3, 'الغذاء والمياه', '{"original_text": "معسكر نازحين في كسلا محتاج دقيق وزيت وحليب أطفال", "processed_text": "معسكر نازحين في كسلا محتاج دقيق وزيت وحليب أطفال", "case_type": "الغذاء والمياه", "location": "كسلا", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 30 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'متوسطة', 0.81, '[]', NOW() - INTERVAL 30 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 30 HOUR, 'متوسطة', 'in_progress');
SET @r = LAST_INSERT_ID();
INSERT INTO ReportOrganization (report_id, organization_id, assignment_status, notes) VALUES (@r, 7, 'active', 'توجيه تجريبي');

-- 10) القضارف - المأوى والإيواء - متوسطة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'سيول غرقت عدد من البيوت في القضارف والأسر محتاجة مأوى مؤقت', NOW() - INTERVAL 14 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('القضارف', 'تحديد يدوي على الخريطة', 14.04, 35.39);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 4, 'المأوى والإيواء', '{"original_text": "سيول غرقت عدد من البيوت في القضارف والأسر محتاجة مأوى مؤقت", "processed_text": "سيول غرقت عدد من البيوت في القضارف والأسر محتاجة مأوى مؤقت", "case_type": "المأوى والإيواء", "location": "القضارف", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 14 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'متوسطة', 0.81, '[]', NOW() - INTERVAL 14 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 14 HOUR, 'متوسطة', 'new');

-- 11) كوستي - الإسعاف والحالات الطبية - عاجلة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'حالة ولادة متعسرة في قرية جنب كوستي ومافي عربية إسعاف', NOW() - INTERVAL 26 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('كوستي', 'تحديد يدوي على الخريطة', 13.17, 32.67);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 1, 'الإسعاف والحالات الطبية', '{"original_text": "حالة ولادة متعسرة في قرية جنب كوستي ومافي عربية إسعاف", "processed_text": "حالة ولادة متعسرة في قرية جنب كوستي ومافي عربية إسعاف", "case_type": "الإسعاف والحالات الطبية", "location": "كوستي", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 26 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'عاجلة', 0.92, '[]', NOW() - INTERVAL 26 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 26 HOUR, 'عاجلة', 'responded');
SET @r = LAST_INSERT_ID();
INSERT INTO ReportOrganization (report_id, organization_id, assignment_status, notes) VALUES (@r, 2, 'active', 'توجيه تجريبي');

-- 12) عطبرة - الإسعاف والحالات الطبية - منخفضة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'محتاجين أدوية سكري وضغط لكبار السن في عطبرة', NOW() - INTERVAL 40 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('عطبرة', 'تحديد يدوي على الخريطة', 17.7, 33.99);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 1, 'الإسعاف والحالات الطبية', '{"original_text": "محتاجين أدوية سكري وضغط لكبار السن في عطبرة", "processed_text": "محتاجين أدوية سكري وضغط لكبار السن في عطبرة", "case_type": "الإسعاف والحالات الطبية", "location": "عطبرة", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 40 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'منخفضة', 0.7, '[]', NOW() - INTERVAL 40 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 40 HOUR, 'منخفضة', 'new');

-- 13) بورتسودان - المأوى والإيواء - منخفضة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'أسر نازحة وصلت بورتسودان محتاجة مكان سكن', NOW() - INTERVAL 72 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('بورتسودان', 'تحديد يدوي على الخريطة', 19.6, 37.21);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 4, 'المأوى والإيواء', '{"original_text": "أسر نازحة وصلت بورتسودان محتاجة مكان سكن", "processed_text": "أسر نازحة وصلت بورتسودان محتاجة مكان سكن", "case_type": "المأوى والإيواء", "location": "بورتسودان", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 72 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'منخفضة', 0.7, '[]', NOW() - INTERVAL 72 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 72 HOUR, 'منخفضة', 'closed');
SET @r = LAST_INSERT_ID();
INSERT INTO ReportOrganization (report_id, organization_id, assignment_status, notes) VALUES (@r, 7, 'active', 'توجيه تجريبي');

-- 14) الدلنج - البحث عن المفقودين - متوسطة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'شاب مفقود من 3 أيام في الدلنج آخر مرة شافوه في الطريق للسوق', NOW() - INTERVAL 18 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('الدلنج', 'تحديد يدوي على الخريطة', 12.05, 29.65);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 5, 'البحث عن المفقودين', '{"original_text": "شاب مفقود من 3 أيام في الدلنج آخر مرة شافوه في الطريق للسوق", "processed_text": "شاب مفقود من 3 أيام في الدلنج آخر مرة شافوه في الطريق للسوق", "case_type": "البحث عن المفقودين", "location": "الدلنج", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 18 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'متوسطة', 0.81, '[]', NOW() - INTERVAL 18 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 18 HOUR, 'متوسطة', 'new');

-- 15) سنار - الأجسام الغريبة ومخلفات الحرب - متوسطة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'جسم غريب معدني في مزرعة جنب سنار الناس خايفين يقربوا', NOW() - INTERVAL 22 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('سنار', 'تحديد يدوي على الخريطة', 13.56, 33.62);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 7, 'الأجسام الغريبة ومخلفات الحرب', '{"original_text": "جسم غريب معدني في مزرعة جنب سنار الناس خايفين يقربوا", "processed_text": "جسم غريب معدني في مزرعة جنب سنار الناس خايفين يقربوا", "case_type": "الأجسام الغريبة ومخلفات الحرب", "location": "سنار", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 22 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'متوسطة', 0.81, '[]', NOW() - INTERVAL 22 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 22 HOUR, 'متوسطة', 'in_progress');
SET @r = LAST_INSERT_ID();
INSERT INTO ReportOrganization (report_id, organization_id, assignment_status, notes) VALUES (@r, 6, 'active', 'توجيه تجريبي');

-- 16) بابنوسة - الإجلاء - عاجلة
INSERT INTO RescuePost (source_id, content, published_at, processing_status) VALUES (@src, 'محتاجين ترحيل أسر من منطقة الاشتباكات في بابنوسة بسرعة', NOW() - INTERVAL 6 HOUR, 'processed');
SET @p = LAST_INSERT_ID();
INSERT INTO Location (city, neighborhood, latitude, longitude) VALUES ('بابنوسة', 'تحديد يدوي على الخريطة', 11.33, 27.81);
SET @l = LAST_INSERT_ID();
INSERT INTO EmergencyCase (post_id, type_id, title, description, detected_at, verification_status, is_distress) VALUES (@p, 2, 'الإجلاء', '{"original_text": "محتاجين ترحيل أسر من منطقة الاشتباكات في بابنوسة بسرعة", "processed_text": "محتاجين ترحيل أسر من منطقة الاشتباكات في بابنوسة بسرعة", "case_type": "الإجلاء", "location": "بابنوسة", "location_status": "map_pin", "needs": [], "evidence": [], "negation_cues": [], "detection_result": "استغاثة"}', NOW() - INTERVAL 6 HOUR, 'verified', 1);
SET @c = LAST_INSERT_ID();
INSERT INTO SeverityAssessment (case_id, location_id, severity_level, confidence_score, reason, assessed_at) VALUES (@c, @l, 'عاجلة', 0.92, '[]', NOW() - INTERVAL 6 HOUR);
INSERT INTO Report (case_id, created_at, priority, status) VALUES (@c, NOW() - INTERVAL 6 HOUR, 'عاجلة', 'new');
