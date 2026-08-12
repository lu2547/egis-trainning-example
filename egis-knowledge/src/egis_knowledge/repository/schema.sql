-- egis-knowledge 表结构：字段对齐 WeKnora（knowledge_base/knowledge/chunk/knowledge_tag），
-- 表名 ek_ 前缀独立，避免与运行中的 WeKnora 互相写脏。

-- 库：属主库(owner) / 个人库(personal)；子库类型 doc / knowledge / experience
CREATE TABLE IF NOT EXISTS ek_library (
    id_library        varchar(64) PRIMARY KEY,
    name              varchar(255) NOT NULL,
    owner_type        varchar(16)  NOT NULL,           -- personal | owner
    sub_type          varchar(16)  NOT NULL,           -- doc | knowledge | experience
    owner             varchar(128) NOT NULL DEFAULT '',
    description       text         NOT NULL DEFAULT '',
    chunking_config   jsonb        NOT NULL DEFAULT '{}',
    collection_name   varchar(128) NOT NULL,
    created_at        timestamptz  NOT NULL DEFAULT now(),
    updated_at        timestamptz  NOT NULL DEFAULT now(),
    deleted_at        timestamptz
);

-- 目录树（对齐 knowledge_tag：parent 自引用）
CREATE TABLE IF NOT EXISTS ek_tag (
    id_tag            varchar(64) PRIMARY KEY,
    name              varchar(255) NOT NULL,
    id_library        varchar(64)  NOT NULL REFERENCES ek_library(id_library),
    owner             varchar(128) NOT NULL DEFAULT '',
    parent_id_tag     varchar(64)  NOT NULL DEFAULT '',
    sort              integer      NOT NULL DEFAULT 0,
    created_at        timestamptz  NOT NULL DEFAULT now(),
    updated_at        timestamptz  NOT NULL DEFAULT now(),
    deleted_at        timestamptz
);
CREATE INDEX IF NOT EXISTS idx_ek_tag_library ON ek_tag(id_library) WHERE deleted_at IS NULL;

-- 文档（对齐 knowledge）
CREATE TABLE IF NOT EXISTS ek_document (
    id_document       varchar(64) PRIMARY KEY,
    id_library        varchar(64)  NOT NULL REFERENCES ek_library(id_library),
    type              varchar(32)  NOT NULL DEFAULT 'file',
    title             varchar(512) NOT NULL DEFAULT '',
    description       text         NOT NULL DEFAULT '',
    parse_status      varchar(32)  NOT NULL DEFAULT 'pending',
    enable_status     char(1)      NOT NULL DEFAULT '0',  -- 0=启用 1=禁用
    embedding_model   varchar(128) NOT NULL DEFAULT '',
    file_name         varchar(512) NOT NULL DEFAULT '',
    file_type         varchar(32)  NOT NULL DEFAULT '',
    file_size         bigint       NOT NULL DEFAULT 0,
    file_path         text         NOT NULL DEFAULT '',
    file_hash         varchar(128) NOT NULL DEFAULT '',
    created_at        timestamptz  NOT NULL DEFAULT now(),
    updated_at        timestamptz  NOT NULL DEFAULT now(),
    processed_at      timestamptz,
    error_message     text         NOT NULL DEFAULT '',
    deleted_at        timestamptz,
    id_tag            varchar(64)  NOT NULL DEFAULT '',
    summary_status    varchar(32)  NOT NULL DEFAULT '',
    collection_name   varchar(128) NOT NULL DEFAULT '',
    metadata          jsonb        NOT NULL DEFAULT '{}'
);
CREATE INDEX IF NOT EXISTS idx_ek_document_library ON ek_document(id_library) WHERE deleted_at IS NULL;

-- 分块（对齐 chunk：pre/next_chunk_id 支持深读扩展）
CREATE TABLE IF NOT EXISTS ek_chunk (
    id_chunk          varchar(64) PRIMARY KEY,
    id_library        varchar(64)  NOT NULL,
    id_document       varchar(64)  NOT NULL REFERENCES ek_document(id_document),
    content           text         NOT NULL,
    chunk_index       integer      NOT NULL DEFAULT 0,
    is_enabled        boolean      NOT NULL DEFAULT true,
    start_at          integer      NOT NULL DEFAULT 0,
    end_at            integer      NOT NULL DEFAULT 0,
    pre_chunk_id      varchar(64)  NOT NULL DEFAULT '',
    next_chunk_id     varchar(64)  NOT NULL DEFAULT '',
    chunk_type        varchar(32)  NOT NULL DEFAULT 'text',
    parent_chunk_id   varchar(64)  NOT NULL DEFAULT '',
    id_tag            varchar(64)  NOT NULL DEFAULT '',
    metadata          jsonb        NOT NULL DEFAULT '{}',
    created_at        timestamptz  NOT NULL DEFAULT now(),
    updated_at        timestamptz  NOT NULL DEFAULT now(),
    deleted_at        timestamptz
);
CREATE INDEX IF NOT EXISTS idx_ek_chunk_document ON ek_chunk(id_document) WHERE deleted_at IS NULL;

