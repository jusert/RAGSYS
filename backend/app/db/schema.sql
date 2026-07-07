CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    source_path TEXT NOT NULL,
    equipment_type TEXT DEFAULT '摩托车发动机',
    equipment_model TEXT DEFAULT '通用',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(title, source_path)
);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER,
    source_type TEXT NOT NULL DEFAULT 'manual',
    title TEXT NOT NULL,
    page INTEGER,
    section TEXT,
    content TEXT NOT NULL,
    equipment_type TEXT DEFAULT '摩托车发动机',
    equipment_model TEXT DEFAULT '通用',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(document_id) REFERENCES documents(id)
);

CREATE VIRTUAL TABLE IF NOT EXISTS knowledge_chunks_fts USING fts5(
    title,
    section,
    content,
    content='knowledge_chunks',
    content_rowid='id',
    tokenize='unicode61'
);

CREATE TRIGGER IF NOT EXISTS knowledge_chunks_ai AFTER INSERT ON knowledge_chunks BEGIN
    INSERT INTO knowledge_chunks_fts(rowid, title, section, content)
    VALUES (new.id, new.title, coalesce(new.section, ''), new.content);
END;

CREATE TRIGGER IF NOT EXISTS knowledge_chunks_ad AFTER DELETE ON knowledge_chunks BEGIN
    INSERT INTO knowledge_chunks_fts(knowledge_chunks_fts, rowid, title, section, content)
    VALUES ('delete', old.id, old.title, coalesce(old.section, ''), old.content);
END;

CREATE TRIGGER IF NOT EXISTS knowledge_chunks_au AFTER UPDATE ON knowledge_chunks BEGIN
    INSERT INTO knowledge_chunks_fts(knowledge_chunks_fts, rowid, title, section, content)
    VALUES ('delete', old.id, old.title, coalesce(old.section, ''), old.content);
    INSERT INTO knowledge_chunks_fts(rowid, title, section, content)
    VALUES (new.id, new.title, coalesce(new.section, ''), new.content);
END;

CREATE TABLE IF NOT EXISTS workflows (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    equipment_type TEXT,
    equipment_model TEXT,
    maintenance_level TEXT,
    title TEXT,
    description TEXT
);

CREATE TABLE IF NOT EXISTS workflow_steps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    workflow_id INTEGER,
    step_no INTEGER,
    step_title TEXT,
    step_content TEXT,
    safety_notice TEXT,
    required_tools TEXT,
    check_item TEXT,
    FOREIGN KEY(workflow_id) REFERENCES workflows(id)
);

CREATE TABLE IF NOT EXISTS repair_cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT,
    equipment_type TEXT,
    equipment_model TEXT,
    fault_description TEXT,
    cause_analysis TEXT,
    repair_solution TEXT,
    result TEXT,
    status TEXT DEFAULT 'pending',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS model_feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT,
    model_answer TEXT,
    corrected_answer TEXT,
    feedback_type TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
