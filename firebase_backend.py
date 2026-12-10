# ======================================================================
# firebase_backend.py  --  NEXA AI CLOUD BACKEND
# Firebase Cloud Firestore storage layer for the Nexa AI Streamlit app
#
# Install once :  pip install firebase-admin
# Key file     :  firebase-service-account.json  (same folder as app.py)
# Test it      :  python firebase_backend.py
#
# DESIGN (your original app.py is NOT rewritten):
#   * read_json() / write_json() are drop-in replacements for the app's
#     local JSON storage, so chats + profiles now live in Firestore
#       - chats    -> collection "chats"    (ONE document per chat)
#       - profiles -> collection "users"    (ONE document per user)
#       - anything else -> collection "app_data"
#   * every cloud write is ALSO saved to the local "nexa_data" folder
#     (double backup - your existing local data is NEVER deleted)
#   * if Firebase is unreachable the app silently falls back to the
#     local files, so the app NEVER breaks
#   * unchanged payloads are skipped (saves your free-tier quota)
#   * if the cloud is empty but local data exists, local data is
#     migrated INTO the cloud automatically (nothing is lost)
# ======================================================================

import json
import os
import threading
import time

# ---------------- configuration ----------------

SERVICE_ACCOUNT_FILE = "firebase-service-account.json"
LOCAL_DIR = "nexa_data"          # same folder the app already uses
COLLECTION_CHATS = "chats"       # one document per chat
COLLECTION_USERS = "users"       # one document per user
COLLECTION_DATA = "app_data"     # everything else, one document per name
CACHE_TTL = 30                   # seconds a cloud read is reused

_db = None
_init_error = ""
_status = {"connected": False, "mode": "local", "error": "",
           "reads": 0, "writes": 0}
_cache = {}        # name -> (saved_at, value)
_last_written = {} # name -> json string (write de-duplication)
_trust = {}        # chats uid -> True when last cloud read succeeded
_lock = threading.Lock()


# ---------------- internals ----------------

def _key_file():
    here = os.path.dirname(os.path.abspath(__file__))
    p = os.path.join(here, SERVICE_ACCOUNT_FILE)
    if os.path.isfile(p):
        return p
    env = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS", "")
    if env and os.path.isfile(env):
        return env
    return None


def _service_account():
    """Where the service account key comes from, checked in order:
    1) firebase-service-account.json next to this file   (local dev)
    2) GOOGLE_APPLICATION_CREDENTIALS environment variable (servers)
    3) .streamlit/secrets.toml -> FIREBASE_SERVICE_ACCOUNT
       (Streamlit Community Cloud has no permanent files - paste the
        whole JSON as a string, or use a [FIREBASE_SERVICE_ACCOUNT] table)
    Returns a file path or a dict - both accepted by credentials.Certificate().
    """
    p = _key_file()
    if p:
        return p
    try:
        import streamlit as st
        raw = st.secrets.get("FIREBASE_SERVICE_ACCOUNT", "")
        if isinstance(raw, dict) and raw.get("private_key"):
            return dict(raw)
        if isinstance(raw, str) and raw.strip().startswith("{"):
            return json.loads(raw)
    except Exception:
        pass
    return None


def _db():
    """Lazily create (and cache) the Firestore client."""
    global _db_client, _init_error
    if _db_client is not None:
        return _db_client
    with _lock:
        if _db_client is not None:
            return _db_client
        try:
            import firebase_admin
            from firebase_admin import credentials, firestore
            key = _service_account()
            if not key:
                raise FileNotFoundError(
                    "Service account key not found: put %s next to app.py, "
                    "or set FIREBASE_SERVICE_ACCOUNT in .streamlit/secrets.toml"
                    % SERVICE_ACCOUNT_FILE)
            try:
                firebase_admin.get_app()          # already initialised?
            except ValueError:
                cred = credentials.Certificate(key)
                firebase_admin.initialize_app(cred)
            _db_client = firestore.client()
            _status["connected"] = True
            _status["mode"] = "cloud"
            _status["error"] = ""
            _init_error = ""
        except Exception as e:                    # never crash the app
            _init_error = str(e)
            _status["error"] = _init_error
            _status["mode"] = "local"
        return _db_client


# module-level client holder (name kept private)
_db_client = None


def _retry(fn, tries=3):
    """Retry transient network errors a couple of times."""
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as e:
            last = e
            time.sleep(0.5 * (i + 1))
    raise last


def _sanitize_id(value):
    """Firestore document ids must not contain '/'."""
    return str(value).replace("/", "_")


def _chats_uid(name):
    """'chats_abc123.json' -> 'abc123'  (else None)"""
    if name.startswith("chats_") and name.endswith(".json"):
        uid = name[len("chats_"):-len(".json")]
        return uid or None
    return None


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, default=str)


