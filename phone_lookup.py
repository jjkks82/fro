#!/usr/bin/env python3
"""
Phone Lookup Tool v2.0
أداة استعلام عن أرقام الهواتف باستخدام API خارجي
"""

import requests
import json
import sys
import time
import argparse
from datetime import datetime
from colorama import init, Fore, Style

init(autoreset=True)  # تفعيل الألوان

# ─── الإعدادات ─────────────────────────────────────────
with open('config.json', 'r', encoding='utf-8') as f:
    CONFIG = json.load(f)

BASE_URL = CONFIG.get("api_url", "https://caller-uegx.vercel.app/api/v1/search")
TIMEOUT = CONFIG.get("timeout", 20)
USE_PROXY = CONFIG.get("use_proxy", False)
PROXIES = CONFIG.get("proxies", {})
USER_AGENT = CONFIG.get("user_agent",
    "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/149.0.0.0 Mobile Safari/537.36"
)

# ─── دوال مساعدة ───────────────────────────────────────

def banner():
    """طباعة الشعار"""
    print(Fore.CYAN + Style.BRIGHT + r"""
  ╔══════════════════════════════════╗
  ║     📞 Phone Lookup Tool v2.0    ║
  ║   للاستخدام الأمني المصرح به فقط  ║
  ╚══════════════════════════════════╝
    """ + Style.RESET_ALL)

def validate_phone(phone):
    """تنظيف والتحقق من صحة الرقم"""
    phone = phone.strip().replace(' ', '').replace('-', '')
    if phone.startswith('00'):
        phone = '+' + phone[2:]
    if not phone.startswith('+'):
        phone = '+' + phone
    if len(phone) < 8 or len(phone) > 16:
        return None
    return phone

def build_headers():
    """بناء الهيدرز مع User-Agent عشوائي أحياناً"""
    return {
        'User-Agent': USER_AGENT,
        'Accept-Encoding': 'gzip, deflate, br',
        'Content-Type': 'application/json',
        'Origin': BASE_URL.replace('/api/v1/search', '').rstrip('/'),
        'Referer': BASE_URL.replace('/api/v1/search', '').rstrip('/') + '/',
        'Accept-Language': 'ar-IQ,ar;q=0.9,en-US;q=0.8,en;q=0.7',
        'sec-ch-ua': '"Google Chrome";v="149", "Chromium";v="149", "Not)A;Brand";v="24"',
        'sec-ch-ua-mobile': '?1',
        'sec-ch-ua-platform': '"Android"',
    }

def lookup_phone(phone):
    """إرسال طلب البحث عن الرقم"""
    payload = {"phone": phone}
    headers = build_headers()

    try:
        response = requests.post(
            BASE_URL,
            json=payload,
            headers=headers,
            proxies=PROXIES if USE_PROXY else None,
            timeout=TIMEOUT
        )
        response.raise_for_status()
        return response.json()

    except requests.exceptions.Timeout:
        return {"error": f"⏱ السيرفر لم يستجب خلال {TIMEOUT} ثانية"}
    except requests.exceptions.HTTPError as e:
        return {"error": f"⚠️ خطأ HTTP {response.status_code}: {e}"}
    except requests.exceptions.ConnectionError:
        return {"error": "🔌 فشل الاتصال — تحقق من اتصالك بالإنترنت"}
    except requests.exceptions.RequestException as e:
        return {"error": f"❌ خطأ غير متوقع: {e}"}
    except json.JSONDecodeError:
        return {"error": "⚠️ الرد من السيرفر ليس JSON صالح"}

