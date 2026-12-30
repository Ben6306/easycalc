#!/usr/bin/env python3
"""EasyCalc 사이트 생성기 / site generator.

사용법 (프로젝트 폴더에서):  python3 _src/build.py
- _src/calc.html        : 계산기 원본 (번역 window.I18N 포함)
- _src/guides/<lang>/   : 가이드 글 (첫 줄 <!--{json}--> 메타데이터)
- _src/pages/<lang>/    : 소개·문의·개인정보처리방침
결과물은 프로젝트 폴더(이 파일의 상위 폴더)에 생성됩니다.
GitHub Pages(Jekyll)는 밑줄(_)로 시작하는 폴더를 공개하지 않습니다.
"""
import json, os, re, subprocess, sys, html as H
from datetime import date

SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get('OUT') or os.path.dirname(SRC)
SITE = 'https://easycalc.co.kr'
TODAY = os.environ.get('BUILD_DATE') or date.today().isoformat()
LANGS = ['ko', 'en', 'vi', 'zh', 'ne', 'id', 'km', 'uz', 'th', 'my']
HREFLANG = {'zh': 'zh-Hans'}
OGLOC = {'ko': 'ko_KR', 'en': 'en_US', 'vi': 'vi_VN', 'zh': 'zh_CN', 'ne': 'ne_NP', 'id': 'id_ID',
         'km': 'km_KH', 'uz': 'uz_UZ', 'th': 'th_TH', 'my': 'my_MM'}
TOOLS = ['salary', 'raise', 'severance', 'leave', 'loan', 'saving', 'invest', 'inflation', 'dutch']
TOOL_H = {'raise': 'rsH', 'invest': 'ivH', 'inflation': 'ifH', 'salary': 'salH', 'severance': 'svH', 'leave': 'lvH', 'loan': 'loanH', 'saving': 'savH', 'dutch': 'dutchH'}
TOOL_LEDE = {'raise': 'rsLede', 'invest': 'ivLede', 'inflation': 'ifLede', 'salary': 'salLede', 'severance': 'svLede', 'leave': 'lvLede', 'loan': 'loanLede', 'saving': 'savLede', 'dutch': 'dutchLede'}
TOOL_TAB = {'raise': 'tabRaise', 'invest': 'tabInvest', 'inflation': 'tabInfl', 'salary': 'tabSalary', 'severance': 'tabSev', 'leave': 'tabLeave', 'loan': 'tabLoan', 'saving': 'tabSave', 'dutch': 'tabDutch'}

# 사이트 공통 메뉴 문구 / chrome strings
CH = {
 'ko': ['가이드', '소개', '문의', '개인정보처리방침', '계산하기', '전체 가이드', 'EasyCalc 편집', '이 글은 일반적인 정보를 제공하며 세무·법률 자문이 아닙니다.', '함께 읽기', '홈'],
 'en': ['Guides', 'About', 'Contact', 'Privacy Policy', 'Open calculator', 'All guides', 'EasyCalc editors', 'This article is general information, not tax or legal advice.', 'Related', 'Home'],
 'vi': ['Hướng dẫn', 'Giới thiệu', 'Liên hệ', 'Chính sách quyền riêng tư', 'Mở máy tính', 'Tất cả hướng dẫn', '', '', '', 'Trang chủ'],
 'zh': ['指南', '关于', '联系', '隐私政策', '打开计算器', '全部指南', '', '', '', '首页'],
 'ne': ['गाइड', 'हाम्रोबारे', 'सम्पर्क', 'गोपनीयता नीति', 'क्याल्कुलेटर खोल्नुहोस्', 'सबै गाइड', '', '', '', 'गृहपृष्ठ'],
 'id': ['Panduan', 'Tentang', 'Kontak', 'Kebijakan Privasi', 'Buka kalkulator', 'Semua panduan', '', '', '', 'Beranda'],
 'km': ['មគ្គុទ្ទេសក៍', 'អំពីយើង', 'ទំនាក់ទំនង', 'គោលការណ៍ឯកជនភាព', 'បើកម៉ាស៊ីនគិតលេខ', 'មគ្គុទ្ទេសក៍ទាំងអស់', '', '', '', 'ទំព័រដើម'],
 'uz': ['Qoʻllanmalar', 'Biz haqimizda', 'Aloqa', 'Maxfiylik siyosati', 'Kalkulyatorni ochish', 'Barcha qoʻllanmalar', '', '', '', 'Bosh sahifa'],
 'th': ['คู่มือ', 'เกี่ยวกับเรา', 'ติดต่อ', 'นโยบายความเป็นส่วนตัว', 'เปิดเครื่องคิดเลข', 'คู่มือทั้งหมด', '', '', '', 'หน้าแรก'],
 'my': ['လမ်းညွှန်', 'ကျွန်ုပ်တို့အကြောင်း', 'ဆက်သွယ်ရန်', 'ကိုယ်ရေးအချက်အလက်မူဝါဒ', 'တွက်စက်ဖွင့်ရန်', 'လမ်းညွှန်အားလုံး', '', '', '', 'ပင်မစာမျက်နှာ'],
}
GUIDES, ABOUT, CONTACT, PRIVACY, OPEN, ALLG, BYLINE, DISCLAIM, RELATED, HOME = range(10)
# 홈 화면 추가(PWA) 문구: [버튼, 아이폰 안내]
PWA = {
 'ko': ['홈 화면에 앱 추가', '아이폰: 공유 버튼 → ‘홈 화면에 추가’를 누르면 앱처럼 쓸 수 있어요.'],
 'en': ['Add to home screen', 'On iPhone, tap Share, then “Add to Home Screen” to use it like an app.'],
 'vi': ['Thêm vào màn hình chính', 'Trên iPhone, chạm Chia sẻ rồi chọn “Thêm vào MH chính” để dùng như ứng dụng.'],
 'zh': ['添加到主屏幕', '在 iPhone 上，点按“分享”，再选择“添加到主屏幕”，即可像应用一样使用。'],
 'ne': ['होम स्क्रिनमा थप्नुहोस्', 'iPhone मा Share थिच्नुहोस्, अनि “Add to Home Screen” छान्नुहोस्। यो एप जस्तै चल्छ।'],
 'id': ['Tambahkan ke layar utama', 'Di iPhone, ketuk Bagikan lalu pilih “Tambah ke Layar Utama” agar bisa dipakai seperti aplikasi.'],
 'km': ['បន្ថែមទៅអេក្រង់ដើម', 'នៅលើ iPhone ចុច Share រួចជ្រើស “Add to Home Screen” ដើម្បីប្រើដូចកម្មវិធី។'],
 'uz': ['Bosh ekranga qoʻshish', 'iPhone’da Share tugmasini bosing, soʻng “Add to Home Screen”ni tanlang — ilova kabi ishlaydi.'],
 'th': ['เพิ่มไปยังหน้าจอโฮม', 'บน iPhone แตะปุ่มแชร์ แล้วเลือก “เพิ่มไปยังหน้าจอโฮม” เพื่อใช้งานเหมือนแอป'],
 'my': ['ပင်မမျက်နှာပြင်သို့ ထည့်ရန်', 'iPhone တွင် Share ကိုနှိပ်ပြီး “Add to Home Screen” ကိုရွေးပါ။ အက်ပ်ကဲ့သို့ သုံးနိုင်ပါသည်။'],
}
# 계산기 결과 아래 "관련 가이드" 제목 (ko·en 외 언어는 영어 가이드로 연결)
RELG = {'ko': '관련 가이드', 'en': 'Related guides', 'vi': 'Hướng dẫn liên quan (tiếng Anh)', 'zh': '相关指南（英文）',
        'ne': 'सम्बन्धित गाइड (अंग्रेजी)', 'id': 'Panduan terkait (bahasa Inggris)', 'km': 'មគ្គុទ្ទេសក៍ពាក់ព័ន្ធ (ភាសាអង់គ្លេស)',
        'uz': 'Tegishli qoʻllanmalar (ingliz tilida)', 'th': 'คู่มือที่เกี่ยวข้อง (ภาษาอังกฤษ)', 'my': 'ဆက်စပ်လမ်းညွှန် (အင်္ဂလိပ်ဘာသာ)'}