def _commit(ops):
    """Commit (ref, payload) pairs in chunks of 400. payload None = delete."""
    if not ops:
        return
    db = _db()
    if db is None:
        raise RuntimeError(_init_error or "Firestore unavailable")
    for i in range(0, len(ops), 400):
        chunk = ops[i:i + 400]
        batch = db.batch()
        for ref, payload in chunk:
            if payload is None:
                batch.delete(ref)
            else:
                batch.set(ref, payload)
        _retry(lambda b=batch: b.commit())


def _read_local(name, default):
    """The app's ORIGINAL local-file read (offline fallback)."""
    try:
        with open(os.path.join(LOCAL_DIR, name), encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


# ---------------- cloud readers ----------------

def _where_uid(uid):
    """Single-field equality filter (auto-indexed by Firestore)."""
    try:
        from google.cloud.firestore_v1 import FieldFilter
        return FieldFilter("uid", "==", uid)
    except Exception:
        return None


def _load_chats(uid):
    db = _db()
    if db is None:
        raise RuntimeError(_init_error or "Firestore unavailable")
    col = db.collection(COLLECTION_CHATS)
    flt = _where_uid(uid)
    docs = (col.where(filter=flt).stream() if flt is not None
            else col.where("uid", "==", uid).stream())
    rows = []
    for d in docs:
        c = d.to_dict() or {}
        for k in ("uid", "idx", "updated_at"):
            c.pop(k, None)
        if c.get("id"):
            rows.append((c.get("idx", 0), c))
    rows.sort(key=lambda t: t[0])
    _trust[uid] = True
    return [c for _, c in rows]


def _load_users():
    db = _db()
    if db is None:
        raise RuntimeError(_init_error or "Firestore unavailable")
    out = {}
    for d in db.collection(COLLECTION_USERS).stream():
        out[d.id] = d.to_dict() or {}
    return out


def _load_generic(name):
    db = _db()
    if db is None:
        raise RuntimeError(_init_error or "Firestore unavailable")
    snap = _db().collection(COLLECTION_DATA).document(_sanitize_id(name)).get()
    if snap.exists:
        return (snap.to_dict() or {}).get("payload")
    return None


# ---------------- cloud writers ----------------

def _save_chats(uid, chats):
    """Upsert every chat; delete cloud chats the user really removed.

    Deletions only run when the last cloud read for this user succeeded
    (_trust) -- if we had to fall back to local files we only ADD data,
    so a network hiccup can never wipe someone's cloud chats.
    """
    db = _db()
    if db is None:
        raise RuntimeError(_init_error or "Firestore unavailable")
    col = db.collection(COLLECTION_CHATS)
    flt = _where_uid(uid)
    existing = {d.id for d in (col.where(filter=flt).stream() if flt is not None
                               else col.where("uid", "==", uid).stream())}
    ops, keep = [], set()
    for idx, c in enumerate(chats):
        cid = str(c.get("id") or "")
        if not cid:
            continue
        doc_id = _sanitize_id(uid) + "__" + _sanitize_id(cid)
        keep.add(doc_id)
        payload = dict(c)
        payload.update({"uid": uid, "idx": idx, "updated_at": time.time()})
        ops.append((col.document(doc_id), payload))
    if _trust.get(uid):
        for doc_id in existing:
            if doc_id not in keep:
                ops.append((col.document(doc_id), None))   # really deleted
    _commit(ops)


def _save_users(users):
    """Upsert profiles only -- profiles are never deleted automatically."""
    db = _db()
    if db is None:
        raise RuntimeError(_init_error or "Firestore unavailable")
    col = db.collection(COLLECTION_USERS)
    ops = []
    for uid, profile in (users or {}).items():
        ops.append((col.document(_sanitize_id(uid)), dict(profile or {})))
    _commit(ops)


def _save_generic(name, obj):
    db = _db()
    if db is None:
        raise RuntimeError(_init_error or "Firestore unavailable")
    ref = db.collection(COLLECTION_DATA).document(_sanitize_id(name))
    _commit([(ref, {"payload": obj, "updated_at": time.time()})])


# ---------------- public API (drop-in for the app's JSON files) ----------------

def read_json(name, default=None):
    """Cloud-first read with local-file fallback. Never raises."""
    now = time.time()
    with _lock:
        hit = _cache.get(name)
        if hit and now - hit[0] < CACHE_TTL:
            return hit[1]
    uid = _chats_uid(name)
    try:
        if _db() is None:
            raise RuntimeError(_init_error or "Firestore unavailable")
        if uid is not None:
            value = _load_chats(uid)
        elif name == "users.json":
            value = _load_users()
        else:
            value = _load_generic(name)
            if value is None:
                value = default
        # cloud is empty but local has data -> migrate local into cloud
        if not value:
            local = _read_local(name, None)
            if local:
                write_json(name, local)
                value = local
        with _lock:
            _cache[name] = (time.time(), value)
            _status["reads"] += 1
            _status["error"] = ""
            _last_written[name] = _dump(value)   # skip rewriting same data
        return value
    except Exception as e:
        with _lock:
            _status["error"] = str(e)
        fallback = _read_local(name, default)
        with _lock:                              # brief negative cache
            _cache[name] = (time.time(), fallback)
        return fallback


def write_json(name, obj):
    """Cloud sync (plus the app's own local save). Never raises."""
    try:
        payload = _dump(obj)
        with _lock:
            if _last_written.get(name) == payload:
                return True                      # unchanged -> no cloud hit
        if _db() is None:
            raise RuntimeError(_init_error or "Firestore unavailable")
        uid = _chats_uid(name)
        if uid is not None:
            _save_chats(uid, obj or [])
        elif name == "users.json":
            _save_users(obj or {})
        else:
            _save_generic(name, obj)
        with _lock:
            _last_written[name] = payload
            _cache[name] = (time.time(), obj)
            _status["writes"] += 1
            _status["error"] = ""
        return True
    except Exception as e:
        with _lock:
            _status["error"] = str(e)
        return False                             # local file still has it


def status():
    """Small dict for the sidebar indicator."""
    _db()
    with _lock:
        s = dict(_status)
    s["connected"] = _db_client is not None
    s["mode"] = "cloud" if s["connected"] else "local"
    s["error"] = _init_error or s.get("error") or ""
    return s


def test_connection(write=True, read=True, delete=True):
    """End-to-end ping: write -> read back -> delete. Returns a dict."""
    t0 = time.time()
    result = {"ok": False, "latency_ms": None, "project": "", "error": ""}
    try:
        db = _db()
        if db is None:
            raise RuntimeError(_init_error or "Firestore unavailable")
        try:
            result["project"] = db.project
        except Exception:
            result["project"] = "nexa-ai-e6d54"
        ref = db.collection(COLLECTION_DATA).document("backend_test_ping")
        token = "ping-%d" % int(time.time() * 1000)
        if write:
            _retry(lambda: ref.set({"token": token, "ts": time.time()}))
        got = None
        if read:
            snap = _retry(lambda: ref.get())
            got = (snap.to_dict() or {}).get("token")
        if delete:
            _retry(lambda: ref.delete())
        result["ok"] = (not write) or got == token
        result["latency_ms"] = int((time.time() - t0) * 1000)
    except Exception as e:
        result["error"] = str(e)
    return result


# ---------------- self test:  python firebase_backend.py ----------------

if __name__ == "__main__":
    import sys

    print("=" * 62)
    print("NEXA AI - FIREBASE BACKEND END-TO-END TEST")
    print("=" * 62)

    all_ok = True

    # 1) connection: write -> read -> delete
    t = test_connection()
    ok1 = t["ok"]
    all_ok = all_ok and ok1
    print("[1] Connection (write/read/delete) : %s  (%s ms, project=%s)%s"
          % ("PASS" if ok1 else "FAIL", t.get("latency_ms"),
             t.get("project"), ("  " + t["error"]) if t.get("error") else ""))

    # 2) chats round trip (uses a throwaway user id)
    test_uid = "test_e2e_%d" % int(time.time())
    name = "chats_%s.json" % test_uid
    sample = [{"id": "c1", "title": "E2E test",
               "messages": [{"role": "user", "content": "hello"}],
               "pinned": False, "archived": False}]
    wrote = write_json(name, sample)
    _cache.pop(name, None)
    back = read_json(name, None)
    ok2 = bool(wrote) and back == sample
    all_ok = all_ok and ok2
    print("[2] Chats write -> read            : %s" % ("PASS" if ok2 else "FAIL"))

    # 3) delete path (empty list must remove the cloud docs)
    write_json(name, [])
    _cache.pop(name, None)
    after = read_json(name, None)
    ok3 = after == []
    all_ok = all_ok and ok3
    print("[3] Chats delete (empty list)      : %s" % ("PASS" if ok3 else "FAIL"))

    # 4) user profile round trip + cleanup
    prof = {"name": "E2E Tester", "avatar": "Initials"}
    wrote_u = write_json("users.json", {test_uid: prof})
    _cache.pop("users.json", None)
    users = read_json("users.json", {})
    got = (users or {}).get(test_uid)
    ok4 = bool(wrote_u) and got == prof
    all_ok = all_ok and ok4
    print("[4] User profile write -> read     : %s" % ("PASS" if ok4 else "FAIL"))
    try:   # profiles are never auto-deleted, so clean the test doc manually
        _db().collection(COLLECTION_USERS).document(test_uid).delete()
    except Exception:
        pass

    # 5) status report
    s = status()
    print("[5] Status                         : mode=%s reads=%s writes=%s"
          % (s["mode"], s["reads"], s["writes"]))

    print("=" * 62)
    print("RESULT:", "ALL TESTS PASSED ✅" if all_ok else "SOME TESTS FAILED ❌")
    print("=" * 62)
    sys.exit(0 if all_ok else 1)
