"""SQLite store for Research Hub.

One data directory = one research project. Everything the dashboard shows lives in
``hub.sqlite3``; uploaded files live under ``uploads/``. All writes go through
``Store.apply_ops`` so that user edits and approved agent proposals share one code
path, one validation layer and one activity log.
"""
from __future__ import annotations

import json
import re
import secrets
import sqlite3
import threading
from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from .defaults import DEFAULT_RESOURCES, DEFAULT_SETTINGS, DEFAULT_STAGES, SECRET_SETTINGS

SCHEMA_VERSION = 1

STAGE_STATUS = ("todo", "active", "review", "done", "blocked")
PROVIDERS = ("openalex", "wiley", "semantic", "wos")
RQ_STATUS = ("draft", "refined", "answered")
VAR_ROLES = ("iv", "dv", "med", "mod", "ctrl", "other")
PAPER_STATUS = ("candidate", "to_read", "reading", "done", "excluded")
RESOURCE_KINDS = ("database", "folder", "mcp", "code", "link")
REMOVED_SETTINGS = ("paperread_url", "paperread_library")
MODULES = ("", "literature", "rq", "variables", "code", "writing")
RELATION_KINDS = ("effect", "moderates")
# Lange & Pfarrer (2017): the five core building blocks of a theory paper ("5C").
FIVE_C = ("common", "complication", "concern", "course", "contribution")
COMPLICATION_TYPES = ("", "problem", "puzzle", "twist")
# Bono & McNamara (2011), "Publishing in AMJ — Part 2: Research design"
MEASURE_SOURCES = ("", "self", "supervisor", "peer", "objective", "manipulated", "other")
DESIGN_PURPOSES = ("", "describe", "change", "causal")
DESIGN_TYPES = ("", "cross_sectional", "longitudinal", "experiment")
CHECK_STATUS = ("", "ok", "issue")
QUESTION_TYPES = ("", "explain", "compare", "critique", "apply", "creative")
MOCK_STATUS = ("draft", "done")
THEORY_STRATEGY = ("", "single", "competing", "combining", "integrating")
HOOK_TYPES = ("", "trend", "quote")
ESTABLISH = ("", "synthesized", "progressive", "noncoherence")
PROBLEMATIZE = ("", "incompleteness", "inadequacy", "incommensurability")
CONTRIB_TYPES = ("", "shifting", "creation")
REWRITE = ("", "ruthless", "iterative", "map")
QUESTION_KINDS = ("past", "predicted", "practice")
QUESTION_STATUS = ("new", "practiced", "mastered")
DIFFICULTY = ("", "easy", "medium", "hard")
SIGNS = ("", "+", "-")
EVIDENCE = ("", "supports", "contradicts", "mixed", "defines", "measures", "mentions")

# Field specs: name -> (type, extra). Types: str, text, int, bool, enum, ref, json
ENTITIES: dict[str, dict] = {
    "stage": {
        "table": "stages",
        "fields": {
            "key": ("str", None), "position": ("int", None),
            "title_zh": ("str", None), "title_en": ("str", None),
            "desc_zh": ("text", None), "desc_en": ("text", None),
            "status": ("enum", STAGE_STATUS), "progress": ("int", (0, 100)),
            "start_date": ("date", None), "due_date": ("date", None),
            "notes": ("text", None), "module": ("enum", MODULES), "goal": ("text", None),
        },
        "required": ("title_zh",),
    },
    "task": {
        "table": "tasks",
        "fields": {
            "stage_id": ("ref", "stage"), "title": ("str", None), "done": ("bool", None),
            "due_date": ("date", None), "position": ("int", None),
        },
        "required": ("stage_id", "title"),
    },
    "rq": {
        "table": "rqs",
        "fields": {
            "code": ("str", None), "text": ("text", None), "hypothesis": ("text", None),
            "status": ("enum", RQ_STATUS), "notes": ("text", None), "position": ("int", None),
        },
        "required": ("text",),
    },
    "variable": {
        "table": "variables",
        "fields": {
            "symbol": ("str", None), "name_zh": ("str", None), "name_en": ("str", None),
            "role": ("enum", VAR_ROLES), "definition": ("text", None),
            "measurement": ("text", None), "notes": ("text", None), "position": ("int", None),
            # research design: who reports it and when (common method variance, temporal order)
            "measure_source": ("enum", MEASURE_SOURCES), "wave": ("int", (0, 20)),
            # control variables: Becker (2005) as cited by Bono & McNamara — related to Y, to X, and not a core/mediating variable
            "ctrl_y": ("bool", None), "ctrl_x": ("bool", None), "ctrl_not_core": ("bool", None), "rationale": ("text", None),
        },
        "required": ("symbol",),
    },
    "paper": {
        "table": "papers",
        "fields": {
            "title": ("str", None), "authors": ("str", None), "year": ("int", (0, 3000)),
            "venue": ("str", None), "doi": ("str", None), "url": ("str", None),
            "abstract": ("text", None), "local_path": ("str", None), "citekey": ("str", None),
            "source": ("str", None), "status": ("enum", PAPER_STATUS), "rating": ("int", (0, 5)),
            "tags": ("str", None), "notes": ("text", None),
            "openalex_id": ("str", None),
            # 5C reading notes: answer the five questions for every paper you read
            "c_common": ("text", None), "c_complication": ("text", None), "c_concern": ("text", None),
            "c_course": ("text", None), "c_contribution": ("text", None),
            "complication_type": ("enum", COMPLICATION_TYPES),
            "story_role": ("enum", ("",) + FIVE_C),  # which block of MY story this paper supports
            "folder": ("str", None),  # reading-notes folder, e.g. a course week or an exam topic
            "review_date": ("date", None), "review_interval": ("int", (0, 365)),
        },
        "required": ("title",),
    },
    "hook": {  # the Introduction plan (Grant & Pollock, 2011, "Setting the hook"); fixed row, key "main"
        "table": "hook",
        "fields": {
            "key": ("str", None), "origin": ("text", None), "intro": ("text", None), "versions": ("int", (0, 999)),
            "hook_type": ("enum", HOOK_TYPES), "establish": ("enum", ESTABLISH), "problematize": ("enum", PROBLEMATIZE),
            "contribution_type": ("enum", CONTRIB_TYPES), "rewrite": ("enum", REWRITE),
        },
        "required": ("key",),
        "fixed": True,
    },
    "design": {  # one research-design profile per workspace (fixed row, key "main")
        "table": "design",
        "fields": {
            "key": ("str", None), "purpose": ("enum", DESIGN_PURPOSES), "design": ("enum", DESIGN_TYPES),
            "waves": ("int", (0, 20)), "sample": ("text", None), "limitations": ("text", None),
            **{f"q{i}_status": ("enum", CHECK_STATUS) for i in range(1, 6)},
            **{f"q{i}_note": ("text", None) for i in range(1, 6)},
        },
        "required": ("key",),
        "fixed": True,
    },
    "topic": {  # the thesis title and why it is worth doing (fixed row, key "main")
        "table": "topic",
        "fields": {"key": ("str", None), "title": ("str", None), "title_en": ("str", None), "reason": ("text", None),
                   "benefit": ("text", None), "audience": ("str", None), "checked": ("text", None)},
        "required": ("key",),
        "fixed": True,
    },
    "question": {  # exam preparation: past, predicted and practice essay questions, grouped in folders
        "table": "questions",
        "fields": {
            "folder": ("str", None), "kind": ("enum", QUESTION_KINDS), "text": ("text", None), "source": ("str", None),
            "year": ("int", (0, 3000)), "difficulty": ("enum", DIFFICULTY), "analysis": ("text", None),
            "outline": ("text", None), "answer": ("text", None), "minutes": ("int", (0, 600)),
            "score": ("int", (0, 100)), "status": ("enum", QUESTION_STATUS), "paper_id": ("int", None),
            "feedback": ("text", None), "position": ("int", None),
            "review_date": ("date", None), "review_interval": ("int", (0, 365)),  # spaced review: next date, current gap in days
            "qtype": ("enum", QUESTION_TYPES), "rubric": ("text", None),  # rubric: one "criterion | points | what earns them" per line
        },
        "required": ("text",),
    },
    "mock": {  # a mock exam paper: several questions answered in one sitting
        "table": "mocks",
        "fields": {"title": ("str", None), "question_ids": ("str", None), "minutes": ("int", (0, 600)), "status": ("enum", MOCK_STATUS),
                   "score": ("int", (0, 100)), "seconds": ("int", (0, 86400)), "feedback": ("text", None)},
        "required": ("title",),
    },
    "attempt": {  # one handed-in practice answer; kept so progress on a question can be seen over time
        "table": "attempts",
        "fields": {"question_id": ("ref", "question"), "answer": ("text", None), "score": ("int", (0, 100)), "coverage": ("int", (0, 100)),
                   "feedback": ("text", None), "seconds": ("int", (0, 86400)), "mock_id": ("int", None), "breakdown": ("text", None)},
        "required": ("question_id",),
    },
    "story": {  # my own research story, one row per C (fixed: updated, never created or deleted)
        "table": "story",
        "fields": {"key": ("enum", FIVE_C), "sentence": ("text", None), "notes": ("text", None)},
        "required": ("key",),
        "fixed": True,
    },
    "relation": {  # a hypothesised path in the research model, e.g. H1: X1 → Y1 (+)
        "table": "relations",
        "fields": {
            "source_id": ("ref", "variable"), "target_id": ("ref", "variable"),
            "kind": ("enum", RELATION_KINDS), "moderates_id": ("ref?", "relation"),
            "sign": ("enum", SIGNS), "label": ("str", None), "note": ("text", None), "position": ("int", None),
            # grounding the hypothesis (Sparrowe & Mayer, 2011): theory, evidence and, above all, explanatory logic
            "theory": ("str", None), "evidence": ("text", None), "logic": ("text", None),
            "context": ("str", None), "alt": ("text", None),
        },
        "required": ("source_id", "target_id"),
    },
    "grounding": {  # the theory section as a whole; fixed row, key "main"
        "table": "grounding",
        "fields": {
            "key": ("str", None), "main_theory": ("str", None), "strategy": ("enum", THEORY_STRATEGY),
            "strategy_reason": ("text", None), "positioning": ("text", None), "why_these": ("text", None),
            **{f"c{i}_status": ("enum", CHECK_STATUS) for i in range(1, 7)},
        },
        "required": ("key",),
        "fixed": True,
    },
    "resource": {
        "table": "resources",
        "fields": {
            "kind": ("enum", RESOURCE_KINDS), "name": ("str", None), "target": ("str", None),
            "notes": ("text", None), "stage_id": ("ref?", "stage"), "position": ("int", None),
        },
        "required": ("kind", "name"),
    },
    "file": {
        "table": "files",
        "fields": {
            "stage_id": ("ref?", "stage"), "paper_id": ("ref?", "paper"), "name": ("str", None),
            "stored": ("str", None), "size": ("int", None), "mime": ("str", None),
        },
        "required": ("name", "stored"),
        "internal": True,  # created only by the upload endpoint, never through proposals
    },
    "update": {  # progress log: one entry per check-in ("where am I now?")
        "table": "updates",
        "fields": {
            "stage_id": ("ref?", "stage"), "note": ("text", None), "progress_before": ("int", (0, 100)),
            "progress_after": ("int", (0, 100)), "files": ("text", None), "source": ("str", None),
        },
        "required": ("note",),
        "internal": True,  # written by the check-in endpoint
    },
}