# 홈 첫 화면 영수증 예시 (calc.html netPay 결과. test_calc.py가 매 빌드마다 netPay와 비교하므로 요율이 바뀌면 같이 고치기)
HOME_SAMPLE = {"args": [50000000, 200000, 1, 0, 0, 100], "monthly": 4166667, "pension": 198300, "health": 142600, "care": 19820, "emp": 39660, "itax": 190620, "ltax": 19060, "ded": 610060, "net": 3556607}
# 한국어 외 언어의 예시: 2027년 최저임금 10,700원 × 월 209시간 (해마다 1월에 고치기, calc.html homeEx 문구도 같이)
HOME_SAMPLE_FW = {"args": [26835600, 0, 1, 0, 0, 100], "monthly": 2236300, "pension": 111800, "health": 80390, "care": 11170, "emp": 22360, "itax": 26910, "ltax": 2690, "ded": 255320, "net": 1980980}
WORK_TOOLS = ['salary', 'severance', 'leave', 'raise']  # 홈 첫 묶음: 일하는 사람용 계산기
THEME = '#0E6A55'
GA_ID = 'G-JQ5BBG87Z9'  # 구글 애널리틱스 측정 ID (easycalc.co.kr에서만 작동)

CONTENT_LANGS = ['ko', 'en']  # 가이드·소개 등이 있는 언어


def ch(l, i):
    v = CH[l][i]
    return v or CH['en'][i]


def base(l):
    return '/' if l == 'ko' else f'/{l}/'


def clang(l):
    """소개·가이드 등이 없는 언어는 영어판으로 연결"""
    return l if l in CONTENT_LANGS else 'en'


def esc(s):
    return H.escape(s, quote=True)


# ---------- 0. 계산 공식 자동 검산 / formula tests (실패하면 빌드 중단, 건너뛰기: SKIP_TESTS=1) ----------
if not os.environ.get('SKIP_TESTS'):
    r = subprocess.run([sys.executable, os.path.join(SRC, 'test_calc.py')])
    if r.returncode == 1:
        sys.exit('계산 검산 실패: 위 내용을 확인하세요. (빌드 중단)')
    if r.returncode == 2:
        print('node가 없어 계산 검산을 건너뜁니다.', file=sys.stderr)

# ---------- 번역 읽기 / load translations ----------
calc = open(os.path.join(SRC, 'calc.html'), encoding='utf-8').read()
cache = os.path.join(SRC, 'i18n-cache.json')
try:
    js = re.search(r'<script>\s*/\*[^*]*번역[^*]*\*/\s*(.*?)</script>', calc, re.S).group(1)
    node = ("const window={};" + js + ";process.stdout.write(JSON.stringify({I18N:window.I18N,FONT:window.I18N_FONT},"
            "(k,v)=>typeof v==='function'?undefined:v))")
    # 코드가 길어도 되도록 인자(-e) 대신 표준입력으로 전달
    data = json.loads(subprocess.run(['node', '-'], input=node, capture_output=True, text=True, check=True).stdout)
    json.dump(data, open(cache, 'w', encoding='utf-8'), ensure_ascii=False)
except Exception as e:  # node가 없으면 마지막 캐시 사용
    print('node 실행 실패, 캐시 사용:', e, file=sys.stderr)
    data = json.load(open(cache, encoding='utf-8'))
I18N, FONT = data['I18N'], data['FONT']

style_css = re.search(r'<style>(.*?)</style>', calc, re.S).group(1)
head_links = calc[:calc.index('<style>')]
head_links = re.sub(r'<title>.*?</title>\n?', '', head_links)
head_links = re.sub(r'<meta name="(description|claude:viewport-fit-sides)"[^>]*>\n?', '', head_links)
calc_body = calc[calc.index('</style>') + len('</style>'):].lstrip()

