-- ============================================================================
-- TeachBack - MySQL 8.0+ Database Schema
-- ============================================================================
-- Çalıştırma (Terminal / MySQL CLI):
--   mysql -u root -p < teachback_mysql_schema.sql
-- Veya MySQL Workbench'te açıp doğrudan Execute (⚡) butonuna basın.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS teachback
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE teachback;

-- 1. users (Kullanıcı / Öğrenci Hesapları)
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    full_name VARCHAR(150) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'student',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. courses (Dersler)
CREATE TABLE IF NOT EXISTS courses (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_courses_user_id (user_id),
    CONSTRAINT fk_courses_user
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. materials (Ders Materyalleri / Notlar)
CREATE TABLE IF NOT EXISTS materials (
    id INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    raw_text LONGTEXT NOT NULL,
    file_path VARCHAR(500) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_materials_course_id (course_id),
    CONSTRAINT fk_materials_course
        FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. concepts (Kavram Düğümleri / Knowledge Graph Nodes)
CREATE TABLE IF NOT EXISTS concepts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT NOT NULL,
    name VARCHAR(150) NOT NULL,
    description TEXT NULL,
    difficulty INT NOT NULL DEFAULT 1,
    INDEX idx_concepts_course_id (course_id),
    CONSTRAINT chk_concepts_difficulty CHECK (difficulty BETWEEN 1 AND 5),
    CONSTRAINT fk_concepts_course
        FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. concept_edges (Kavram İlişkileri / Knowledge Graph Edges)
CREATE TABLE IF NOT EXISTS concept_edges (
    id INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT NOT NULL,
    source_concept_id INT NOT NULL,
    target_concept_id INT NOT NULL,
    relation_type VARCHAR(50) NOT NULL DEFAULT 'prerequisite',
    UNIQUE KEY uq_concept_edge (source_concept_id, target_concept_id),
    INDEX idx_concept_edges_course_id (course_id),
    INDEX idx_concept_edges_source (source_concept_id),
    INDEX idx_concept_edges_target (target_concept_id),
    CONSTRAINT chk_concept_edge_no_self_loop CHECK (source_concept_id <> target_concept_id),
    CONSTRAINT fk_concept_edges_course
        FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE,
    CONSTRAINT fk_concept_edges_source
        FOREIGN KEY (source_concept_id) REFERENCES concepts (id) ON DELETE CASCADE,
    CONSTRAINT fk_concept_edges_target
        FOREIGN KEY (target_concept_id) REFERENCES concepts (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. teachback_sessions (Anlatım / Değerlendirme Oturumları)
CREATE TABLE IF NOT EXISTS teachback_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    course_id INT NOT NULL,
    concept_id INT NOT NULL,
    status VARCHAR(30) NOT NULL DEFAULT 'active',
    overall_score DOUBLE NULL,
    summary_feedback TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_teachback_sessions_user_id (user_id),
    INDEX idx_teachback_sessions_course_id (course_id),
    INDEX idx_teachback_sessions_concept_id (concept_id),
    CONSTRAINT chk_sessions_status CHECK (status IN ('active', 'completed')),
    CONSTRAINT chk_sessions_score CHECK (overall_score IS NULL OR (overall_score >= 0 AND overall_score <= 100)),
    CONSTRAINT fk_sessions_user
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_sessions_course
        FOREIGN KEY (course_id) REFERENCES courses (id) ON DELETE CASCADE,
    CONSTRAINT fk_sessions_concept
        FOREIGN KEY (concept_id) REFERENCES concepts (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. session_messages (Sohbet Geçmişi ve Agent Logları)
CREATE TABLE IF NOT EXISTS session_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL,
    role VARCHAR(20) NOT NULL,
    content LONGTEXT NOT NULL,
    agent_metadata JSON NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_session_messages_session_id (session_id),
    CONSTRAINT chk_messages_role CHECK (role IN ('student', 'agent')),
    CONSTRAINT fk_messages_session
        FOREIGN KEY (session_id) REFERENCES teachback_sessions (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. student_concept_states (Öğrenci Kavram Hakimiyeti ve Eksik Takibi)
CREATE TABLE IF NOT EXISTS student_concept_states (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    concept_id INT NOT NULL,
    mastery_score DOUBLE NOT NULL DEFAULT 0.0,
    status VARCHAR(30) NOT NULL DEFAULT 'not_started',
    misconceptions JSON NULL,
    last_assessed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_user_concept_state (user_id, concept_id),
    INDEX idx_student_concept_states_user_id (user_id),
    INDEX idx_student_concept_states_concept_id (concept_id),
    CONSTRAINT chk_states_score CHECK (mastery_score >= 0 AND mastery_score <= 100),
    CONSTRAINT chk_states_status CHECK (status IN ('not_started', 'needs_review', 'misconception', 'mastered')),
    CONSTRAINT fk_states_user
        FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT fk_states_concept
        FOREIGN KEY (concept_id) REFERENCES concepts (id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