def display_result(phone, data):
    """عرض النتائج بشكل نظيف"""
    if "error" in data:
        print(Fore.RED + Style.BRIGHT + f"\n{data['error']}\n")
        return

    print(Fore.GREEN + Style.BRIGHT + "\n" + "═" * 50)
    print(Fore.YELLOW + Style.BRIGHT + f"  📞 نتائج البحث عن: {phone}")
    print(Fore.GREEN + Style.BRIGHT + "═" * 50 + Style.RESET_ALL)

    # محاولة استخراج الحقول المختلفة — عدّل اسماء الحقول حسب API الفعلي
    fields = {
        "👤 الاسم": data.get("name") or data.get("fullName") or data.get("displayName", "غير متوفر"),
        "📍 الدولة": data.get("country") or data.get("region") or "غير متوفر",
        "🏙️ المدينة": data.get("city") or data.get("area") or "غير متوفر",
        "📡 الشبكة": data.get("carrier") or data.get("network") or "غير معروف",
        "🏢 الشركة": data.get("company") or "غير متوفر",
        "📧 البريد": data.get("email") or "غير متوفر",
        "🔗 حساب تويتر": data.get("twitter") or "غير متوفر",
        "📱 نوع الرقم": data.get("type") or data.get("lineType", "غير معروف"),
    }

    for label, value in fields.items():
        color = Fore.CYAN if value != "غير متوفر" and value != "غير معروف" else Fore.WHITE
        print(f"  {label}: {color}{value}{Style.RESET_ALL}")

    # طباعة JSON كامل للخبراء
    print(Fore.MAGENTA + Style.BRIGHT + "\n📦 البيانات الخام:")
    print(json.dumps(data, indent=2, ensure_ascii=False))

    print(Fore.GREEN + "═" * 50 + "\n")

def main():
    parser = argparse.ArgumentParser(
        description="Phone Lookup Tool — البحث عن معلومات رقم الهاتف",
        epilog="مثال: python phone_lookup.py +9647XXXXXXXX"
    )
    parser.add_argument(
        "phone", nargs="?", help="رقم الهاتف (مثال: +964712345678)"
    )
    parser.add_argument(
        "-o", "--output", help="حفظ النتائج لملف JSON"
    )
    parser.add_argument(
        "-b", "--batch", help="ملف نصي يحتوي على أرقام (رقم واحد بكل سطر)"
    )
    parser.add_argument(
        "-d", "--delay", type=int, default=2,
        help="التأخير بين الطلبات بالثواني (لـ batch mode)"
    )
    args = parser.parse_args()

    banner()

    # ─── وضع الملف (Batch Mode) ───
    if args.batch:
        try:
            with open(args.batch, 'r', encoding='utf-8') as f:
                phones = [line.strip() for line in f if line.strip()]
        except FileNotFoundError:
            print(Fore.RED + f"❌ الملف {args.batch} غير موجود")
            sys.exit(1)

        print(Fore.YELLOW + f"🔍 جاري البحث عن {len(phones)} رقم...\n")
        results = []

        for i, raw_phone in enumerate(phones, 1):
            phone = validate_phone(raw_phone)
            if not phone:
                print(Fore.RED + f"[{i}/{len(phones)}] ❌ رقم غير صالح: {raw_phone}")
                continue

            print(Fore.CYAN + f"[{i}/{len(phones)}] 📞 {phone}...")
            data = lookup_phone(phone)
            display_result(phone, data)
            results.append({"phone": phone, "data": data})

            if i < len(phones):
                time.sleep(args.delay)

        # حفظ كل النتائج
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            print(Fore.GREEN + f"💾 حفظت كل النتائج في {args.output}")

    # ─── وضع رقم مباشر ───
    elif args.phone:
        phone = validate_phone(args.phone)
        if not phone:
            print(Fore.RED + "❌ رقم غير صالح. استخدم الصيغة: +964XXXXXXXX")
            sys.exit(1)

        data = lookup_phone(phone)
        display_result(phone, data)

        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            print(Fore.GREEN + f"💾 حفظت النتيجة في {args.output}")

    # ─── وضع تفاعلي ───
    else:
        print(Fore.YELLOW + "🔄 وضع تفاعلي — اكتب 'exit' للخروج\n")
        while True:
            raw = input(Fore.WHITE + "📞 الرقم: " + Style.RESET_ALL)
            if raw.lower() in ('exit', 'quit', 'q', 'خروج'):
                print(Fore.CYAN + "👋 مع السلامة!")
                break

            phone = validate_phone(raw)
            if not phone:
                print(Fore.RED + "❌ رقم غير صالح. مثال: +964712345678\n")
                continue

            data = lookup_phone(phone)
            display_result(phone, data)

if __name__ == "__main__":
    main()