EXTRA_CSS = r"""
.pwa{margin:0 0 10px}
.pwa-btn{display:inline-flex;align-items:center;gap:8px;border:1px solid var(--line);background:transparent;color:var(--muted);border-radius:8px;padding:8px 12px;font:inherit;font-size:13px;font-weight:500;cursor:pointer;transition:color .15s ease-out,border-color .15s ease-out}
.pwa-btn:hover{color:var(--ink);border-color:var(--muted)}
.pwa-ios{margin:0;font-size:12px;color:var(--muted)}
.wrap.wide{max-width:720px}
.sitenav{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:14px}
.sitenav a{color:var(--muted);text-decoration:none;padding:2px 0}
.sitenav a:hover,.sitenav a[aria-current="page"]{color:var(--ink)}
.sitenav a[aria-current="page"]{font-weight:700}
footer .footlinks{display:flex;justify-content:center;flex-wrap:wrap;gap:6px 16px;margin-bottom:8px}
footer .footlinks a{color:var(--muted)}
main.page{display:flex;flex-direction:column;gap:18px}
.crumb{font-size:13px;color:var(--muted)}.crumb a{color:var(--muted)}
.page h1{font:700 28px/1.3 var(--f-body);margin:0;text-wrap:balance;letter-spacing:-.3px}
.byline{font-size:13px;color:var(--muted)}
.prose{display:flex;flex-direction:column;gap:14px;font-size:16px;line-height:1.75}
.prose > *{margin:0}
.prose p,.prose ul{max-width:68ch}
.prose ul{padding-left:1.2em;display:flex;flex-direction:column;gap:6px}
.prose h2{font:700 20px/1.4 var(--f-body);margin-top:14px;letter-spacing:-.2px}
.prose h3{font:700 16.5px/1.4 var(--f-body);margin-top:4px}
.prose .lede{font-size:17px}
.prose a{color:var(--accent)}
.prose a.btn{color:var(--accent-ink)}
.prose table{min-width:0;font-size:14.5px}
.prose th,.prose td{text-align:left;white-space:normal;font-family:var(--f-body);vertical-align:top}
.prose td+td{font-variant-numeric:tabular-nums}
.prose tr.strong td{font-weight:700;color:var(--ink)}
.small{font-size:13px!important;color:var(--muted)}
.cta{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;border:1px solid var(--accent);background:var(--accent-soft);border-radius:var(--r);padding:16px 18px;margin-top:8px}
.cta b{display:block;font-size:16px}.cta span{color:var(--muted);font-size:14px}
.cta .btn{text-decoration:none;display:inline-block}
.callout{border:1px solid var(--line);background:var(--surface);border-radius:var(--r);padding:16px 18px;display:flex;flex-direction:column;gap:4px}
.callout .mail{font:600 20px var(--f-num);overflow-wrap:anywhere}
.glist{display:flex;flex-direction:column;gap:0;border:1px solid var(--line);border-radius:var(--r);background:var(--surface)}
.glist a{display:flex;flex-direction:column;gap:2px;padding:14px 18px;text-decoration:none;color:var(--ink);border-bottom:1px solid var(--line)}
.glist a:last-child{border-bottom:0}
.glist a:hover b{color:var(--accent)}
.glist b{font-size:15.5px}.glist span{font-size:13.5px;color:var(--muted)}
.sec-h{font:700 18px var(--f-body);margin:6px 0 0}
.faq{gap:20px}.faq div{display:flex;flex-direction:column;gap:4px}
.faq h3{margin:0;font:600 16px/1.5 var(--f-body)}
.faq p{margin:0;color:var(--muted);font-size:15px;line-height:1.7}
/* 홈 / home: 영수증 1장만 색을 쓰고 나머지는 조용하게 */
.home{display:flex;flex-direction:column;gap:40px}
:root[lang="ko"] .home{word-break:keep-all}
.hero{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,320px);gap:32px;align-items:center;padding-top:8px}
.hero-t{display:flex;flex-direction:column;gap:12px;align-items:flex-start}
.page .hero h1{font:400 32px/1.3 var(--f-display);letter-spacing:0;margin:0;text-wrap:balance}
:root[data-lx] .page .hero h1{font:600 24px/1.45 var(--f-body)}
.hero-b{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}
.hero-t .btn{text-decoration:none;transition:background-color .15s ease-out}
.hero .receipt{padding:20px}
.langband{display:flex;flex-direction:column;gap:12px}
.langband p{margin:0;font-weight:600;font-size:16px}.langband p span{color:var(--muted);font-weight:400}
.langband div{display:flex;flex-wrap:wrap;gap:8px}
.langband a{display:inline-flex;align-items:center;min-height:44px;padding:4px 16px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--ink);text-decoration:none;font-size:16px;line-height:1.5;transition:border-color .15s ease-out}
.langband a:hover{border-color:var(--muted)}
.langband a[aria-current="page"]{border-color:var(--accent);background:var(--accent-soft);font-weight:600}
.langband a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.tools{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px}
.tool{position:relative;display:flex;flex-direction:column;gap:4px;min-width:0;padding:16px 44px 16px 20px;background:var(--surface);border:1px solid var(--line);border-radius:var(--r);color:var(--ink);text-decoration:none;transition:border-color .15s ease-out}
.tool h3{margin:0;font:600 16px/1.4 var(--f-body)}
.tool p{margin:0;color:var(--muted);font-size:14px}
.tool::after{content:'→';position:absolute;top:16px;right:20px;color:var(--muted);font-size:16px;line-height:1.4;transition:color .15s ease-out}
.tool:hover{border-color:var(--muted)}
.tool:hover::after{color:var(--accent)}
.tool:focus-visible,.home .glist a:focus-visible,.hero-t .btn:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.hsec{display:flex;flex-direction:column;gap:12px}
.home .sec-h{font-weight:600;margin:0}
.home .glist a{padding:12px 20px}
.home .glist b{font-weight:600}
@media (max-width:640px){.home{gap:32px}.hero{grid-template-columns:1fr;gap:24px;padding-top:0}.page .hero h1{font-size:28px}}
"""


def html_attrs(l, page=None):
    a = f' lang="{l}"'
    if l not in ('ko', 'en'):
        a += ' data-lx=""'
    f = FONT.get(l)
    if f:
        a += f' style="--f-lang:&quot;{f[0]}&quot;"'
    if page:
        a += f' data-page="{page}"'
    return a


def alt_links(alts):
    s = ''.join(f'<link rel="alternate" hreflang="{HREFLANG.get(l, l)}" href="{SITE}{u}">\n' for l, u in alts.items())
    if 'ko' in alts:
        s += f'<link rel="alternate" hreflang="x-default" href="{SITE}{alts["ko"]}">\n'
    return s


def head(l, title, desc, path, alts, extra=''):
    f = FONT.get(l)
    fl = f'<link id="font-{l}" rel="stylesheet" href="https://fonts.googleapis.com/css2?family={f[1]}&display=swap">\n' if f else ''
    return f'''<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{SITE}{path}">
{alt_links(alts)}<meta property="og:type" content="{'article' if extra else 'website'}">
<meta property="og:site_name" content="EasyCalc">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:locale" content="{OGLOC[l]}">
<style>:root{{padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}}body{{margin:0}}img{{max-width:100%}}[hidden]{{display:none!important}}</style>
<link rel="manifest" href="{base(l)}manifest.webmanifest">
<meta name="theme-color" content="{THEME}">
<link rel="icon" type="image/png" sizes="32x32" href="/icons/favicon-32.png">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="EasyCalc">
{ga_tag(l)}{fl}{head_links}{extra}'''