-- 经验库：问题分类 / 问题 / 思维链(Skills路径) / 参考文档路径 / 输出格式
CREATE TABLE IF NOT EXISTS ek_experience (
    id_experience      varchar(64) PRIMARY KEY,
    id_library         varchar(64)  NOT NULL REFERENCES ek_library(id_library),
    category           varchar(255) NOT NULL DEFAULT '',
    question           text         NOT NULL,
    reasoning_path     text         NOT NULL DEFAULT '',
    reference_doc_path text         NOT NULL DEFAULT '',
    output_format      text         NOT NULL DEFAULT '',
    is_enabled         boolean      NOT NULL DEFAULT true,
    metadata           jsonb        NOT NULL DEFAULT '{}',
    created_at         timestamptz  NOT NULL DEFAULT now(),
    updated_at         timestamptz  NOT NULL DEFAULT now(),
    deleted_at         timestamptz
);
CREATE INDEX IF NOT EXISTS idx_ek_experience_library ON ek_experience(id_library) WHERE deleted_at IS NULL;

-- 评估案例集：question + 参考答案(ground_truth)，manual 手建 / auto 自动生成
CREATE TABLE IF NOT EXISTS ek_eval_case (
    id_case           varchar(64) PRIMARY KEY,
    id_library        varchar(64)  NOT NULL REFERENCES ek_library(id_library),
    question          text         NOT NULL,
    ground_truth      text         NOT NULL DEFAULT '',
    category          varchar(128) NOT NULL DEFAULT '',
    source            varchar(16)  NOT NULL DEFAULT 'manual',  -- manual | auto
    id_document       varchar(64)  NOT NULL DEFAULT '',
    created_at        timestamptz  NOT NULL DEFAULT now(),
    updated_at        timestamptz  NOT NULL DEFAULT now(),
    deleted_at        timestamptz
);
CREATE INDEX IF NOT EXISTS idx_ek_eval_case_library ON ek_eval_case(id_library) WHERE deleted_at IS NULL;

-- 评估运行：一次运行 = 库内全部案例打分；summary 存各指标均分
CREATE TABLE IF NOT EXISTS ek_eval_run (
    id_run            varchar(64) PRIMARY KEY,
    id_library        varchar(64)  NOT NULL REFERENCES ek_library(id_library),
    status            varchar(16)  NOT NULL DEFAULT 'running',  -- running | done | error
    mode              varchar(16)  NOT NULL DEFAULT 'hybrid',
    top_k             integer      NOT NULL DEFAULT 5,
    summary           jsonb        NOT NULL DEFAULT '{}',
    error_message     text         NOT NULL DEFAULT '',
    created_at        timestamptz  NOT NULL DEFAULT now(),
    finished_at       timestamptz,
    deleted_at        timestamptz
);
CREATE INDEX IF NOT EXISTS idx_ek_eval_run_library ON ek_eval_run(id_library) WHERE deleted_at IS NULL;

-- 单案例评估明细：scores 分段打分，retrieved 召回片段快照
CREATE TABLE IF NOT EXISTS ek_eval_result (
    id_result         varchar(64) PRIMARY KEY,
    id_run            varchar(64)  NOT NULL REFERENCES ek_eval_run(id_run),
    id_case           varchar(64)  NOT NULL,
    question          text         NOT NULL,
    ground_truth      text         NOT NULL DEFAULT '',
    answer            text         NOT NULL DEFAULT '',
    scores            jsonb        NOT NULL DEFAULT '{}',
    total_score       numeric(6,4) NOT NULL DEFAULT 0,
    retrieved         jsonb        NOT NULL DEFAULT '[]',
    error_message     text         NOT NULL DEFAULT '',
    created_at        timestamptz  NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_ek_eval_result_run ON ek_eval_result(id_run);
