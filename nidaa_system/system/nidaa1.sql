CREATE DATABASE IF NOT EXISTS nidaa1;
USE nidaa1;

-- 1. Source
CREATE TABLE Source (
    source_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    platform_name VARCHAR(100) NOT NULL,
    source_type VARCHAR(50) NOT NULL,
    source_url TEXT,
    connection_status VARCHAR(30) DEFAULT 'active',
    CHECK (platform_name = 'Facebook')
);

-- 2. RescuePost
CREATE TABLE RescuePost (
    post_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    source_id BIGINT NOT NULL,
    content TEXT NOT NULL,
    published_at DATETIME,
    post_url TEXT,
    processing_status VARCHAR(30) DEFAULT 'new',
    FOREIGN KEY (source_id) REFERENCES Source(source_id)
);

-- 3. Media
CREATE TABLE Media (
    media_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    post_id BIGINT NOT NULL,
    media_type VARCHAR(30) NOT NULL,
    file_url TEXT NOT NULL,
    attached_at DATETIME,
    description TEXT,
    FOREIGN KEY (post_id) REFERENCES RescuePost(post_id)
);

-- 4. Keyword
CREATE TABLE Keyword (
    keyword_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    keyword_text VARCHAR(150) NOT NULL UNIQUE,
    category VARCHAR(100),
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- 5. PostKeyword
CREATE TABLE PostKeyword (
    post_keyword_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    post_id BIGINT NOT NULL,
    keyword_id BIGINT NOT NULL,
    detected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (post_id, keyword_id),
    FOREIGN KEY (post_id) REFERENCES RescuePost(post_id),
    FOREIGN KEY (keyword_id) REFERENCES Keyword(keyword_id)
);

-- 6. CaseType
CREATE TABLE CaseType (
    type_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    type_name VARCHAR(150) NOT NULL UNIQUE,
    description TEXT,
    default_organization VARCHAR(150)
);

-- 7. Location
CREATE TABLE Location (
    location_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    city VARCHAR(150),
    area VARCHAR(150),
    neighborhood VARCHAR(150),
    latitude DECIMAL(9,6) CHECK (latitude BETWEEN -90 AND 90),
    longitude DECIMAL(9,6) CHECK (longitude BETWEEN -180 AND 180)
);

-- 8. EmergencyCase
CREATE TABLE EmergencyCase (
    case_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    post_id BIGINT NOT NULL,
    type_id BIGINT,
    title VARCHAR(255) NOT NULL,
    description TEXT,
    detected_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    verification_status VARCHAR(30) NOT NULL,
    is_distress BOOLEAN NOT NULL,
    FOREIGN KEY (post_id) REFERENCES RescuePost(post_id),
    FOREIGN KEY (type_id) REFERENCES CaseType(type_id)
);

-- 9. SeverityAssessment
CREATE TABLE SeverityAssessment (
    assessment_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    case_id BIGINT NOT NULL,
    location_id BIGINT,
    severity_level VARCHAR(20) NOT NULL,
    confidence_score DECIMAL(5,4) CHECK (confidence_score BETWEEN 0 AND 1),
    reason TEXT,
    assessed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    CHECK (severity_level IN ('عاجلة','متوسطة','منخفضة')),
    FOREIGN KEY (case_id) REFERENCES EmergencyCase(case_id),
    FOREIGN KEY (location_id) REFERENCES Location(location_id)
);

-- 10. Organization
CREATE TABLE Organization (
    organization_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    type VARCHAR(100) NOT NULL,
    specialization VARCHAR(150),
    coverage_area TEXT,
    contact_info TEXT,
    status VARCHAR(30) DEFAULT 'active'
);

-- 11. Report
CREATE TABLE Report (
    report_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    case_id BIGINT NOT NULL UNIQUE,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    priority VARCHAR(20) NOT NULL,
    status VARCHAR(30) DEFAULT 'new',
    notes TEXT,
    CHECK (priority IN ('عاجلة','متوسطة','منخفضة')),
    FOREIGN KEY (case_id) REFERENCES EmergencyCase(case_id)
);

-- 12. ReportOrganization
CREATE TABLE ReportOrganization (
    report_org_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    report_id BIGINT NOT NULL,
    organization_id BIGINT NOT NULL,
    assigned_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    assignment_status VARCHAR(30) NOT NULL,
    notes TEXT,
    FOREIGN KEY (report_id) REFERENCES Report(report_id),
    FOREIGN KEY (organization_id) REFERENCES Organization(organization_id)
);

-- 13. User
CREATE TABLE User (
    user_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    organization_id BIGINT,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(150) UNIQUE,
    phone VARCHAR(20),
    password_hash VARCHAR(255),
    role_name VARCHAR(100) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    description TEXT,
    FOREIGN KEY (organization_id) REFERENCES Organization(organization_id)
);

-- 14. CaseFollowUp
CREATE TABLE CaseFollowUp (
    followup_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    report_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    action_date DATETIME DEFAULT CURRENT_TIMESTAMP,
    action_type VARCHAR(100) NOT NULL,
    description TEXT NOT NULL,
    resulting_status VARCHAR(30),
    notes TEXT,
    FOREIGN KEY (report_id) REFERENCES Report(report_id),
    FOREIGN KEY (user_id) REFERENCES User(user_id)
);

-- 15. Notification
CREATE TABLE Notification (
    notification_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    report_id BIGINT,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    notification_type VARCHAR(50) NOT NULL,
    sent_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    delivery_status VARCHAR(30) NOT NULL,
    FOREIGN KEY (report_id) REFERENCES Report(report_id)
);

-- 16. NotificationRecipient
CREATE TABLE NotificationRecipient (
    recipient_id BIGINT AUTO_INCREMENT PRIMARY KEY,
    notification_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    received_at DATETIME,
    read_at DATETIME,
    receipt_status VARCHAR(30) NOT NULL,
    FOREIGN KEY (notification_id) REFERENCES Notification(notification_id),
    FOREIGN KEY (user_id) REFERENCES User(user_id)
);

-- بيانات أولية
INSERT INTO Source (platform_name, source_type) VALUES ('Facebook', 'page/group');
INSERT INTO CaseType (type_name) VALUES ('الإسعاف والحالات الطبية'), ('الإجلاء'), ('الغذاء والمياه'), ('المأوى والإيواء'), ('البحث عن المفقودين'), ('الحالات الأمنية'), ('الأجسام الغريبة ومخلفات الحرب');
INSERT INTO Organization (organization_id, name, type, specialization) VALUES
    (1, 'غرف الطوارئ', 'تنسيق', 'تنسيق البلاغات والطوارئ'),
    (2, 'المنظمات الطبية', 'طبي', 'الإسعاف والحالات الطبية'),
    (3, 'فرق الحماية المدنية والدفاع المدني', 'حماية مدنية', 'الحماية المدنية والدفاع المدني'),
    (4, 'فرق البحث والإنقاذ', 'إنقاذ', 'الإجلاء والبحث والإنقاذ'),
    (5, 'الشرطة', 'أمني', 'الحالات الأمنية'),
    (6, 'جهات مكافحة الألغام ومخلفات الحرب', 'إزالة ألغام', 'الأجسام الغريبة ومخلفات الحرب'),
    (7, 'الجهات الحكومية وصناع القرار', 'حكومي', 'الدعم الحكومي والإيواء والغذاء');