def ga_tag(l):
    # 실제 사이트 주소에서만 통계를 보냄 (내 컴퓨터 미리보기는 집계 안 됨)
    # app_mode: 홈 화면 앱으로 열었으면 'pwa', 브라우저면 'browser'
    # page_location: 공유 링크의 ?입력값이 구글로 가지 않도록 utm_ 값만 남기고 주소를 정리
    return f'''<script>(function(){{if(!/(^|\\.)easycalc\\.co\\.kr$/.test(location.hostname))return;
var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id={GA_ID}';document.head.appendChild(s);
window.dataLayer=window.dataLayer||[];window.gtag=function(){{dataLayer.push(arguments)}};gtag('js',new Date());
var m=(matchMedia('(display-mode: standalone)').matches||navigator.standalone===true)?'pwa':'browser';
var u=location.search.replace(/^\\?/,'').split('&').filter(function(x){{return /^utm_/.test(x)}}).join('&');
gtag('set','user_properties',{{app_mode:m}});gtag('config','{GA_ID}',{{app_mode:m,site_lang:'{l}',page_location:location.origin+location.pathname+(u?'?'+u:'')}});}})()</script>
'''


def nav(l, current=None, tools=True):
    items = []
    if tools:
        items += [(base(l) + t + '/', I18N[l][TOOL_TAB[t]], t) for t in TOOLS]
    c = clang(l)
    items += [(base(c) + 'guide/', ch(l, GUIDES), 'guide'), (base(c) + 'about/', ch(l, ABOUT), 'about')]
    cur = ' aria-current="page"'
    return '<nav class="sitenav">' + ''.join(
        f'<a href="{u}"{cur if k == current else ""}>{esc(t)}</a>' for u, t, k in items) + '</nav>'


def footer(l, with_data_t=False):
    c = clang(l)
    links = f'<nav class="footlinks"><a href="{base(c)}about/">{esc(ch(l, ABOUT))}</a><a href="{base(c)}contact/">{esc(ch(l, CONTACT))}</a><a href="{base(c)}privacy/">{esc(ch(l, PRIVACY))}</a></nav>'
    txt = f'<div data-t="footer"></div>' if with_data_t else f'<div>{esc(I18N[l]["footer"])}</div>'
    return f'<footer>{links}{pwa_ui(l)}{txt}<div style="margin-top:4px">© {TODAY[:4]} EasyCalc</div></footer>'


def pwa_ui(l):
    btn, ios = PWA[l]
    pre = json.dumps([base(l)] + [base(l) + t + '/' for t in TOOLS])
    return f'''<div class="pwa"><button type="button" id="pwa-install" class="pwa-btn" hidden>
<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3v12M7 10l5 5 5-5M5 21h14"/></svg>{esc(btn)}</button>
<p id="pwa-ios" class="pwa-ios" hidden>{esc(ios)}</p></div>
<script>(function(){{
var ok=/(^|\\.)easycalc\\.co\\.kr$|^localhost$|^127\\./.test(location.hostname);
if(ok&&'serviceWorker' in navigator){{addEventListener('load',function(){{navigator.serviceWorker.register('/sw.js').then(function(){{return navigator.serviceWorker.ready}}).then(function(r){{r.active&&r.active.postMessage({{precache:{pre}}})}}).catch(function(){{}})}})}}
if(matchMedia('(display-mode: standalone)').matches||navigator.standalone)return;
var b=document.getElementById('pwa-install'),ev=null;
addEventListener('beforeinstallprompt',function(e){{e.preventDefault();ev=e;b.hidden=false}});
b.onclick=function(){{if(!ev)return;ev.prompt();ev.userChoice.then(function(){{ev=null;b.hidden=true}})}};
addEventListener('appinstalled',function(){{b.hidden=true}});
if(/iphone|ipad|ipod/i.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1))document.getElementById('pwa-ios').hidden=false;
}})()</script>'''


def lang_select(l, targets):
    opts = ''.join(f'<option value="{targets[x]}" lang="{x}"{" selected" if x == l else ""}>{esc(I18N[x]["langName"])}</option>' for x in LANGS)
    return f'''<label class="langsel">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c2.5 2.6 3.8 5.6 3.8 9s-1.3 6.4-3.8 9c-2.5-2.6-3.8-5.6-3.8-9S9.5 5.6 12 3z"/></svg>
      <select aria-label="Language / 언어" onchange="location.href=this.value">{opts}</select>
    </label>'''


def page_shell(l, title, desc, path, alts, targets, main_html, current=None, extra_head=''):
    return f'''<!doctype html>
<html{html_attrs(l)}>
<head>
{head(l, title, desc, path, alts, extra_head)}<style>{style_css}{EXTRA_CSS}</style>
</head>
<body>
<div class="wrap wide">
  <header>
    <div class="brandbox"><a class="brand" href="{base(l)}">Easy<b>Calc</b></a><div class="tag">{esc(I18N[l]["tag"])}</div></div>
    {lang_select(l, targets)}
  </header>
  {nav(l, current)}
  <main class="page">
{main_html}
  </main>
  {footer(l)}
</div>
</body>
</html>
'''


def write(path, content):
    p = os.path.join(OUT, path.lstrip('/'), 'index.html') if path.endswith('/') else os.path.join(OUT, path.lstrip('/'))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(content)


SITEMAP = []  # (path, alts)


# ---------- 콘텐츠 읽기 / load guides & pages ----------
def load_dir(kind, l):
    d = os.path.join(SRC, kind, l)
    out = []
    if not os.path.isdir(d):
        return out
    for fn in sorted(os.listdir(d)):
        if not fn.endswith('.html'):
            continue
        raw = open(os.path.join(d, fn), encoding='utf-8').read()
        m = re.match(r'\s*<!--(\{.*?\})-->\s*', raw, re.S)
        meta = json.loads(m.group(1))
        meta['slug'] = fn[:-5]
        meta['body'] = raw[m.end():]
        out.append(meta)
    return sorted(out, key=lambda g: g.get('order', 99))


