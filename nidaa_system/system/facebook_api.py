import os
import threading
import time
import requests
from datetime import datetime

class FacebookAuthError(RuntimeError):
    """خطأ انتهاء صلاحية توكن فيسبوك أو عدم صلاحيته"""

_FB_STATUS_LOCK = threading.Lock()
_FB_SYNC_STATUS = {
    "ok": True,
    "error": None,
    "code": None,
    "checked_at": None,
}

def set_fb_sync_status(ok, error=None, code=None):
    with _FB_STATUS_LOCK:
        _FB_SYNC_STATUS["ok"] = bool(ok)
        _FB_SYNC_STATUS["error"] = error
        _FB_SYNC_STATUS["code"] = code
        _FB_SYNC_STATUS["checked_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def get_fb_sync_status():
    with _FB_STATUS_LOCK:
        return dict(_FB_SYNC_STATUS)

def _safe_log(msg):
    """سجل آمن بدون طباعة التوكن"""
    print(f"[FACEBOOK_API] {msg}", flush=True)

def get_facebook_config():
    return {
        "access_token": os.getenv("FB_ACCESS_TOKEN"),
        "page_id": os.getenv("FB_PAGE_ID", "me"),
        "api_version": os.getenv("FB_API_VERSION", "v27.0")
    }

def _get_page_numeric_id(api_version, access_token):
    """جلب المعرّف الرقمي للصفحة لتجاهل رسائل الرد الصادرة من الصفحة نفسها"""
    try:
        r = requests.get(
            f"https://graph.facebook.com/{api_version}/me",
            params={"fields": "id", "access_token": access_token},
            timeout=10
        )
        if r.status_code == 200:
            return r.json().get("id")
    except Exception:
        pass
    return None

def fetch_facebook_posts(page_id=None, access_token=None, limit=20, retries=3):
    """
    جلب المنشورات + التعليقات + رسائل الماسنجر وإرجاعها بصيغة موحدة لـ intake.py
    """
    config = get_facebook_config()
    page_id = page_id or config["page_id"] or "me"
    access_token = access_token or config["access_token"]
    api_version = config["api_version"] or "v27.0"

    if not access_token:
        msg = "رمز الوصول لفيسبوك (Access Token) غير متوفر حالياً."
        set_fb_sync_status(False, msg, "MISSING_TOKEN")
        raise ValueError(msg)

    items = []
    numeric_page_id = _get_page_numeric_id(api_version, access_token)

    # 1) جلب المنشورات والتعليقات المرتبطة بها
    posts_url = f"https://graph.facebook.com/{api_version}/{page_id}/posts"
    posts_params = {
        "fields": "id,message,created_time,permalink_url,comments.limit(50){id,message,created_time,permalink_url}",
        "access_token": access_token,
        "limit": limit
    }

    last_error = None
    posts_fetched = False
    for attempt in range(1, retries + 1):
        try:
            response = requests.get(posts_url, params=posts_params, timeout=20)
            data = response.json()

            if response.status_code != 200:
                err_obj = data.get("error", {}) if isinstance(data, dict) else {}
                err_msg = err_obj.get("message", "")
                err_code = err_obj.get("code")
                _safe_log(f"posts_fetch_failed attempt {attempt}/{retries} status={response.status_code} code={err_code} detail={err_msg[:60]}")
                if err_code == 190 or response.status_code in (401, 403):
                    auth_msg = "انتهت صلاحية رمز الوصول لفيسبوك (Access Token) أو تم إلغاؤه، يرجى تجديده."
                    set_fb_sync_status(False, auth_msg, "TOKEN_EXPIRED")
                    raise FacebookAuthError(auth_msg)
                if response.status_code == 400:
                    bad_msg = f"تعذر جلب المنشورات من Facebook (status=400). تحقق من الصلاحيات أو معرف الصفحة."
                    set_fb_sync_status(False, bad_msg, "HTTP_400")
                    raise RuntimeError(bad_msg)
                raise RuntimeError(f"status={response.status_code}")

            for p in data.get("data", []):
                msg = (p.get("message") or "").strip()
                p_url = (p.get("permalink_url") or "").strip() or None
                if msg:
                    items.append({
                        "id": p.get("id"),
                        "message": msg,
                        "permalink_url": p_url,
                        "created_time": p.get("created_time"),
                        "source": "facebook_post",
                        "content": msg,
                        "post_url": p_url,
                        "published_at": p.get("created_time"),
                    })

                comments = p.get("comments", {}).get("data", [])
                for c in comments:
                    c_msg = (c.get("message") or "").strip()
                    c_url = (c.get("permalink_url") or "").strip() or (f"https://www.facebook.com/{c.get('id')}" if c.get("id") else p_url)
                    if c_msg:
                        items.append({
                            "id": c.get("id"),
                            "message": c_msg,
                            "permalink_url": c_url,
                            "created_time": c.get("created_time"),
                            "source": "facebook_comment",
                            "content": c_msg,
                            "post_url": c_url,
                            "published_at": c.get("created_time"),
                        })

            posts_fetched = True
            break
        except FacebookAuthError:
            raise
        except requests.RequestException as e:
            last_error = e
            _safe_log(f"connection_retry {attempt}/{retries} error={type(e).__name__}")
            if attempt < retries:
                time.sleep(2 * attempt)
        except RuntimeError as e:
            if "status=400" in str(e) or "status=401" in str(e) or "status=403" in str(e):
                raise
            last_error = e
            if attempt < retries:
                time.sleep(2 * attempt)

    if not posts_fetched:
        err_str = f"تعذر الاتصال بخدمة Facebook بعد {retries} محاولات."
        set_fb_sync_status(False, err_str, "CONNECTION_ERROR")
        raise RuntimeError(err_str) from last_error

    # 2) جلب رسائل الماسنجر الواردة للصفحة
    try:
        conv_url = f"https://graph.facebook.com/{api_version}/{page_id}/conversations"
        conv_params = {
            "fields": "id,messages.limit(10){id,message,created_time,from}",
            "access_token": access_token,
            "limit": 15
        }
        conv_res = requests.get(conv_url, params=conv_params, timeout=15)
        if conv_res.status_code == 200:
            for conv in conv_res.json().get("data", []):
                for m in conv.get("messages", {}).get("data", []):
                    sender_id = (m.get("from") or {}).get("id")
                    if numeric_page_id and sender_id == numeric_page_id:
                        continue
                    m_text = (m.get("message") or "").strip()
                    m_id = m.get("id")
                    if m_text:
                        items.append({
                            "id": m_id,
                            "message": m_text,
                            "permalink_url": f"fb_msg://{m_id}" if m_id else None,
                            "created_time": m.get("created_time"),
                            "source": "facebook_message",
                            "content": m_text,
                            "post_url": f"fb_msg://{m_id}" if m_id else None,
                            "published_at": m.get("created_time"),
                        })
        else:
            conv_err = conv_res.json().get("error", {}) if conv_res.headers.get("content-type", "").startswith("application/json") else {}
            if conv_err.get("code") == 190 or conv_res.status_code in (401, 403):
                auth_msg = "انتهت صلاحية رمز الوصول لفيسبوك (Access Token) لرسائل الماسنجر، يرجى تجديده."
                set_fb_sync_status(False, auth_msg, "TOKEN_EXPIRED")
                raise FacebookAuthError(auth_msg)
            _safe_log(f"messages_status={conv_res.status_code}")
    except FacebookAuthError:
        raise
    except Exception as e:
        _safe_log(f"messages_fetch_skipped error={type(e).__name__}")

    set_fb_sync_status(True)
    return items