LINKS: dict[str, dict] = {
    "rq_variable": {"table": "rq_variables", "a": ("rq_id", "rq"), "b": ("variable_id", "variable"), "extra": {}},
    "rq_paper": {"table": "rq_papers", "a": ("rq_id", "rq"), "b": ("paper_id", "paper"), "extra": {"note": ("text", None)}},
    "variable_paper": {
        "table": "variable_papers", "a": ("variable_id", "variable"), "b": ("paper_id", "paper"),
        "extra": {"evidence": ("enum", EVIDENCE), "note": ("text", None)},
    },
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS settings (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS stages (
  id INTEGER PRIMARY KEY, key TEXT NOT NULL DEFAULT '', position INTEGER NOT NULL DEFAULT 0,
  title_zh TEXT NOT NULL DEFAULT '', title_en TEXT NOT NULL DEFAULT '',
  desc_zh TEXT NOT NULL DEFAULT '', desc_en TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'todo', progress INTEGER NOT NULL DEFAULT 0,
  start_date TEXT NOT NULL DEFAULT '', due_date TEXT NOT NULL DEFAULT '',
  notes TEXT NOT NULL DEFAULT '', module TEXT NOT NULL DEFAULT '',
  created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
  id INTEGER PRIMARY KEY, stage_id INTEGER NOT NULL REFERENCES stages(id) ON DELETE CASCADE,
  title TEXT NOT NULL DEFAULT '', done INTEGER NOT NULL DEFAULT 0, due_date TEXT NOT NULL DEFAULT '',
  position INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rqs (
  id INTEGER PRIMARY KEY, code TEXT NOT NULL DEFAULT '', text TEXT NOT NULL DEFAULT '',
  hypothesis TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'draft', notes TEXT NOT NULL DEFAULT '',
  position INTEGER NOT NULL DEFAULT 0, created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS variables (
  id INTEGER PRIMARY KEY, symbol TEXT NOT NULL DEFAULT '', name_zh TEXT NOT NULL DEFAULT '',
  name_en TEXT NOT NULL DEFAULT '', role TEXT NOT NULL DEFAULT 'iv', definition TEXT NOT NULL DEFAULT '',
  measurement TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '', position INTEGER NOT NULL DEFAULT 0,
  created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS papers (
  id INTEGER PRIMARY KEY, title TEXT NOT NULL DEFAULT '', authors TEXT NOT NULL DEFAULT '',
  year INTEGER NOT NULL DEFAULT 0, venue TEXT NOT NULL DEFAULT '', doi TEXT NOT NULL DEFAULT '',
  url TEXT NOT NULL DEFAULT '', abstract TEXT NOT NULL DEFAULT '', local_path TEXT NOT NULL DEFAULT '',
  citekey TEXT NOT NULL DEFAULT '', source TEXT NOT NULL DEFAULT 'manual', status TEXT NOT NULL DEFAULT 'to_read',
  rating INTEGER NOT NULL DEFAULT 0, tags TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
  openalex_id TEXT NOT NULL DEFAULT '',
  created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS resources (
  id INTEGER PRIMARY KEY, kind TEXT NOT NULL DEFAULT 'link', name TEXT NOT NULL DEFAULT '',
  target TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
  stage_id INTEGER REFERENCES stages(id) ON DELETE SET NULL, position INTEGER NOT NULL DEFAULT 0,
  created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS files (
  id INTEGER PRIMARY KEY, stage_id INTEGER REFERENCES stages(id) ON DELETE SET NULL,
  paper_id INTEGER REFERENCES papers(id) ON DELETE SET NULL, name TEXT NOT NULL DEFAULT '',
  stored TEXT NOT NULL DEFAULT '', size INTEGER NOT NULL DEFAULT 0, mime TEXT NOT NULL DEFAULT '',
  created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS rq_variables (
  rq_id INTEGER NOT NULL REFERENCES rqs(id) ON DELETE CASCADE,
  variable_id INTEGER NOT NULL REFERENCES variables(id) ON DELETE CASCADE,
  created TEXT NOT NULL, PRIMARY KEY (rq_id, variable_id)
);
CREATE TABLE IF NOT EXISTS rq_papers (
  rq_id INTEGER NOT NULL REFERENCES rqs(id) ON DELETE CASCADE,
  paper_id INTEGER NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
  note TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, PRIMARY KEY (rq_id, paper_id)
);
CREATE TABLE IF NOT EXISTS variable_papers (
  variable_id INTEGER NOT NULL REFERENCES variables(id) ON DELETE CASCADE,
  paper_id INTEGER NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
  evidence TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', created TEXT NOT NULL,
  PRIMARY KEY (variable_id, paper_id)
);
CREATE TABLE IF NOT EXISTS proposals (
  id INTEGER PRIMARY KEY, source TEXT NOT NULL DEFAULT 'agent', title TEXT NOT NULL DEFAULT '',
  summary TEXT NOT NULL DEFAULT '', ops_json TEXT NOT NULL DEFAULT '[]', status TEXT NOT NULL DEFAULT 'pending',
  result TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, decided TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS activity (
  id INTEGER PRIMARY KEY, at TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
  entity TEXT NOT NULL DEFAULT '', entity_id INTEGER, summary TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS seen_files (path TEXT PRIMARY KEY, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS updates (
  id INTEGER PRIMARY KEY, stage_id INTEGER REFERENCES stages(id) ON DELETE SET NULL, note TEXT NOT NULL DEFAULT '',
  progress_before INTEGER NOT NULL DEFAULT 0, progress_after INTEGER NOT NULL DEFAULT 0, files TEXT NOT NULL DEFAULT '',
  source TEXT NOT NULL DEFAULT 'user', created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS relations (
  id INTEGER PRIMARY KEY, source_id INTEGER NOT NULL REFERENCES variables(id) ON DELETE CASCADE,
  target_id INTEGER NOT NULL REFERENCES variables(id) ON DELETE CASCADE, kind TEXT NOT NULL DEFAULT 'effect',
  moderates_id INTEGER REFERENCES relations(id) ON DELETE SET NULL, sign TEXT NOT NULL DEFAULT '',
  label TEXT NOT NULL DEFAULT '', note TEXT NOT NULL DEFAULT '', position INTEGER NOT NULL DEFAULT 0,
  created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS story (
  id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, sentence TEXT NOT NULL DEFAULT '', notes TEXT NOT NULL DEFAULT '',
  created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS grounding (
  id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, main_theory TEXT NOT NULL DEFAULT '', strategy TEXT NOT NULL DEFAULT '',
  strategy_reason TEXT NOT NULL DEFAULT '', positioning TEXT NOT NULL DEFAULT '', why_these TEXT NOT NULL DEFAULT '',
  c1_status TEXT NOT NULL DEFAULT '', c2_status TEXT NOT NULL DEFAULT '', c3_status TEXT NOT NULL DEFAULT '',
  c4_status TEXT NOT NULL DEFAULT '', c5_status TEXT NOT NULL DEFAULT '', c6_status TEXT NOT NULL DEFAULT '',
  created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS hook (
  id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, origin TEXT NOT NULL DEFAULT '', intro TEXT NOT NULL DEFAULT '',
  versions INTEGER NOT NULL DEFAULT 0, hook_type TEXT NOT NULL DEFAULT '', establish TEXT NOT NULL DEFAULT '',
  problematize TEXT NOT NULL DEFAULT '', contribution_type TEXT NOT NULL DEFAULT '', rewrite TEXT NOT NULL DEFAULT '',
  created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS topic (
  id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, title TEXT NOT NULL DEFAULT '', title_en TEXT NOT NULL DEFAULT '',
  reason TEXT NOT NULL DEFAULT '', benefit TEXT NOT NULL DEFAULT '', audience TEXT NOT NULL DEFAULT '',
  checked TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS questions (
  id INTEGER PRIMARY KEY, folder TEXT NOT NULL DEFAULT '', kind TEXT NOT NULL DEFAULT 'past', text TEXT NOT NULL,
  source TEXT NOT NULL DEFAULT '', year INTEGER NOT NULL DEFAULT 0, difficulty TEXT NOT NULL DEFAULT '',
  analysis TEXT NOT NULL DEFAULT '', outline TEXT NOT NULL DEFAULT '', answer TEXT NOT NULL DEFAULT '',
  minutes INTEGER NOT NULL DEFAULT 0, score INTEGER NOT NULL DEFAULT 0, status TEXT NOT NULL DEFAULT 'new',
  paper_id INTEGER NOT NULL DEFAULT 0, feedback TEXT NOT NULL DEFAULT '', position INTEGER NOT NULL DEFAULT 0,
  created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts (
  id INTEGER PRIMARY KEY, question_id INTEGER NOT NULL REFERENCES questions(id) ON DELETE CASCADE, answer TEXT NOT NULL DEFAULT '',
  score INTEGER NOT NULL DEFAULT 0, coverage INTEGER NOT NULL DEFAULT 0, feedback TEXT NOT NULL DEFAULT '', seconds INTEGER NOT NULL DEFAULT 0,
  created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mocks (
  id INTEGER PRIMARY KEY, title TEXT NOT NULL, question_ids TEXT NOT NULL DEFAULT '', minutes INTEGER NOT NULL DEFAULT 0,
  status TEXT NOT NULL DEFAULT 'draft', score INTEGER NOT NULL DEFAULT 0, seconds INTEGER NOT NULL DEFAULT 0,
  feedback TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS design (
  id INTEGER PRIMARY KEY, key TEXT NOT NULL UNIQUE, purpose TEXT NOT NULL DEFAULT '', design TEXT NOT NULL DEFAULT '',
  waves INTEGER NOT NULL DEFAULT 0, sample TEXT NOT NULL DEFAULT '', limitations TEXT NOT NULL DEFAULT '',
  q1_status TEXT NOT NULL DEFAULT '', q2_status TEXT NOT NULL DEFAULT '', q3_status TEXT NOT NULL DEFAULT '',
  q4_status TEXT NOT NULL DEFAULT '', q5_status TEXT NOT NULL DEFAULT '',
  q1_note TEXT NOT NULL DEFAULT '', q2_note TEXT NOT NULL DEFAULT '', q3_note TEXT NOT NULL DEFAULT '',
  q4_note TEXT NOT NULL DEFAULT '', q5_note TEXT NOT NULL DEFAULT '', created TEXT NOT NULL, updated TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS usage (
  day TEXT NOT NULL, provider TEXT NOT NULL, requests INTEGER NOT NULL DEFAULT 0, tokens INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, provider)
);
CREATE INDEX IF NOT EXISTS idx_tasks_stage ON tasks(stage_id);
CREATE INDEX IF NOT EXISTS idx_proposals_status ON proposals(status);
CREATE INDEX IF NOT EXISTS idx_activity_at ON activity(at);
"""


class ValidationError(ValueError):
    """Raised for bad input; the message is shown to the user."""


class QuotaError(ValidationError):
    """Today's free quota for a provider is used up; it resets at local midnight."""

    def __init__(self, provider: str, limit: int):
        self.provider = provider
        super().__init__(f"daily limit reached for {provider} ({limit}); it resets at midnight — change it in Settings")


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _clean(entity: str, name: str, spec: tuple, value):
    kind, extra = spec
    if kind in ("str", "text"):
        text = "" if value is None else str(value)
        limit = 500 if kind == "str" else 50_000
        return text.strip()[:limit] if kind == "str" else text[:limit]
    if kind == "date":
        text = "" if value is None else str(value).strip()[:10]
        if text:
            try:
                datetime.strptime(text, "%Y-%m-%d")
            except ValueError:
                raise ValidationError(f"{entity}.{name}: expected YYYY-MM-DD") from None
        return text
    if kind == "int":
        try:
            number = int(value or 0)
        except (TypeError, ValueError):
            raise ValidationError(f"{entity}.{name}: expected a number") from None
        if extra:
            number = max(extra[0], min(extra[1], number))
        return number
    if kind == "bool":
        return 1 if value in (True, 1, "1", "true", "yes", "on") else 0
    if kind == "enum":
        text = "" if value is None else str(value).strip()
        if text not in extra:
            raise ValidationError(f"{entity}.{name}: must be one of {', '.join(x or '(empty)' for x in extra)}")
        return text
    if kind in ("ref", "ref?"):
        if value in (None, "", 0) and kind == "ref?":
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            raise ValidationError(f"{entity}.{name}: expected an id") from None
    raise AssertionError(kind)


class Store:
    def __init__(self, root: Path, lang: str = "zh"):
        self.root = Path(root).expanduser().resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / "uploads").mkdir(exist_ok=True)
        self.path = self.root / "hub.sqlite3"
        self._lock = threading.RLock()
        self.listeners: list = []  # callables(event: dict)
        with self.db() as db:
            db.executescript(SCHEMA)
            cols = {r["name"] for r in db.execute("PRAGMA table_info(stages)")}
            if "goal" not in cols:  # workspaces created by v1.0.0
                db.execute("ALTER TABLE stages ADD COLUMN goal TEXT NOT NULL DEFAULT ''")
            paper_cols = {r["name"] for r in db.execute("PRAGMA table_info(papers)")}
            for col in ("c_common", "c_complication", "c_concern", "c_course", "c_contribution", "complication_type", "story_role"):
                if col not in paper_cols:
                    db.execute(f"ALTER TABLE papers ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
            if "folder" not in paper_cols:
                db.execute("ALTER TABLE papers ADD COLUMN folder TEXT NOT NULL DEFAULT ''")
            for table in ("papers", "questions"):
                have = {r["name"] for r in db.execute(f"PRAGMA table_info({table})")}
                if "review_date" not in have:
                    db.execute(f"ALTER TABLE {table} ADD COLUMN review_date TEXT NOT NULL DEFAULT ''")
                    db.execute(f"ALTER TABLE {table} ADD COLUMN review_interval INTEGER NOT NULL DEFAULT 0")
            qcols = {r["name"] for r in db.execute("PRAGMA table_info(questions)")}
            for col in ("qtype", "rubric"):
                if col not in qcols:
                    db.execute(f"ALTER TABLE questions ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
            acols = {r["name"] for r in db.execute("PRAGMA table_info(attempts)")}
            if "mock_id" not in acols:
                db.execute("ALTER TABLE attempts ADD COLUMN mock_id INTEGER NOT NULL DEFAULT 0")
                db.execute("ALTER TABLE attempts ADD COLUMN breakdown TEXT NOT NULL DEFAULT ''")
            stamp = now()
            db.execute("INSERT OR IGNORE INTO topic (key, created, updated) VALUES ('main', ?, ?)", (stamp, stamp))
            db.execute("INSERT OR IGNORE INTO hook (key, created, updated) VALUES ('main', ?, ?)", (stamp, stamp))
            db.execute("INSERT OR IGNORE INTO grounding (key, created, updated) VALUES ('main', ?, ?)", (stamp, stamp))
            rel_cols = {r["name"] for r in db.execute("PRAGMA table_info(relations)")}
            for col in ("theory", "evidence", "logic", "context", "alt"):
                if col not in rel_cols:
                    db.execute(f"ALTER TABLE relations ADD COLUMN {col} TEXT NOT NULL DEFAULT ''")
            for key in FIVE_C:
                db.execute("INSERT OR IGNORE INTO story (key, created, updated) VALUES (?, ?, ?)", (key, stamp, stamp))
            db.execute("INSERT OR IGNORE INTO design (key, created, updated) VALUES ('main', ?, ?)", (stamp, stamp))
            var_cols = {r["name"] for r in db.execute("PRAGMA table_info(variables)")}
            for col, ddl in (("measure_source", "TEXT NOT NULL DEFAULT ''"), ("wave", "INTEGER NOT NULL DEFAULT 0"),
                             ("ctrl_y", "INTEGER NOT NULL DEFAULT 0"), ("ctrl_x", "INTEGER NOT NULL DEFAULT 0"),
                             ("ctrl_not_core", "INTEGER NOT NULL DEFAULT 0"), ("rationale", "TEXT NOT NULL DEFAULT ''")):
                if col not in var_cols:
                    db.execute(f"ALTER TABLE variables ADD COLUMN {col} {ddl}")
            # v1.1 dropped the PaperRead integration: keep the data, drop what pointed at it.
            db.execute(f"DELETE FROM settings WHERE k IN ({', '.join('?' * len(REMOVED_SETTINGS))})", REMOVED_SETTINGS)
            db.execute("DELETE FROM resources WHERE kind='paperread' AND name='PaperRead' AND target='http://127.0.0.1:8765'")
            db.execute("UPDATE resources SET kind='link' WHERE kind='paperread'")  # links the user added stay, as plain links
            if not db.execute("SELECT 1 FROM meta WHERE k='schema'").fetchone():
                self._seed(db, "en" if lang == "en" else "zh")

    # ------------------------------------------------------------------ plumbing
    @contextmanager
    def db(self):
        with self._lock:
            conn = sqlite3.connect(self.path, timeout=15)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA busy_timeout=15000")
            try:
                yield conn
                conn.commit()
            except BaseException:
                conn.rollback()
                raise
            finally:
                conn.close()

    def emit(self, event: dict) -> None:
        for listener in list(self.listeners):
            try:
                listener(event)
            except Exception:  # a dead SSE client must never break a write
                pass

    def _seed(self, db, lang: str) -> None:
        stamp = now()
        db.execute("INSERT INTO meta (k, v) VALUES ('schema', ?)", (str(SCHEMA_VERSION),))
        for i, stage in enumerate(DEFAULT_STAGES):
            db.execute(
                "INSERT INTO stages (key, position, title_zh, title_en, desc_zh, desc_en, module, status, created, updated)"
                " VALUES (?,?,?,?,?,?,?,?,?,?)",
                (stage["key"], i, stage["title_zh"], stage["title_en"], stage["desc_zh"], stage["desc_en"],
                 stage.get("module", ""), "active" if i == 0 else "todo", stamp, stamp),
            )
            sid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
            for j, (zh, en) in enumerate(stage.get("tasks", [])):
                db.execute("INSERT INTO tasks (stage_id, title, position, created, updated) VALUES (?,?,?,?,?)",
                           (sid, en if lang == "en" else zh, j, stamp, stamp))
        for i, res in enumerate(DEFAULT_RESOURCES):
            db.execute("INSERT INTO resources (kind, name, target, notes, position, created, updated) VALUES (?,?,?,?,?,?,?)",
                       (res["kind"], res["name"], res["target"], res.get("notes", ""), i, stamp, stamp))
        settings = dict(DEFAULT_SETTINGS)
        settings["agent_token"] = secrets.token_urlsafe(24)
        settings["language"] = lang
        for k, v in settings.items():
            db.execute("INSERT INTO settings (k, v) VALUES (?, ?)", (k, json.dumps(v)))
        db.execute("INSERT INTO activity (at, actor, action, summary) VALUES (?,?,?,?)",
                   (stamp, "system", "init", "Workspace created"))

    # ------------------------------------------------------------------ settings
    def settings(self, *, public: bool = False) -> dict:
        with self.db() as db:
            out = {r["k"]: json.loads(r["v"]) for r in db.execute("SELECT k, v FROM settings")}
        for k, v in DEFAULT_SETTINGS.items():
            out.setdefault(k, v)
        if public:
            for key in SECRET_SETTINGS:
                out[key + "_set"] = bool(out.pop(key, ""))
        return out

    def save_settings(self, patch: dict, actor: str = "user") -> dict:
        allowed = set(DEFAULT_SETTINGS) - {"agent_token"}  # rotated only via rotate_agent_token
        clean = {}
        for k, v in (patch or {}).items():
            if k not in allowed:
                raise ValidationError(f"unknown setting: {k}")
            default = DEFAULT_SETTINGS[k]
            if isinstance(default, bool):
                v = bool(v)
            elif isinstance(default, int):
                try:
                    v = int(v)
                except (TypeError, ValueError):
                    raise ValidationError(f"{k}: expected a number") from None
            elif isinstance(default, list):
                if isinstance(v, str):
                    v = [line.strip() for line in v.splitlines() if line.strip()]
                if not isinstance(v, list):
                    raise ValidationError(f"{k}: expected a list")
                v = [str(x).strip()[:1000] for x in v if str(x).strip()][:50]
            else:
                v = str(v or "").strip()[:2000]
            if k == "language" and v not in ("zh", "en"):
                raise ValidationError("language must be zh or en")
            if k == "code_timeout":
                v = max(10, min(86400, v))
            if k == "openalex_mailto" and v and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", v):
                raise ValidationError("OpenAlex contact must be an email address")
            if k == "project_deadline" and v:
                try:
                    datetime.strptime(v, "%Y-%m-%d")
                except ValueError:
                    raise ValidationError("project deadline must be YYYY-MM-DD") from None
            if k.startswith("quota_"):
                v = max(0, min(10_000_000, v))
            if k == "watch_providers":
                bad = [x for x in v if x not in PROVIDERS]
                if bad:
                    raise ValidationError(f"unknown literature source: {', '.join(bad)}")
            if k == "ai_provider" and v not in ("", "gemini", "groq", "openrouter", "ollama", "custom"):
                raise ValidationError("unknown AI provider")
            if k == "ai_base_url" and v and not re.match(r"^https?://[^\s/]+", v, re.I):
                raise ValidationError("AI base URL must start with http:// or https://")
            if k == "archive_rules":
                for line in v:
                    if "=>" not in line:
                        raise ValidationError(f"archive rule needs 'keyword => stage key': {line}")
            clean[k] = v
        with self.db() as db:
            for k, v in clean.items():
                db.execute("INSERT INTO settings (k, v) VALUES (?, ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, json.dumps(v)))
            if clean:
                self._log(db, actor, "settings", "", None, ", ".join(sorted(clean)))
        self.emit({"type": "changed", "entity": "settings"})
        return self.settings(public=True)

    def rotate_agent_token(self) -> str:
        token = secrets.token_urlsafe(24)
        with self.db() as db:
            db.execute("INSERT INTO settings (k, v) VALUES ('agent_token', ?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (json.dumps(token),))
            self._log(db, "user", "settings", "", None, "agent token rotated")
        return token

    # ------------------------------------------------------------------ reads
    def snapshot(self) -> dict:
        """Everything the dashboard needs in one request."""
        with self.db() as db:
            def rows(sql, *args):
                return [dict(r) for r in db.execute(sql, args)]

            data = {
                "stages": rows("SELECT * FROM stages ORDER BY position, id"),
                "tasks": rows("SELECT * FROM tasks ORDER BY stage_id, done, position, id"),
                "rqs": rows("SELECT * FROM rqs ORDER BY position, id"),
                "variables": rows("SELECT * FROM variables ORDER BY position, id"),
                "relations": rows("SELECT * FROM relations ORDER BY position, id"),
                "design": (rows("SELECT * FROM design WHERE key='main'") or [{}])[0],
                "topic": (rows("SELECT * FROM topic WHERE key='main'") or [{}])[0],
                "hook": (rows("SELECT * FROM hook WHERE key='main'") or [{}])[0],
                "grounding": (rows("SELECT * FROM grounding WHERE key='main'") or [{}])[0],
                "questions": rows("SELECT * FROM questions ORDER BY folder, position, id"),
                "attempts": rows("SELECT id, question_id, score, coverage, seconds, mock_id, created FROM attempts ORDER BY id DESC LIMIT 1000"),
                "mocks": rows("SELECT * FROM mocks ORDER BY id DESC LIMIT 200"),
                "story": rows("SELECT * FROM story ORDER BY CASE key WHEN 'common' THEN 0 WHEN 'complication' THEN 1 "
                              "WHEN 'concern' THEN 2 WHEN 'course' THEN 3 ELSE 4 END"),
                "papers": rows("SELECT * FROM papers ORDER BY updated DESC, id DESC"),
                "resources": rows("SELECT * FROM resources ORDER BY kind, position, id"),
                "files": rows("SELECT * FROM files ORDER BY created DESC, id DESC"),
                "rq_variables": rows("SELECT * FROM rq_variables"),
                "rq_papers": rows("SELECT * FROM rq_papers"),
                "variable_papers": rows("SELECT * FROM variable_papers"),
                "pending": db.execute("SELECT COUNT(*) FROM proposals WHERE status='pending'").fetchone()[0],
                "activity": rows("SELECT * FROM activity ORDER BY id DESC LIMIT 60"),
                "updates": rows("SELECT * FROM updates ORDER BY id DESC LIMIT 300"),
            }
        data["settings"] = self.settings(public=True)
        data["overall"] = overall_progress(data["stages"])
        return data

    def get(self, entity: str, eid: int) -> dict | None:
        spec = ENTITIES[entity]
        with self.db() as db:
            row = db.execute(f"SELECT * FROM {spec['table']} WHERE id=?", (eid,)).fetchone()
        return dict(row) if row else None

    def list_proposals(self, status: str = "pending", limit: int = 100) -> list[dict]:
        with self.db() as db:
            if status == "all":
                cur = db.execute("SELECT * FROM proposals ORDER BY id DESC LIMIT ?", (limit,))
            else:
                cur = db.execute("SELECT * FROM proposals WHERE status=? ORDER BY id DESC LIMIT ?", (status, limit))
            out = []
            for r in cur:
                item = dict(r)
                item["ops"] = json.loads(item.pop("ops_json") or "[]")
                if item["status"] == "pending":
                    item["conflicts"] = self._conflicts(db, item)
                out.append(item)
        return out

    def _conflicts(self, db, proposal: dict) -> list[int]:
        """Indices of update/delete ops whose target changed after the proposal was made,
        so the user sees that approving would overwrite newer data."""
        out = []
        for i, op in enumerate(proposal["ops"]):
            if not isinstance(op, dict) or op.get("op") not in ("update", "delete") or op.get("entity") not in ENTITIES:
                continue
            if op.get("op") == "update" and not op.get("data"):
                continue  # append-only updates never overwrite
            table = ENTITIES[op["entity"]]["table"]
            row = None
            if isinstance(op.get("id"), int):
                row = db.execute(f"SELECT updated FROM {table} WHERE id=?", (op["id"],)).fetchone()
            elif isinstance(op.get("match"), dict) and len(op["match"]) == 1:
                (field, value), = op["match"].items()
                if field in ENTITIES[op["entity"]]["fields"]:
                    rows = db.execute(f"SELECT updated FROM {table} WHERE {field}=?", (str(value),)).fetchall()
                    row = rows[0] if len(rows) == 1 else None
            if row and row["updated"] > proposal["created"]:
                out.append(i)
        return out

    # ------------------------------------------------------------------ writes
    def apply_ops(self, ops: list[dict], actor: str = "user", *, allow_internal: bool = False) -> list[dict]:
        """Validate and apply a batch atomically. Returns per-op results.

        Supported ops::

            {"op": "create", "entity": "paper", "data": {...}, "ref": "p1"}
            {"op": "update", "entity": "stage", "id": 3, "data": {...}}   # or "match": {"key": "lit"}
            {"op": "delete", "entity": "task", "id": 9}
            {"op": "link" | "unlink", "link": "variable_paper", "a": 1, "b": "$p1", "data": {...}}

        ``"$ref"`` strings point at objects created earlier in the same batch.
        """
        if not isinstance(ops, list) or not ops:
            raise ValidationError("ops must be a non-empty list")
        if len(ops) > 500:
            raise ValidationError("too many operations in one batch (max 500)")
        results: list[dict] = []
        refs: dict[str, int] = {}
        touched: set[str] = set()
        with self.db() as db:
            for index, op in enumerate(ops):
                try:
                    results.append(self._apply_one(db, op, refs, actor, allow_internal, touched))
                except ValidationError as e:
                    raise ValidationError(f"op #{index + 1}: {e}") from None
                except sqlite3.IntegrityError as e:
                    raise ValidationError(f"op #{index + 1}: {e}") from None
            stages = {t[1] for t in touched if isinstance(t, tuple) and t[0] == "stage_tasks"}
            manual = {t[1] for t in touched if isinstance(t, tuple) and t[0] == "manual_progress"}
            if stages - manual and self._auto_progress(db, stages - manual, actor):
                touched.add("stage")
        uploads = (self.root / "uploads").resolve()
        for item in touched:
            if isinstance(item, tuple) and item[0] == "unlink":
                try:
                    stored = (uploads / item[1]).resolve()
                    if stored.is_relative_to(uploads) and stored != uploads:
                        stored.unlink(missing_ok=True)
                except OSError:
                    pass
        for entity in sorted(e for e in touched if isinstance(e, str)):
            self.emit({"type": "changed", "entity": entity})
        return results

    def _resolve(self, value, refs: dict[str, int]):
        if isinstance(value, str) and value.startswith("$"):
            if value[1:] not in refs:
                raise ValidationError(f"unknown reference {value}")
            return refs[value[1:]]
        return value

    def _find(self, db, entity: str, op: dict, refs) -> int:
        spec = ENTITIES[entity]
        if "id" in op:
            eid = self._resolve(op["id"], refs)
            try:
                eid = int(eid)
            except (TypeError, ValueError):
                raise ValidationError("id must be a number") from None
            if not db.execute(f"SELECT 1 FROM {spec['table']} WHERE id=?", (eid,)).fetchone():
                raise ValidationError(f"{entity} #{eid} does not exist")
            return eid
        match = op.get("match")
        if isinstance(match, dict) and len(match) == 1:
            (field, value), = match.items()
            if field not in spec["fields"] or spec["fields"][field][0] not in ("str", "enum"):
                raise ValidationError(f"cannot match {entity} by {field}")
            rows = db.execute(f"SELECT id FROM {spec['table']} WHERE {field}=?", (str(value),)).fetchall()
            if len(rows) != 1:
                raise ValidationError(f"{entity} with {field}={value!r}: found {len(rows)} matches")
            return rows[0]["id"]
        raise ValidationError("update/delete needs an id or a single-field match")

    def _check_ref(self, db, target: str, value):
        if value is None:
            return
        table = ENTITIES[target]["table"]
        if not db.execute(f"SELECT 1 FROM {table} WHERE id=?", (value,)).fetchone():
            raise ValidationError(f"{target} #{value} does not exist")

    def _apply_one(self, db, op: dict, refs, actor, allow_internal, touched) -> dict:
        if not isinstance(op, dict):
            raise ValidationError("operation must be an object")
        kind = op.get("op")
        if kind in ("link", "unlink"):
            return self._link(db, op, refs, actor, touched)
        entity = op.get("entity")
        if entity not in ENTITIES:
            raise ValidationError(f"unknown entity {entity!r}")
        spec = ENTITIES[entity]
        if spec.get("fixed") and kind in ("create", "delete"):
            raise ValidationError(f"{entity} rows are fixed; only updates are allowed")
        if spec.get("internal") and not allow_internal and kind != "delete":
            raise ValidationError(f"{entity} records are managed by the upload endpoint")
        table = spec["table"]
        data = op.get("data") or {}
        if not isinstance(data, dict):
            raise ValidationError("data must be an object")
        clean = {}
        for field, value in data.items():
            if field not in spec["fields"]:
                raise ValidationError(f"unknown field {entity}.{field}")
            value = self._resolve(value, refs)
            fspec = spec["fields"][field]
            clean[field] = _clean(entity, field, fspec, value)
            if fspec[0] in ("ref", "ref?"):
                self._check_ref(db, fspec[1], clean[field])
        stamp = now()
        if kind == "create":
            for field in spec["required"]:
                if clean.get(field) in (None, ""):
                    raise ValidationError(f"{entity}.{field} is required")
            if "position" in spec["fields"] and "position" not in clean:
                clean["position"] = (db.execute(f"SELECT COALESCE(MAX(position), -1) + 1 FROM {table}").fetchone()[0])
            if entity == "variable" and "role" not in clean:
                clean["role"] = "iv"
            if entity == "relation":
                clean.setdefault("kind", "effect")
                if clean["source_id"] == clean["target_id"]:
                    raise ValidationError("a relation needs two different variables")
            if entity == "stage" and not clean.get("title_en"):
                clean["title_en"] = clean["title_zh"]
            cols = list(clean) + ["created", "updated"]
            db.execute(f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})",
                       [*clean.values(), stamp, stamp])
            eid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
            if op.get("ref"):
                refs[str(op["ref"])] = eid
            self._log(db, actor, "create", entity, eid, _label(entity, clean))
            if entity == "task":
                touched.add(("stage_tasks", clean["stage_id"]))
            touched.add(entity)
            return {"op": "create", "entity": entity, "id": eid}
        if kind == "update":
            eid = self._find(db, entity, op, refs)
            # "append": add text to the end of a text field at apply time, so a note
            # proposed earlier never overwrites what the user wrote in the meantime.
            append = op.get("append") or {}
            if not isinstance(append, dict):
                raise ValidationError("append must be an object")
            if append:
                current = dict(db.execute(f"SELECT * FROM {table} WHERE id=?", (eid,)).fetchone())
                for field, value in append.items():
                    if field not in spec["fields"] or spec["fields"][field][0] != "text":
                        raise ValidationError(f"cannot append to {entity}.{field}")
                    if field in clean:
                        raise ValidationError(f"{entity}.{field} is both set and appended")
                    old_text = (current.get(field) or "").rstrip()
                    addition = str(value or "").strip()
                    clean[field] = _clean(entity, field, spec["fields"][field], f"{old_text}\n\n{addition}" if old_text else addition)
            if not clean:
                return {"op": "update", "entity": entity, "id": eid, "changed": []}
            for field in spec["required"]:
                if field in clean and clean[field] in (None, ""):
                    raise ValidationError(f"{entity}.{field} cannot be empty")
            if entity == "stage" and "status" in clean:
                if clean["status"] == "done" and "progress" not in clean:
                    clean["progress"] = 100
            if entity == "task":
                prev = db.execute("SELECT stage_id FROM tasks WHERE id=?", (eid,)).fetchone()
                touched.add(("stage_tasks", prev["stage_id"]))
            if entity == "stage" and "progress" in clean and "status" not in clean:
                touched.add(("manual_progress", eid))
            sets = ", ".join(f"{k}=?" for k in clean)
            db.execute(f"UPDATE {table} SET {sets}, updated=? WHERE id=?", [*clean.values(), stamp, eid])
            row = dict(db.execute(f"SELECT * FROM {table} WHERE id=?", (eid,)).fetchone())
            if entity == "task":
                touched.add(("stage_tasks", row["stage_id"]))
            self._log(db, actor, "update", entity, eid, f"{_label(entity, row)}: {', '.join(clean)}")
            touched.add(entity)
            return {"op": "update", "entity": entity, "id": eid, "changed": list(clean)}
        if kind == "delete":
            eid = self._find(db, entity, op, refs)
            row = dict(db.execute(f"SELECT * FROM {table} WHERE id=?", (eid,)).fetchone())
            if entity == "stage" and db.execute("SELECT COUNT(*) FROM stages").fetchone()[0] <= 1:
                raise ValidationError("the pipeline needs at least one stage")
            db.execute(f"DELETE FROM {table} WHERE id=?", (eid,))
            if entity == "task":
                touched.add(("stage_tasks", row["stage_id"]))
            if entity == "file":
                # Remove the stored file only after the transaction commits (see apply_ops);
                # dry runs and failed batches must never touch the disk.
                touched.add(("unlink", row["stored"]))
            self._log(db, actor, "delete", entity, eid, _label(entity, row))
            touched.add(entity)
            return {"op": "delete", "entity": entity, "id": eid}
        raise ValidationError(f"unknown op {kind!r}")

    def _link(self, db, op, refs, actor, touched) -> dict:
        name = op.get("link")
        if name not in LINKS:
            raise ValidationError(f"unknown link {name!r}")
        spec = LINKS[name]
        a_col, a_ent = spec["a"]
        b_col, b_ent = spec["b"]
        a, b = self._resolve(op.get("a"), refs), self._resolve(op.get("b"), refs)  # may raise "unknown reference"
        try:
            a, b = int(a), int(b)
        except (TypeError, ValueError):
            raise ValidationError("link needs numeric a and b") from None
        self._check_ref(db, a_ent, a)
        self._check_ref(db, b_ent, b)
        table = spec["table"]
        names = []
        for ent, eid in ((a_ent, a), (b_ent, b)):
            row = db.execute(f"SELECT * FROM {ENTITIES[ent]['table']} WHERE id=?", (eid,)).fetchone()
            names.append(_label(ent, dict(row))[:60] if row else f"{ent} #{eid}")
        pair = f"{names[0]} ↔ {names[1]}"
        if op["op"] == "unlink":
            db.execute(f"DELETE FROM {table} WHERE {a_col}=? AND {b_col}=?", (a, b))
            self._log(db, actor, "unlink", name, a, pair)
        else:
            extra = {}
            for field, value in (op.get("data") or {}).items():
                if field not in spec["extra"]:
                    raise ValidationError(f"unknown field {name}.{field}")
                extra[field] = _clean(name, field, spec["extra"][field], value)
            cols = [a_col, b_col, *extra, "created"]
            update = ", ".join(f"{k}=excluded.{k}" for k in extra) or f"{a_col}=excluded.{a_col}"
            # "keep": add the link only if missing — never overwrite the user's evidence/note.
            conflict = "DO NOTHING" if op.get("keep") else f"DO UPDATE SET {update}"
            db.execute(
                f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})"
                f" ON CONFLICT({a_col}, {b_col}) {conflict}",
                [a, b, *extra.values(), now()],
            )
            self._log(db, actor, "link", name, a, pair + (f" ({extra['evidence']})" if extra.get("evidence") else ""))
        touched.add(name)
        return {"op": op["op"], "link": name, "a": a, "b": b}

    def _auto_progress(self, db, stage_ids, actor) -> bool:
        """With auto_progress_from_tasks on, a stage's progress follows its checklist:
        done tasks / all tasks. A finished stage is left alone."""
        row = db.execute("SELECT v FROM settings WHERE k='auto_progress_from_tasks'").fetchone()
        if row is not None and not json.loads(row["v"]):
            return False
        changed = False
        for sid in stage_ids:
            stage = db.execute("SELECT * FROM stages WHERE id=?", (sid,)).fetchone()
            if not stage or stage["status"] == "done":
                continue
            total, done = db.execute("SELECT COUNT(*), COALESCE(SUM(done), 0) FROM tasks WHERE stage_id=?", (sid,)).fetchone()
            if not total:
                continue
            progress = round(done * 100 / total)
            status = stage["status"]
            if progress == 100 and status in ("todo", "active"):
                status = "review"
            elif 0 < progress < 100 and status in ("todo", "review"):
                status = "active"
            if progress != stage["progress"] or status != stage["status"]:
                db.execute("UPDATE stages SET progress=?, status=?, updated=? WHERE id=?", (progress, status, now(), sid))
                self._log(db, actor, "update", "stage", sid, f"{stage['title_zh']}: progress {stage['progress']}→{progress} (tasks {done}/{total})")
                changed = True
        return changed

    # ------------------------------------------------------------------ daily usage (free API quotas)
    @staticmethod
    def today() -> str:
        return date.today().isoformat()  # local calendar day: quotas reset at local midnight

    def usage(self) -> dict:
        settings = self.settings()
        with self.db() as db:
            rows = {r["provider"]: dict(r) for r in db.execute("SELECT * FROM usage WHERE day=?", (self.today(),))}
        midnight = datetime.combine(date.today() + timedelta(days=1), datetime.min.time())
        out = {"day": self.today(), "resets_at": midnight.isoformat(timespec="minutes"),
               "resets_in_minutes": int((midnight - datetime.now()).total_seconds() // 60), "providers": {}}
        for name in (*PROVIDERS, "ai"):
            r = rows.get(name, {})
            out["providers"][name] = {"requests": r.get("requests", 0), "tokens": r.get("tokens", 0),
                                      "limit": settings.get(f"quota_{name}", 0),
                                      "token_limit": settings.get("quota_ai_tokens", 0) if name == "ai" else None}
        return out

    def take_quota(self, provider: str) -> None:
        """Count one request against today's quota, or refuse when it is used up."""
        settings = self.settings()
        limit = int(settings.get(f"quota_{provider}", 0) or 0)
        with self.db() as db:
            r = db.execute("SELECT requests, tokens FROM usage WHERE day=? AND provider=?", (self.today(), provider)).fetchone()
            used, tokens = (r["requests"], r["tokens"]) if r else (0, 0)
            if limit and used >= limit:
                raise QuotaError(provider, limit)
            if provider == "ai" and settings.get("quota_ai_tokens") and tokens >= int(settings["quota_ai_tokens"]):
                raise QuotaError("ai-tokens", int(settings["quota_ai_tokens"]))
            db.execute("INSERT INTO usage (day, provider, requests) VALUES (?, ?, 1)"
                       " ON CONFLICT(day, provider) DO UPDATE SET requests=requests+1", (self.today(), provider))
        self.emit({"type": "changed", "entity": "usage"})

    def add_tokens(self, provider: str, tokens: int) -> None:
        with self.db() as db:
            db.execute("INSERT INTO usage (day, provider, tokens) VALUES (?, ?, ?)"
                       " ON CONFLICT(day, provider) DO UPDATE SET tokens=tokens+excluded.tokens", (self.today(), provider, int(tokens)))

    def _log(self, db, actor, action, entity, eid, summary) -> None:
        db.execute("INSERT INTO activity (at, actor, action, entity, entity_id, summary) VALUES (?,?,?,?,?,?)",
                   (now(), str(actor)[:80], action, entity, eid, str(summary)[:300]))
        db.execute("DELETE FROM activity WHERE id <= (SELECT MAX(id) - 2000 FROM activity)")

    def log(self, actor: str, action: str, summary: str, entity: str = "", eid=None) -> None:
        with self.db() as db:
            self._log(db, actor, action, entity, eid, summary)
        self.emit({"type": "changed", "entity": "activity"})

    # ------------------------------------------------------------------ proposals
    def propose(self, source: str, title: str, ops: list[dict], summary: str = "") -> dict:
        """Queue changes for user confirmation. Ops are dry-run validated so the
        user never sees a proposal that cannot be applied as written."""
        source = (str(source or "agent").strip() or "agent")[:80]
        title = (str(title or "").strip() or "Untitled update")[:300]
        self.dry_run(ops)
        with self.db() as db:
            db.execute("INSERT INTO proposals (source, title, summary, ops_json, created) VALUES (?,?,?,?,?)",
                       (source, title, str(summary or "")[:5000], json.dumps(ops, ensure_ascii=False), now()))
            pid = db.execute("SELECT last_insert_rowid()").fetchone()[0]
            self._log(db, source, "propose", "proposal", pid, title)
        self.emit({"type": "proposal", "id": pid, "title": title, "source": source})
        return {"id": pid, "status": "pending"}

    def dry_run(self, ops: list[dict]) -> None:
        """Validate a batch against current data without committing it."""
        if not isinstance(ops, list) or not ops:
            raise ValidationError("ops must be a non-empty list")
        with self._lock:
            conn = sqlite3.connect(self.path, timeout=15)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys=ON")
            try:
                refs: dict[str, int] = {}
                for index, op in enumerate(ops):
                    if isinstance(op, dict) and ENTITIES.get(op.get("entity"), {}).get("internal"):
                        raise ValidationError(f"op #{index + 1}: {op.get('entity')} records cannot be changed by proposals")
                    try:
                        self._apply_one(conn, op, refs, "dry-run", False, set())
                    except ValidationError as e:
                        raise ValidationError(f"op #{index + 1}: {e}") from None
                    except sqlite3.IntegrityError as e:
                        raise ValidationError(f"op #{index + 1}: {e}") from None
            finally:
                conn.rollback()
                conn.close()

    def decide(self, pid: int, approve: bool, ops: list[dict] | None = None) -> dict:
        # Hold the store lock for the whole check-apply-mark sequence so two
        # concurrent approvals of one proposal cannot both apply it.
        with self._lock:
            return self._decide(pid, approve, ops)

    def _decide(self, pid: int, approve: bool, ops: list[dict] | None) -> dict:
        with self.db() as db:
            row = db.execute("SELECT * FROM proposals WHERE id=?", (pid,)).fetchone()
        if not row:
            raise ValidationError(f"proposal #{pid} does not exist")
        if row["status"] != "pending":
            raise ValidationError(f"proposal #{pid} is already {row['status']}")
        result = ""
        status = "rejected"
        if approve:
            original = json.loads(row["ops_json"])
            if ops is not None:
                # Partial approval: only a subset of the proposed ops, unchanged and in order.
                remaining = [json.dumps(o, sort_keys=True) for o in original]
                for op in ops:
                    key = json.dumps(op, sort_keys=True)
                    if key not in remaining:
                        raise ValidationError("approved changes must be a subset of the proposal")
                    remaining = remaining[remaining.index(key) + 1:]
                if not ops:
                    raise ValidationError("select at least one change")
            batch = ops if ops is not None else original
            out = self.apply_ops(batch, actor=f"{row['source']} (approved)")
            status = "approved"
            result = json.dumps(out)
            if ops is not None:
                with self.db() as db:
                    db.execute("UPDATE proposals SET ops_json=? WHERE id=?", (json.dumps(ops, ensure_ascii=False), pid))
        with self.db() as db:
            db.execute("UPDATE proposals SET status=?, decided=?, result=? WHERE id=? AND status='pending'",
                       (status, now(), result, pid))
            self._log(db, "user", status, "proposal", pid, row["title"])
        self.emit({"type": "changed", "entity": "proposal"})
        return {"id": pid, "status": status}

    # ------------------------------------------------------------------ seen files (folder watcher)
    def unseen(self, paths: list[str]) -> list[str]:
        if not paths:
            return []
        with self.db() as db:
            known = {r["path"] for r in db.execute("SELECT path FROM seen_files")}
            known |= {r["local_path"] for r in db.execute("SELECT local_path FROM papers WHERE local_path<>''")}
        return [p for p in paths if p not in known]

    def mark_seen(self, paths: list[str]) -> None:
        with self.db() as db:
            db.executemany("INSERT OR IGNORE INTO seen_files (path, at) VALUES (?, ?)", [(p, now()) for p in paths])


def _label(entity: str, row: dict) -> str:
    for key in ("title", "title_zh", "symbol", "code", "name", "text"):
        if row.get(key):
            text = str(row[key])
            if entity == "variable" and (row.get("name_zh") or row.get("name_en")):
                text += f" {row.get('name_zh') or row.get('name_en')}"
            return text[:120]
    return f"{entity}"


def overall_progress(stages: list[dict]) -> int:
    if not stages:
        return 0
    return round(sum(100 if s["status"] == "done" else int(s["progress"] or 0) for s in stages) / len(stages))