GUIDE = {l: load_dir('guides', l) for l in CONTENT_LANGS}
PAGES = {l: {p['slug']: p for p in load_dir('pages', l)} for l in CONTENT_LANGS}


def cta(l, tool):
    t = I18N[l]
    return (f'<div class="cta"><div><b>{esc(t[TOOL_H[tool]])}</b><span>{esc(t["tag"])}</span></div>'
            f'<a class="btn" href="{base(l)}{tool}/">{esc(ch(l, OPEN))}</a></div>')


def glist(l, guides):
    return '<div class="glist">' + ''.join(
        f'<a href="{base(l)}guide/{g["slug"]}/"><b>{esc(g["title"])}</b><span>{esc(g["desc"])}</span></a>' for g in guides) + '</div>'


REL_ALIAS = {'raise': 'salary'}  # 전용 가이드가 없는 계산기는 가까운 주제 가이드로 연결


def relguides(l, tool):
    """계산기 결과 아래 관련 가이드 (최대 3편)"""
    c = clang(l)
    tool = REL_ALIAS.get(tool, tool)
    gs = [g for g in GUIDE[c] if g.get('tool') == tool or tool in g.get('tools', [])][:3]
    return f'<section class="relg"><h2 class="sec-h">{esc(RELG[l])}</h2>{glist(c, gs)}</section>' if gs else ''


def lang_band(l, sub=''):
    """언어 선택 버튼 (한국어 홈은 맨 위, 다른 언어 홈은 맨 아래)"""
    title = esc(I18N[l]['homeLang'])
    if l == 'ko':
        title += ' <span lang="en">' + esc(I18N['en']['homeLang']) + '</span>'
    cur = ' aria-current="page"'
    links = ''
    for x in [y for y in LANGS if y != 'ko'] + ['ko']:
        h = HREFLANG.get(x, x)
        links += f'<a href="{base(x)}{sub}" lang="{h}" hreflang="{h}"{cur if x == l else ""}>{esc(I18N[x]["langName"])}</a>'
    return f'<nav class="langband" aria-label="Language"><p>{title}</p><div>{links}</div></nav>'


# ---------- 1. 계산기 페이지 / calculator pages ----------
# 검색엔진이 자바스크립트 실행 전에도 읽도록 문구·표·FAQ를 HTML에 미리 넣음 (화면에서는 calc.html의 JS가 같은 값으로 다시 채움)
FAQ = json.load(open(os.path.join(SRC, 'faq.json'), encoding='utf-8'))
RANGE = list(range(30_000_000, 100_000_001, 10_000_000))  # calc.html calcSalary의 연봉 구간과 같게 (한국어: 연봉으로 시작)
RANGE_FW = [27_000_000, 30_000_000, 33_000_000, 36_000_000, 42_000_000, 48_000_000, 54_000_000, 60_000_000]  # 그 외 언어: 시급으로 시작, 비과세 0
NUMS_FILE = os.path.join(SRC, 'faq-numbers.json')  # node 없을 때 쓰는 계산값


def js_fn(name):
    i = calc.index(f'function {name}(')
    depth = 0
    for k in range(calc.index('{', i), len(calc)):
        depth += {'{': 1, '}': -1}.get(calc[k], 0)
        if depth == 0:
            return calc[i:k + 1]


def load_numbers():
    """FAQ와 실수령액 표의 숫자를 calc.html의 실제 계산 함수로 계산 → 요율이 바뀌면 자동으로 바뀜"""
    pays = sorted(set(RANGE) | {int(x) for x in re.findall(r'\{net:(\d+)\}', json.dumps(FAQ))} | {int(x) for m in re.findall(r'\{diff:(\d+):(\d+)\}', json.dumps(FAQ)) for x in m})
    wh = re.search(r'^window\.WH_TABLE=.*$', calc, re.M).group(0)
    fl = re.search(r'^const fl10=.*$', calc, re.M).group(0)
    code = '\n'.join(['const window={};' + wh, fl] + [js_fn(n) for n in ('whBase', 'withholding', 'netPay', 'schedule', 'invCalc')]) + f"""
const R={{net:{{}},net0:{{}},loan:{{}}}};for(const p of {json.dumps(RANGE_FW)}){{const r=netPay(p,0,1,0,0,100);R.net0[p]=[r.monthly,r.ded,r.net]}}
for(const p of {json.dumps(pays)}){{const r=netPay(p,200000,1,0,0,100);R.net[p]=[r.monthly,r.ded,r.net]}}
R.netm=netPay(...{json.dumps(HOME_SAMPLE_FW['args'])}).net;
for(const m of ['annuity','principal','bullet'])R.loan[m]=schedule(300000000,4.2,360,m).ti;
R.inv=invCalc(0,500000,7,240,'m').value;process.stdout.write(JSON.stringify(R));"""
    try:
        r = json.loads(subprocess.run(['node', '-'], input=code, capture_output=True, text=True, check=True).stdout)
        json.dump(r, open(NUMS_FILE, 'w', encoding='utf-8'))
        return r
    except FileNotFoundError:
        return json.load(open(NUMS_FILE, encoding='utf-8'))


NUM = load_numbers()


def w(n):
    return f'{int(n + 0.5):,}'


def faq_text(s):
    s = re.sub(r'\{net:(\d+)\}', lambda m: w(NUM['net'][m.group(1)][2]), s)
    s = re.sub(r'\{diff:(\d+):(\d+)\}', lambda m: w(NUM['net'][m.group(2)][2] - NUM['net'][m.group(1)][2]), s)
    s = re.sub(r'\{loan:(\w+)\}', lambda m: w(NUM['loan'][m.group(1)]), s)
    s = s.replace('{netm}', w(NUM['netm'])).replace('{inv}', w(NUM['inv']))
    assert not re.search(r'[{}]', s), s
    return esc(s)


def faq_html(l, tool):
    qs = FAQ[l].get(tool)
    if not qs:
        return ''
    return f'<section class="card faq"><h2>{esc(FAQ[l]["h"])}</h2>' + ''.join(f'<div><h3>{faq_text(q)}</h3><p>{faq_text(a)}</p></div>' for q, a in qs) + '</section>\n    '


def sal_label(l, a):
    """calc.html salLabel()과 같은 표기"""
    if l in ('ko', 'zh'):
        big, small = ('억', '만') if l == 'ko' else ('亿', '万')
        n = a // 10_000
        return f'{a // 100_000_000}{big}' if a >= 100_000_000 else (f'{n:,}' if l == 'ko' else str(n)) + small
    return f'₩{a // 1_000_000}M'


def prerender(l, tool, body):
    t = I18N[l]

    def fill(s):
        s = re.sub(r'(<(\w+)\b[^>]*\bdata-t="(\w+)"[^>]*>)(</\2>)', lambda m: m.group(1) + (esc(t[m.group(3)]) if isinstance(t.get(m.group(3)), str) else '') + m.group(4), s)
        return re.sub(r'data-tp="(\w+)"', lambda m: m.group(0) + f' placeholder="{esc(t[m.group(1)])}"', s)

    # 탭 → 링크
    cur = ' aria-current="page"'
    links = ''.join(f'<a id="tab-{x}" href="{base(l)}{x}/"{cur if x == tool else ""}>{esc(t[TOOL_TAB[x]])}</a>' for x in TOOLS)
    body, n = re.subn(r'<div class="tabs" role="tablist">.*?</div>', lambda m: f'<nav class="tabs" aria-label="EasyCalc">{links}</nav>', body, count=1, flags=re.S)
    assert n == 1
    i = body.index('<section class="panel"')
    out, seen = [fill(body[:i])], set()
    for part in filter(None, re.split(r'(?=<section class="panel" id=")', body[i:])):
        k = re.match(r'<section class="panel" id="(\w+)"', part).group(1)
        seen.add(k)
        end = part.index('\n  </section>') + len('\n  </section>')
        sec, rest = part[:end], part[end:]
        tag = sec[:sec.index('>') + 1]
        sec = sec.replace(tag, f'<section class="panel" id="{k}"' + ('' if k == tool else ' hidden') + '>', 1)
        if k == tool:  # 지금 페이지의 계산기만 글자를 채움 (다른 계산기 글이 섞이지 않게)
            sec = fill(sec)
            sec = re.sub(r'<h2( data-t="' + TOOL_H[tool] + r'")>(.*?)</h2>', r'<h1\1>\2</h1>', sec, count=1)
            if tool == 'salary':
                rng, nums = (RANGE, NUM['net']) if l == 'ko' else (RANGE_FW, NUM['net0'])
                if l != 'ko':  # 한국어 외 언어는 최저임금 시급·비과세 0으로 시작
                    for a, b2 in (('data-pm="h" aria-pressed="false"', 'data-pm="h" aria-pressed="true"'), ('data-pm="y" aria-pressed="true"', 'data-pm="y" aria-pressed="false"'),
                                  ('data-pmbox="h" hidden', 'data-pmbox="h"'), ('data-pmbox="my"', 'data-pmbox="my" hidden'), ('id="s-free" inputmode="numeric" value="200,000"', 'id="s-free" inputmode="numeric" value="0"')):
                        assert sec.count(a) == 1, a
                        sec = sec.replace(a, b2)
                    assert sec.count('data-pmbox="y"') == 2
                    sec = sec.replace('data-pmbox="y"', 'data-pmbox="y" hidden')
                rows = ''.join('<tr>' + ''.join(f'<td>{v}</td>' for v in (sal_label(l, a), *(w(x) for x in nums[str(a)]), w(nums[str(a)][2] * 12))) + '</tr>' for a in rng)
                sec = sec.replace('<tbody id="s-body"></tbody>', f'<tbody id="s-body">{rows}</tbody>', 1)
            b = 'salary' if tool == 'raise' else tool
            if 'bas_' + b in t:
                sec = sec.replace('<div class="basis-b"></div>', f'<div class="basis-b"><dl><dt>{esc(t["basisRule"])}</dt><dd>{esc(t["bas_" + b])}</dd><dt>{esc(t["basisEx"])}</dt><dd>{esc(t["ex_" + b])}</dd></dl></div>', 1)
            faq = faq_html(l, tool)
            at = sec.index('<details class="card basis"') if '<details class="card basis"' in sec else sec.index(f'<!--RELGUIDES:{tool}-->')
            sec = sec[:at] + faq + sec[at:]
            assert '<h1 data-t=' in sec
        out += [sec, fill(rest)]
    assert seen == set(TOOLS)
    return ''.join(out)


for l in LANGS:
    t = I18N[l]
    for tool in TOOLS:
        path = base(l) + tool + '/'
        alts = {x: base(x) + tool + '/' for x in LANGS}
        body = calc_body.replace('<div class="brand">Easy<b>Calc</b></div>', f'<a class="brand" href="{base(l)}">Easy<b>Calc</b></a>')
        body = prerender(l, tool, body)
        body = body.replace('</header>', '</header>\n  ' + nav(l, tools=False), 1)
        body, n = re.subn(r'<footer data-t="footer">.*?</footer>', lambda m: lang_band(l, tool + '/') + '\n  ' + footer(l), body)
        assert n == 1
        body = re.sub(r'\s*<!--RELGUIDES:(\w+)-->', lambda m: ('\n    ' + relguides(l, tool)) if m.group(1) == tool else '', body)
        title = t['titles'][tool]
        page = f'''<!doctype html>
<html{html_attrs(l, tool)}>
<head>
{head(l, title, t[TOOL_LEDE[tool]], path, alts)}<style>{style_css}{EXTRA_CSS}</style>
</head>
<body>
{body}
</body>
</html>
'''
        write(path, page)
        SITEMAP.append((path, alts))

# ---------- 2. 언어별 홈 / hub per language ----------
def money(l, n):
    """calc.html의 M()과 같은 표기: ko는 3,571,587원, 그 외는 ₩3,571,587"""
    v = f'{int(n):,}'
    return v + '원' if l == 'ko' else '₩' + v


def home_sample(l):
    return HOME_SAMPLE if l == 'ko' else HOME_SAMPLE_FW


def home_receipt(l):
    """홈 첫 화면 영수증: 연봉 실수령 계산기와 같은 문구·같은 계산 결과"""
    t, s = I18N[l], home_sample(l)
    big = f'{s["net"]:,}<small>원</small>' if l == 'ko' else f'<small style="margin:0 2px 0 0">₩</small>{s["net"]:,}'
    rows = [('grossM', s['monthly'], '', '')] + [(k, s[k], '−', '') for k in ('pension', 'health', 'care', 'emp', 'itax', 'ltax')] + [('dedTotal', s['ded'], '', ' class="strong"')]
    lines = ''.join(f'<li{c}><span>{esc(t[k])}</span><span>{sign}{money(l, v)}</span></li>' for k, v, sign, c in rows)
    return f'''<div class="receipt">
<div class="rhead"><span>{esc(t["payslip"])}</span><span>{esc(t["rateTag"])}</span></div>
<div><div class="lbl">{esc(t["netEst"])}</div><div class="big">{big}</div></div>
<hr class="dash">
<ul class="lines">{lines}</ul>
<hr class="dash">
<p class="note">{esc(t["homeEx"])}</p>
</div>'''


for l in LANGS:
    t = I18N[l]
    a = home_sample(l)['args']
    amt = 'pay=' + str(a[0]) if l == 'ko' else 'pm=h&hr=10700&wk=40'
    try_url = f'{base(l)}salary/#{amt}&free={a[1]}&fam={a[2]}&kid={a[3]}&sev={a[4]}&wh={a[5]}'
    def cards(xs):
        return '<div class="tools">' + ''.join(f'<a class="tool" href="{base(l)}{x}/"><h3>{esc(t[TOOL_H[x]])}</h3><p>{esc(t[TOOL_LEDE[x]])}</p></a>' for x in xs) + '</div>'
    tools = (f'<section class="hsec"><h2 class="sec-h">{esc(t["homeWork"])}</h2>{cards(WORK_TOOLS)}</section>\n'
             f'<section class="hsec"><h2 class="sec-h">{esc(t["homeMoney"])}</h2>{cards([x for x in TOOLS if x not in WORK_TOOLS])}</section>')
    c = clang(l)
    gs = GUIDE[c]
    gsec = f'<section class="hsec"><h2 class="sec-h">{esc(ch(l, GUIDES))}</h2>{glist(c, gs)}</section>' if gs else ''
    main = f'''<div class="home">
{lang_band(l) if l == 'ko' else ''}
<section class="hero">
<div class="hero-t"><h1>{esc(t["homeH"])}</h1><p class="lede">{esc(t["homeLede"])}</p><div class="hero-b"><a class="btn" href="{base(l)}salary/#pm=h&amp;open=ot">{esc(t["homeOt"])}</a><a class="btn ghost" href="{esc(try_url)}">{esc(t["homeTry"])}</a></div></div>
{home_receipt(l)}
</section>
{tools}
{gsec}
{lang_band(l) if l != 'ko' else ''}
</div>'''
    alts = {x: base(x) for x in LANGS}
    write(base(l), page_shell(l, t['metaTitle'], t['metaDesc'], base(l), alts, alts, main))
    SITEMAP.append((base(l), alts))

# ---------- 3. 가이드 / guides ----------
for l in CONTENT_LANGS:
    gs = GUIDE[l]
    targets = {x: (base(x) + 'guide/' if x in CONTENT_LANGS else base(x)) for x in LANGS}
    alts = {x: base(x) + 'guide/' for x in CONTENT_LANGS}
    main = f'<div class="crumb"><a href="{base(l)}">{esc(ch(l, HOME))}</a> › {esc(ch(l, GUIDES))}</div><h1>{esc(ch(l, ALLG))}</h1>{glist(l, gs)}'
    write(base(l) + 'guide/', page_shell(l, f'{ch(l, ALLG)} | EasyCalc', I18N[l]['metaDesc'], base(l) + 'guide/', alts, targets, main, 'guide'))
    SITEMAP.append((base(l) + 'guide/', alts))
    for g in gs:
        path = f'{base(l)}guide/{g["slug"]}/'
        body = re.sub(r'\{\{tool:(\w+)\}\}', lambda m: cta(l, m.group(1)), g['body'])
        rel = [x for x in gs if x['slug'] != g['slug'] and x.get('tool') == g.get('tool')][:3] or [x for x in gs if x['slug'] != g['slug']][:3]
        relsec = f'<h2 class="sec-h">{esc(ch(l, RELATED))}</h2>{glist(l, rel)}' if rel else ''
        ld = json.dumps({'@context': 'https://schema.org', '@type': 'Article', 'headline': g['title'], 'description': g['desc'],
                         'datePublished': g['date'], 'dateModified': g.get('updated', g['date']), 'inLanguage': l,
                         'author': {'@type': 'Organization', 'name': 'EasyCalc'}, 'publisher': {'@type': 'Organization', 'name': 'EasyCalc'},
                         'mainEntityOfPage': SITE + path}, ensure_ascii=False)
        main = f'''<div class="crumb"><a href="{base(l)}">{esc(ch(l, HOME))}</a> › <a href="{base(l)}guide/">{esc(ch(l, GUIDES))}</a></div>
<article class="prose">
<h1>{esc(g["title"])}</h1>
<div class="byline">{esc(ch(l, BYLINE))} · <time datetime="{g.get("updated", g["date"])}">{g.get("updated", g["date"])}</time></div>
{body}
<p class="small">{esc(ch(l, DISCLAIM))}</p>
</article>
{relsec}'''
        targets = {x: (base(x) if x != l else path) for x in LANGS}
        write(path, page_shell(l, f'{g["title"]} | EasyCalc', g['desc'], path, {l: path}, targets, main, 'guide',
                               f'<script type="application/ld+json">{ld}</script>\n'))
        SITEMAP.append((path, {l: path}))

# ---------- 4. 소개·문의·개인정보 / static pages ----------
for slug in ['about', 'contact', 'privacy']:
    alts = {x: base(x) + slug + '/' for x in CONTENT_LANGS if slug in PAGES[x]}
    for l in alts:
        p = PAGES[l][slug]
        path = alts[l]
        targets = {x: alts.get(x, base(x)) for x in LANGS}
        main = f'<article class="prose"><h1>{esc(p["title"])}</h1>\n{p["body"]}</article>'
        write(path, page_shell(l, f'{p["title"]} | EasyCalc', p['desc'], path, alts, targets, main, slug if slug == 'about' else None))
        SITEMAP.append((path, alts))

# ---------- 4-1. 없는 주소 안내 / 404.html (GitHub Pages가 없는 주소에 자동으로 보여 줌. sitemap에는 넣지 않음) ----------
NF = {
 'ko': ['페이지를 찾을 수 없어요', '주소가 바뀌었거나 잘못 입력됐을 수 있어요. 아래에서 필요한 계산기를 골라 주세요.'],
 'en': ['Page not found', 'The address may have changed or been typed incorrectly. Choose a calculator below.'],
 'vi': ['Không tìm thấy trang', 'Địa chỉ có thể đã thay đổi hoặc bị nhập sai. Hãy chọn máy tính bạn cần bên dưới.'],
 'zh': ['找不到页面', '网址可能已更改或输入有误。请在下方选择需要的计算器。'],
 'ne': ['पृष्ठ फेला परेन', 'ठेगाना परिवर्तन भएको वा गलत टाइप भएको हुन सक्छ। तलबाट चाहिएको क्याल्कुलेटर छान्नुहोस्।'],
 'id': ['Halaman tidak ditemukan', 'Alamat mungkin sudah berubah atau salah ketik. Pilih kalkulator yang Anda perlukan di bawah ini.'],
 'km': ['រកមិនឃើញទំព័រ', 'អាសយដ្ឋានអាចបានផ្លាស់ប្តូរ ឬវាយបញ្ចូលខុស។ សូមជ្រើសរើសម៉ាស៊ីនគិតលេខដែលអ្នកត្រូវការខាងក្រោម។'],
 'uz': ['Sahifa topilmadi', 'Manzil oʻzgargan yoki notoʻgʻri kiritilgan boʻlishi mumkin. Quyidan kerakli kalkulyatorni tanlang.'],
 'th': ['ไม่พบหน้านี้', 'ที่อยู่อาจเปลี่ยนไปหรือพิมพ์ไม่ถูกต้อง เลือกเครื่องคิดเลขที่ต้องการด้านล่าง'],
 'my': ['စာမျက်နှာကို ရှာမတွေ့ပါ', 'လိပ်စာ ပြောင်းသွားခြင်း သို့မဟုတ် မှားရိုက်ထားခြင်း ဖြစ်နိုင်ပါသည်။ လိုအပ်သော တွက်စက်ကို အောက်တွင် ရွေးပါ။'],
}


def nf_section(l):
    links = ''.join(f'<a href="{base(l)}{x}/"><b>{esc(I18N[l][TOOL_H[x]])}</b></a>' for x in TOOLS)
    return (f'<section class="page" data-nf="{l}" lang="{HREFLANG.get(l, l)}"{"" if l == "ko" else " hidden"}><h1>{esc(NF[l][0])}</h1><p>{esc(NF[l][1])}</p>'
            f'<div><a class="btn" href="{base(l)}">{esc(ch(l, HOME))}</a></div><nav class="glist" aria-label="EasyCalc">{links}</nav></section>')


# 주소의 언어 폴더(/vi/… 등)를 보고 그 언어 안내만 보여 줌
nf_js = """<script>(function(){var l=location.pathname.split('/')[1],s=document.querySelector('[data-nf="'+l+'"]');if(!s||l==='ko')return;
document.querySelector('[data-nf="ko"]').hidden=true;s.hidden=false;document.documentElement.lang=s.lang;document.title=s.querySelector('h1').textContent+' | EasyCalc';
document.querySelector('.brand').href='/'+l+'/';var o=document.querySelector('.langsel option[lang="'+l+'"]');if(o)o.selected=true})()</script>"""
nf = page_shell('ko', f'{NF["ko"][0]} | EasyCalc', NF['ko'][1], '/404.html', {}, {x: base(x) for x in LANGS},
                ''.join(nf_section(l) for l in LANGS) + nf_js)
for a, b in ((f'<link rel="canonical" href="{SITE}/404.html">', '<meta name="robots" content="noindex">'), (nav('ko'), ''),
             ('</style>\n</head>', '[data-nf]{display:flex;flex-direction:column;gap:16px}[data-nf] h1,[data-nf] p{margin:0}[data-nf] .btn{display:inline-block;text-decoration:none}</style>\n</head>')):
    assert nf.count(a) == 1, a
    nf = nf.replace(a, b)
write('/404.html', nf)

# ---------- 5. 사이트맵 / sitemap ----------
x = ['<?xml version="1.0" encoding="UTF-8"?>',
     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for path, alts in SITEMAP:
    x.append(f'  <url><loc>{SITE}{path}</loc><lastmod>{TODAY}</lastmod>')
    if len(alts) > 1:
        x += [f'    <xhtml:link rel="alternate" hreflang="{HREFLANG.get(k, k)}" href="{SITE}{u}"/>' for k, u in alts.items()]
    x.append('  </url>')
x.append('</urlset>')
open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8').write('\n'.join(x) + '\n')
# ---------- 6. 홈 화면 앱(PWA) / manifest, service worker, icons ----------
import shutil
ST = os.path.join(SRC, 'static')
UTM = '?utm_source=homescreen&utm_medium=pwa'  # 홈 화면 앱 유입 표시
os.makedirs(os.path.join(OUT, 'icons'), exist_ok=True)
for fn in os.listdir(os.path.join(ST, 'icons')):
    shutil.copyfile(os.path.join(ST, 'icons', fn), os.path.join(OUT, 'icons', fn))
for l in LANGS:
    t = I18N[l]
    m = {
        'id': base(l), 'name': 'EasyCalc', 'short_name': 'EasyCalc', 'description': t['metaDesc'],
        'lang': HREFLANG.get(l, l), 'dir': 'ltr', 'start_url': base(l) + UTM, 'scope': '/',
        'display': 'standalone', 'background_color': '#F2F5F3', 'theme_color': THEME,
        'icons': [
            {'src': '/icons/icon-192.png', 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
            {'src': '/icons/icon-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
            {'src': '/icons/maskable-512.png', 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
        ],
        'shortcuts': [{'name': t[TOOL_TAB[x]], 'url': base(l) + x + '/' + UTM,
                       'icons': [{'src': '/icons/icon-192.png', 'sizes': '192x192'}]} for x in TOOLS],
        'categories': ['finance', 'utilities'],
    }
    write(base(l) + 'manifest.webmanifest', json.dumps(m, ensure_ascii=False, indent=1))
pre = ['/'] + ['/' + x + '/' for x in TOOLS] + ['/icons/icon-192.png', '/icons/favicon-32.png']
sw = open(os.path.join(ST, 'sw.js'), encoding='utf-8').read()
sw = sw.replace("'__VERSION__'", json.dumps(TODAY + '-' + __import__('hashlib').md5(open(os.path.join(SRC, 'calc.html'), 'rb').read()).hexdigest()[:8])).replace('__PRECACHE__', json.dumps(pre))
open(os.path.join(OUT, 'sw.js'), 'w', encoding='utf-8').write(sw)

print(f'{len(SITEMAP)} pages built into {OUT}')
