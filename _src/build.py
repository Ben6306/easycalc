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


def home_presets(l):
    """홈 명세서 빠른 예시 3개: (netPay 인자, 설명 문구 i18n 키). 기본 선택은 ko=연봉 5천, 그 외=최저임금"""
    if l == 'ko':
        return [([26835600, 0, 1, 0, 0, 100], 'homeExMin'), ([30000000, 200000, 1, 0, 0, 100], 'homeEx30'), (HOME_SAMPLE['args'], 'homeEx')]
    return [(HOME_SAMPLE_FW['args'], 'homeEx'), ([30000000, 0, 1, 0, 0, 100], 'homeEx30'), ([50000000, 0, 1, 0, 0, 100], 'homeEx50')]


PRESET_ARGS = []
for _l in LANGS:
    for _a, _k in home_presets(_l):
        if _a not in PRESET_ARGS:
            PRESET_ARGS.append(_a)
WORK_TOOLS = ['salary', 'severance', 'leave', 'raise']  # 홈 첫 묶음: 일하는 사람용 계산기
THEME = '#0E6A55'
GA_ID = 'G-JQ5BBG87Z9'  # 구글 애널리틱스 측정 ID (easycalc.co.kr에서만 작동)

CONTENT_LANGS = ['ko', 'en']  # 따로 쓴 가이드 글(guides/ko, guides/en)이 있는 언어. 외국인 근로자용 3편은 guides/worker에서 10개 언어로 만듦


# 외국인 근로자용 가이드 원고: _src/guides/worker/<언어>.txt ("키|문장" 한 줄씩, 표 칸은 ::로 구분, 금액은 {m:이름})
WG = {l: dict(x.split('|', 1) for x in open(os.path.join(SRC, 'guides', 'worker', l + '.txt'), encoding='utf-8').read().splitlines() if x) for l in LANGS}
for _l in LANGS:  # 가이드 공통 문구(편집·안내·함께 읽기)도 같은 파일에서
    CH[_l][6], CH[_l][7], CH[_l][8] = WG[_l]['by'], WG[_l]['dis'], WG[_l]['rel']


def ch(l, i):
    v = CH[l][i]
    return v or CH['en'][i]


def base(l):
    return '/' if l == 'ko' else f'/{l}/'


def clang(l):
    """그 계산기에 맞는 가이드가 자기 언어에 없으면 영어 가이드로 연결"""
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
calc_body = re.sub(r'<header>.*?</header>\s*', '', calc_body, count=1, flags=re.S)  # 계산기 페이지는 build.py가 만든 공통 헤더를 쓴다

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
.nw{white-space:nowrap}
.prose h1{word-break:keep-all;overflow-wrap:break-word}
@media (max-width:480px){.prose th,.prose td{padding-left:7px;padding-right:7px}.prose table{font-size:13.5px}}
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
.hero-r{display:flex;flex-direction:column;gap:8px;min-width:0}
.hero-badge{display:inline-flex;align-items:center;gap:6px;font-size:12.5px;font-weight:600;line-height:1.4;color:var(--accent);background:var(--accent-soft);border-radius:999px;padding:4px 11px}
.hero-badge::before{content:"";width:6px;height:6px;border-radius:50%;background:var(--accent);flex:0 0 auto}
.presets{display:flex;flex-wrap:wrap;gap:6px}
.preset{font:500 12px/1.3 var(--f-body);border:1px solid var(--line);background:var(--surface);color:var(--ink);border-radius:999px;padding:5px 10px;cursor:pointer;transition:border-color .15s ease-out,background-color .15s ease-out}
.preset:hover{border-color:var(--muted)}
.preset[aria-pressed="true"]{border-color:var(--accent);background:var(--accent-soft);font-weight:600}
.hero .receipt{padding:20px}
/* 상단 1줄 헤더 (홈·계산기·가이드 공통) */
.topbar{display:block;padding:14px 0 10px}
.topbar-in{max-width:960px;margin:0 auto;display:flex;align-items:center;gap:10px 14px}
.topbar .brand{font-size:28px;flex:0 0 auto}
.snav{display:flex;align-items:center;justify-content:center;gap:2px;flex:1 1 auto;min-width:0}
.snav>a,.ndrop-b{display:inline-flex;align-items:center;gap:4px;padding:8px 11px;border-radius:8px;color:var(--ink);text-decoration:none;font:500 14.5px/1.25 var(--f-body);white-space:nowrap;background:none;border:0;cursor:pointer;transition:background-color .15s ease-out,color .15s ease-out}
.snav>a:hover,.ndrop-b:hover{background:var(--accent-soft)}
.snav>a[aria-current="page"],.snav .ndrop-list a[aria-current="page"],.ndrop.on .ndrop-b{color:var(--accent);font-weight:700}
.ndrop{position:relative}
.ndrop .car{font-size:11px;color:var(--muted);line-height:1}
.ndrop-list{display:none;position:absolute;top:100%;right:0;z-index:40;min-width:172px;padding:6px;flex-direction:column;gap:2px;background:var(--surface);border:1px solid var(--line);border-radius:12px;box-shadow:0 10px 28px rgba(15,32,27,.12)}
.ndrop-list a{display:block;padding:9px 12px;border-radius:8px;color:var(--ink);text-decoration:none;font-size:14.5px;line-height:1.3;white-space:nowrap}
.ndrop-list a:hover,.ndrop-list a:focus-visible{background:var(--accent-soft)}
.ndrop:hover .ndrop-list,.ndrop:focus-within .ndrop-list,.ndrop.open .ndrop-list{display:flex}
.topbar .langsel{flex:0 0 auto;margin-left:auto}
.navbtn{display:none;align-items:center;justify-content:center;width:40px;height:40px;border:1px solid var(--line);border-radius:10px;background:var(--surface);color:var(--ink);cursor:pointer}
.snav>a:focus-visible,.ndrop-b:focus-visible,.navbtn:focus-visible,.preset:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
@media (max-width:1023px){
.topbar{padding:10px 0 6px}
.topbar-in{flex-wrap:wrap;gap:8px}
.topbar .brand{font-size:26px;flex:1 1 auto}
.topbar .langsel{order:4;margin-left:0}
.topbar .langsel select{max-width:min(11em,calc(100vw - 240px))} /* 좁은 휴대폰에서도 로고·언어·메뉴 버튼이 한 줄에 */
.navbtn{display:inline-flex;order:5}
.snav{display:none;order:10;flex:1 0 100%;flex-direction:column;align-items:stretch;justify-content:flex-start;gap:2px;padding:6px;background:var(--surface);border:1px solid var(--line);border-radius:12px;box-shadow:0 10px 28px rgba(15,32,27,.10)}
.topbar.open .snav{display:flex}
.snav>a,.ndrop-b{display:flex;width:100%;padding:12px;font-size:15.5px;text-align:left;border-radius:8px}
.ndrop-b{justify-content:space-between}
.ndrop{position:static}
.ndrop .car{display:none}
.ndrop-list{display:flex;position:static;min-width:0;border:0;box-shadow:none;background:none;padding:0 0 4px 12px;margin:0 0 2px 12px;border-left:2px solid var(--line);border-radius:0}
.ndrop-list a{padding:10px 12px;font-size:15px;white-space:normal}
}
/* 언어 버튼: 1줄 컴팩트 칩 */
.langband{display:flex;flex-direction:column;gap:6px}
.langband p{margin:0;font-weight:600;font-size:13.5px;line-height:1.4}.langband p span{color:var(--muted);font-weight:400}
.langband div{display:flex;flex-wrap:wrap;gap:4px}
.langband a{display:inline-flex;align-items:center;min-height:30px;padding:2px 7px;border:1px solid var(--line);border-radius:999px;background:var(--surface);color:var(--ink);text-decoration:none;font-size:12.5px;line-height:1.5;white-space:nowrap;transition:border-color .15s ease-out}
.langband a:hover{border-color:var(--muted)}
.langband a[aria-current="page"]{border-color:var(--accent);background:var(--accent-soft);font-weight:600}
.langband a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
/* 브라우저 언어와 페이지 언어가 다를 때 조용히 제안하는 배너 */
.langtip{display:flex;align-items:center;justify-content:center;gap:8px;padding:6px 12px;background:var(--accent-soft);border-bottom:1px solid var(--line);font-size:13.5px}
.langtip a{color:var(--ink);text-decoration:none;font-weight:600}.langtip a:hover{text-decoration:underline}
.langtip button{border:0;background:none;color:var(--muted);font-size:18px;line-height:1;cursor:pointer;padding:2px 6px;border-radius:6px}
.langtip button:hover{color:var(--ink)}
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
@media (max-width:640px){.home{gap:32px}.hero{grid-template-columns:1fr;gap:24px;padding-top:0}.page .hero h1{font-size:28px}.langband div{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;-webkit-overflow-scrolling:touch;padding-bottom:2px}.langband div::-webkit-scrollbar{display:none}}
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
    if 'ko' in alts or len(alts) > 1:
        s += f'<link rel="alternate" hreflang="x-default" href="{SITE}{alts.get("ko") or alts["en"]}">\n'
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


NAV_FIN = ['raise', 'loan', 'saving', 'invest', 'inflation', 'dutch']  # 헤더 '금융 계산기' 드롭다운 안의 계산기


def site_header(l, targets, current=None):
    """상단 1줄 헤더: 로고 · 핵심 메뉴(+금융 계산기 드롭다운) · 언어 선택 (홈·계산기·가이드 공통)"""
    cur = ' aria-current="page"'

    def link(tool, text):
        return f'<a href="{base(l)}{tool}/"{cur if tool == current else ""}>{esc(text)}</a>'

    fin = ''.join(link(x, I18N[l][TOOL_TAB[x]]) for x in NAV_FIN)
    return f'''<header class="topbar">
  <div class="topbar-in">
    <a class="brand" href="{base(l)}">Easy<b>Calc</b></a>
    <button type="button" class="navbtn" aria-expanded="false" aria-controls="snav" aria-label="{esc(I18N[l]["navMenu"])}"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
    <nav class="snav" id="snav" aria-label="{esc(I18N[l]["navMenu"])}">
      {link("salary", I18N[l]["navSalary"])}
      {link("severance", I18N[l]["navSev"])}
      {link("leave", I18N[l]["navLeave"])}
      <div class="ndrop{" on" if current in NAV_FIN else ""}">
        <button type="button" class="ndrop-b" aria-controls="finlist" aria-haspopup="true">{esc(I18N[l]["navFin"])} <span class="car" aria-hidden="true">▾</span></button>
        <div class="ndrop-list" id="finlist">{fin}</div>
      </div>
      {f'''<a href="/yearend/"{cur if current == "yearend" else ""}>연말정산</a>
      ''' if l == "ko" else ""}<a href="{base(l)}guide/"{cur if current == "guide" else ""}>{esc(ch(l, GUIDES))}</a>
    </nav>
    {lang_select(l, targets)}
  </div>
</header>'''


SITE_JS = '''<script>(function(){
var h=document.querySelector('.topbar');if(!h)return;var b=h.querySelector('.navbtn'),d=h.querySelector('.ndrop'),db=d&&d.querySelector('.ndrop-b');
function setNav(o){h.classList.toggle('open',o);b.setAttribute('aria-expanded',o?'true':'false')}
b.onclick=function(){setNav(!h.classList.contains('open'))};
if(db)db.onclick=function(e){e.preventDefault();var o=d.classList.toggle('open');db.setAttribute('aria-expanded',o?'true':'false')};
document.addEventListener('click',function(e){if(!h.contains(e.target)){setNav(false);if(d)d.classList.remove('open')}});
document.addEventListener('keydown',function(e){if(e.key==='Escape'){setNav(false);if(d)d.classList.remove('open')}});
/* 브라우저 언어가 페이지 언어와 다르면 조용히 전환을 제안 (닫으면 기억) */
var S=__DATA__,M={ko:'ko',en:'en',vi:'vi',zh:'zh',ne:'ne',id:'id',in:'id',km:'km',uz:'uz',th:'th',my:'my'};
var ls=navigator.languages&&navigator.languages.length?navigator.languages:[navigator.language||''],want='';
for(var i=0;i<ls.length;i++){var p=String(ls[i]||'').toLowerCase().split('-')[0];if(M[p]){if(M[p]!==S.cur)want=M[p];break}}
if(!want||!S.to[want])return;
var K='ech-lang-hint';try{if(localStorage.getItem(K)===want)return}catch(e){}
var tip=document.createElement('div');tip.className='langtip';tip.setAttribute('role','region');
var a=document.createElement('a');a.href=S.to[want]+(location.hash||'');a.textContent='🌐 '+S.view[want];a.lang=want;
a.onclick=function(){try{localStorage.setItem(K,want)}catch(e){}};
var x=document.createElement('button');x.type='button';x.textContent='×';x.setAttribute('aria-label','×');
x.onclick=function(){try{localStorage.setItem(K,want)}catch(e){}tip.remove()};
tip.appendChild(a);tip.appendChild(x);document.body.insertBefore(tip,document.body.firstChild);
})();</script>'''


def site_js(l, targets):
    hint = {x: I18N[x]['langView'] for x in LANGS if x != l and targets.get(x)}
    data = json.dumps({'cur': l, 'to': {x: targets[x] for x in hint}, 'view': hint}, ensure_ascii=False)
    return SITE_JS.replace('__DATA__', data.replace('</', '<\\/'))


def footer(l, with_data_t=False):
    links = f'<nav class="footlinks"><a href="{base(l)}about/">{esc(ch(l, ABOUT))}</a><a href="{base(l)}contact/">{esc(ch(l, CONTACT))}</a><a href="{base(l)}privacy/">{esc(ch(l, PRIVACY))}</a></nav>'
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
      <select id="langSel" aria-label="Language / 언어" onchange="location.href=this.value">{opts}</select>
    </label>'''


def page_shell(l, title, desc, path, alts, targets, main_html, current=None, extra_head=''):
    return f'''<!doctype html>
<html{html_attrs(l)}>
<head>
{head(l, title, desc, path, alts, extra_head)}<style>{style_css}{EXTRA_CSS}</style>
</head>
<body>
{site_header(l, targets, current)}
<div class="wrap wide">
  <main class="page">
{main_html}
  </main>
  {footer(l)}
</div>
{site_js(l, targets)}
</body>
</html>
'''


def write(path, content):
    p = os.path.join(OUT, path.lstrip('/'), 'index.html') if path.endswith('/') else os.path.join(OUT, path.lstrip('/'))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w', encoding='utf-8').write(content)


SITEMAP = []  # (path, alts)

# ---------- 연말정산 계산기 원본 (한국어 전용, _src/yearend.html) ----------
_ye = open(os.path.join(SRC, 'yearend.html'), encoding='utf-8').read()
YE_META = json.loads(re.match(r'<!--(\{.*?\})-->', _ye).group(1))
YE_BODY = re.sub(r'^(<!--.*?-->\s*){2}', '', _ye, count=1, flags=re.S)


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


GUIDE = {l: load_dir('guides', l) for l in LANGS}
PAGES = {l: {p['slug']: p for p in load_dir('pages', l)} for l in LANGS}


def cta(l, tool, frag=''):
    t = I18N[l]
    if tool == 'yearend':
        return (f'<div class="cta"><div><b>{esc(YE_META["h1"])}</b><span>예상 환급액을 바로 확인하세요</span></div>'
                f'<a class="btn" href="/yearend/">{esc(ch(l, OPEN))}</a></div>')
    return (f'<div class="cta"><div><b>{esc(t[TOOL_H[tool]])}</b><span>{esc(t["tag"])}</span></div>'
            f'<a class="btn" href="{base(l)}{tool}/{esc(frag)}">{esc(ch(l, OPEN))}</a></div>')


def glist(l, guides):
    return '<div class="glist">' + ''.join(
        f'<a href="{base(l)}guide/{g["slug"]}/"><b>{esc(g["title"])}</b><span>{esc(g["desc"])}</span></a>' for g in guides) + '</div>'


REL_ALIAS = {'raise': 'salary'}  # 전용 가이드가 없는 계산기는 가까운 주제 가이드로 연결


# 계산 결과 바로 밑에 넣는 운영자 블로그 글 (한국어 페이지만). 주제가 맞는 글이 있는 계산기에만 넣기: (글 번호, 제목, 설명)
BLOG = {
    'salary': [(43, '2027 최저임금 10,700원, 실수령액은 198만 원', '잔업 40시간이면 252만 원, 2026년과 비교'),
               (27, '월급 400만 원이면 매달 1만 1천 원 더 빠져요', '2027년 국민연금·장기요양 인상으로 달라지는 1월 월급')],
    'invest': [(2, '최근에 가입한 연금저축펀드에 대해서', '소득공제와 세액공제의 차이, 직접 가입한 이야기')],
    'saving': [(33, '2027년 신설 생산적금융 ISA, 기존 ISA 깨야 할까', '이자·배당 비과세 조건과 세금 차이 비교')],
    'yearend': [(4, '연말정산 체크리스트 (2026년 귀속)', '빠뜨리기 쉬운 공제 항목 정리'),
                (5, '연금저축·IRP 세액공제, 최대 148만 5천 원', '납입 한도와 돌려받는 금액'),
                (6, '고향사랑기부제: 20만 원 기부하면 14.4만 원 돌려받는 이유', '세액공제 계산과 답례품')],
}


def blog_links(tool):
    return ('<section class="relg" style="word-break:keep-all"><h2 class="sec-h">운영자 블로그에서 더 보기</h2><div class="glist">' + ''.join(
        f'<a href="https://freeben6306.tistory.com/{n}?utm_source=easycalc&amp;utm_medium={tool}"><b>{esc(a)}</b><span>{esc(b)}</span></a>' for n, a, b in BLOG[tool]) + '</div></section>')


def relguides(l, tool):
    """계산기 결과 아래 관련 가이드 (최대 3편)"""
    tool = REL_ALIAS.get(tool, tool)
    for c, title in ((l, WG[l]['relg']), (clang(l), RELG[l])):  # 자기 언어 먼저, 없으면 영어 가이드("(영어)" 표시)
        gs = [g for g in GUIDE[c] if g.get('tool') == tool or tool in g.get('tools', [])][:3]
        if gs:
            return f'<section class="relg"><h2 class="sec-h">{esc(title)}</h2>{glist(c, gs)}</section>'
    return ''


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
    code = '\n'.join(['const window={};' + wh, fl] + [js_fn(n) for n in ('whBase', 'withholding', 'netPay', 'schedule', 'invCalc', 'monthHours', 'otPay', 'severance')]
                     + [re.search(rf'^const {n}=.*$', calc, re.M).group(0) for n in ('pad', 'D', 'addM', 'fullMonths', 'MIN_WAGE')]) + f"""
const R={{net:{{}},net0:{{}},loan:{{}}}};for(const p of {json.dumps(RANGE_FW)}){{const r=netPay(p,0,1,0,0,100);R.net0[p]=[r.monthly,r.ded,r.net]}}
for(const p of {json.dumps(pays)}){{const r=netPay(p,200000,1,0,0,100);R.net[p]=[r.monthly,r.ded,r.net]}}
R.netm=netPay(...{json.dumps(HOME_SAMPLE_FW['args'])}).net;
for(const m of ['annuity','principal','bullet'])R.loan[m]=schedule(300000000,4.2,360,m).ti;
R.inv=invCalc(0,500000,7,240,'m').value;
R.presets={json.dumps(PRESET_ARGS)}.map(a=>{{const r=netPay(...a);return {{monthly:Math.round(r.monthly),pension:r.pension,health:r.health,care:r.care,emp:r.emp,itax:r.itax,ltax:r.ltax,ded:r.ded,net:Math.round(r.net)}}}});
const W=MIN_WAGE,B=W*monthHours(40).hours,x=otPay(W,20,5,8,0,true),y=otPay(W,20,5,8,0,false),S=x.ot+x.nt+x.hd,sv=severance(D('2024-01-02'),D('2026-12-31'),3000000,0,0);
if(sv.days!==1095||sv.pDays!==92)throw Error('severance example');
R.guide={{mw:W,meal:200000,x15:W*1.5,x05:W*.5,x2:W*2,base:B,ot:x.ot,nt:x.nt,hd:x.hd,gross:B+S,net:netPay((B+S)*12,0,1,0,0,100).net,small:y.ot+y.nt+y.hd,svpay:3000000,svavg:sv.avg,sv:sv.amount,day:W*8,day5:W*40}};
process.stdout.write(JSON.stringify(R));"""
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


# ---------- 외국인 근로자용 가이드 3편 (10개 언어, 한국어는 2편) ----------
WG_RATES = {'pension': '5%', 'health': '3.595%', 'care': '13.90%', 'emp': '1%', 'ltax': '10%'}  # 근로자 부담 요율, 매년 1월 고치기
assert all(v in calc for v in WG_RATES.values())
WG_DATE = '2026-12-31'  # 내용을 고치면 날짜도 바꾸기


def worker_guides(l):
    g, t, ko = WG[l], I18N[l], l == 'ko'
    n = NUM['guide']

    def m(v):
        return f'<span class="nw">{w(v)}원</span>' if ko else f'₩{w(v)}'

    def x(k):
        r = re.sub(r'\{m:(\w+)\}', lambda a: m(n[a.group(1)]) if k[2:] not in ('t', 'd') else m(n[a.group(1)]).replace('<span class="nw">', '').replace('</span>', ''), g[k])
        assert '{' not in r, r
        return r

    def cells(k):
        return x(k).split('::')

    def table(head, rows, strong=False):
        h = '<thead><tr>' + ''.join(f'<th>{c}</th>' for c in head) + '</tr></thead>' if head else ''
        b = ''.join(('<tr class="strong">' if strong and i == len(rows) - 1 else '<tr>') + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for i, r in enumerate(rows))
        return f'<div class="tablewrap"><table>{h}<tbody>{b}</tbody></table></div>'

    def ul(*ks):
        return '<ul>' + ''.join(f'<li>{x(k)}</li>' for k in ks) + '</ul>'

    def p(k):
        return f'<p>{x(k)}</p>'

    def h(k, tag='h2'):
        return f'<{tag}>{x(k)}</{tag}>'

    def lab(k):  # 계산기와 같은 항목 이름 + 명세서에서 찾을 한국어
        a, b = t[k], I18N['ko'][k]
        return esc(a) if ko else f'{esc(a)} ({b})'

    ded = ('pension', 'health', 'care', 'emp', 'itax', 'ltax')
    share = {**WG_RATES, 'care': f'{esc(t["health"])} × {WG_RATES["care"]}', 'itax': x('p.s5'), 'ltax': f'{esc(t["itax"])} × {WG_RATES["ltax"]}'}
    pay_ko = ('기본급', '주휴수당', '연장근로수당', '야간근로수당', '휴일근로수당', '식대', '상여금')
    c2 = cells('p.c2')
    s = HOME_SAMPLE_FW
    lede = '<p class="lede">{}</p>'
    payslip = '\n'.join([
        lede.format(x('p.l')),
        h('p.h1'), table(cells('p.c'), [[f'<b>{k}</b>', *cells(f'p.r{i}')] for i, k in enumerate(pay_ko, 1)]),
        h('p.h2'), table([c2[0], c2[2]] if ko else c2, [[f'<b>{I18N["ko"][k]}</b>'] + ([] if ko else [esc(t[k])]) + [share[k]] for k in ded]), p('p.n'),
        h('p.h3'), p('p.e'), table(None, [[lab('grossM'), m(s['monthly'])]] + [[lab(k), '− ' + m(s[k])] for k in ded] + [[esc(t['netEst']) + ('' if ko else ' (실수령액)'), m(s['net'])]], True), p('p.en'),
        h('p.h4'), ul('p.k1', 'p.k2', 'p.k3', 'p.k4'),
        h('p.h5'), *[h(f'p.q{i}', 'h3') + p(f'p.a{i}') for i in (1, 2, 3)],
        p('help'), cta(l, 'salary', '#pm=h&hr=10700&wk=40&free=0')])
    name = [cells(f'o.r{i}') for i in (1, 2, 3, 4)]
    mul = ('1.5배', '+0.5배', '1.5배', '2배') if ko else ('1.5×', '+0.5×', '1.5×', '2×')
    kr = ('연장근로', '야간근로', '휴일근로', '휴일근로')
    nm = [a[0] if ko else f'{a[0]} ({b})' for a, b in zip(name, kr)]
    overtime = '\n'.join([
        lede.format(x('o.l')),
        table(cells('o.c'), [[f'<b>{nm[i]}</b>', name[i][1], mul[i], ('+' if i == 1 else '') + m(n[k])] for i, k in enumerate(('x15', 'x05', 'x15', 'x2'))]), p('o.m'),
        h('o.h2'), p('o.e'), table(None, [[x('o.b'), m(n['base'])], [nm[0], '+ ' + m(n['ot'])], [nm[1], '+ ' + m(n['nt'])], [nm[2], '+ ' + m(n['hd'])], [lab('grossM'), m(n['gross'])], [esc(t['netEst']) + ('' if ko else ' (실수령액)'), m(n['net'])]], True), p('o.en'),
        h('o.h3'), ul('o.k1', 'o.k2', 'o.k3'), h('o.h4'), ul('o.k4', 'o.k5', 'o.k6'),
        p('help'), cta(l, 'salary', '#pm=h&open=ot')])
    base_meta = {'date': WG_DATE, 'updated': WG_DATE}
    first = {'date': '2026-10-18', 'updated': WG_DATE} if l == 'en' else base_meta  # 영어판 2편은 10월에 처음 게시
    out = [{'slug': 'korean-payslip', 'title': x('p.t'), 'desc': x('p.d'), 'tool': 'salary', 'order': 1.1, 'body': payslip, **first},
           {'slug': 'overtime-pay', 'title': x('o.t'), 'desc': x('o.d'), 'tool': 'salary', 'order': 1.2, 'body': overtime, **base_meta}]
    if not ko:  # 한국어는 퇴직금·연차 글이 따로 있음
        body = '\n'.join([
            lede.format(x('s.l')),
            h('s.h1'), p('s.w'), ul('s.w1', 's.w2'), f'<div class="callout"><b>{esc(t["svFormula"])}</b></div>', p('s.av'),
            h('s.hx', 'h3'), p('s.e'), h('s.h2', 'h3'), ul('s.k1', 's.k2', 's.k3', 's.k4', 's.k5'), cta(l, 'severance'),
            h('s.h3'), table(cells('s.c'), [cells(f's.r{i}') for i in (1, 2, 3, 4)]), p('s.n'), h('s.h4', 'h3'), p('s.u'), p('s.half'),
            p('help'), cta(l, 'leave')])
        out.append({'slug': 'severance-and-leave', 'title': x('s.t'), 'desc': x('s.d'), 'tool': 'severance', 'tools': ['leave'], 'order': 1.3, 'body': body, **first})
        for a in out:  # 본문 속 한국어 낱말은 줄 중간에서 끊기지 않게, 화면 읽기 프로그램도 한국어로 읽게
            a['body'] = ''.join(q if q.startswith('<') else re.sub(r'[가-힣0-9]*[가-힣]+', lambda z: f'<span class="nw" lang="ko">{z.group(0)}</span>', q) for q in re.split(r'(<[^>]+>)', a['body']))
    return out


for l in LANGS:
    GUIDE[l] = sorted(GUIDE[l] + worker_guides(l), key=lambda g: g.get('order', 99))
GUIDE_LANGS = {}  # 글 주소(slug) → 그 글이 있는 언어들
for l in LANGS:
    for g in GUIDE[l]:
        GUIDE_LANGS.setdefault(g['slug'], []).append(l)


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

    # 계산기 페이지에서는 알약 탭 줄을 없앰 (상단 메뉴로 통합)
    body, n = re.subn(r'\s*<div class="tabs" role="tablist">.*?</div>', '', body, count=1, flags=re.S)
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
            sec = sec.replace(f' aria-labelledby="tab-{k}"', f' aria-label="{esc(t[TOOL_TAB[k]])}"', 1)  # 탭 줄이 없으니 이름을 직접 붙임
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
            if l == 'ko' and tool in BLOG:  # 결과 영수증(공유 버튼 상자) 바로 다음
                end = sec.index('\n    </div>', sec.index(f'data-share="{tool}"')) + len('\n    </div>')
                sec = sec[:end] + '\n    ' + blog_links(tool) + sec[end:]
            assert '<h1 data-t=' in sec
        out += [sec, fill(rest)]
    assert seen == set(TOOLS)
    return ''.join(out)


for l in LANGS:
    t = I18N[l]
    for tool in TOOLS:
        path = base(l) + tool + '/'
        alts = {x: base(x) + tool + '/' for x in LANGS}
        body = prerender(l, tool, calc_body)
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
{site_header(l, alts, current=tool)}
{body}
{site_js(l, alts)}
</body>
</html>
'''
        write(path, page)
        SITEMAP.append((path, alts))

# ---------- 1-1. 연말정산 계산기 / year-end tax (한국어 전용) ----------
def ye_body():
    def won(m):
        k, lab, hint, *v = m.group(1).split('|')
        return (f'<div class="field"><label for="y-{k}">{esc(lab)}</label><div class="inbox"><input id="y-{k}" inputmode="numeric" value="{v[0] if v else ""}" placeholder="0"><span>원</span></div>'
                f'<div class="hint"><span class="kr{" sep" if hint else ""}" id="y-{k}-k"></span>{esc(hint)}</div></div>')

    def cnt(m):
        k, lab, v, unit, hint = m.group(1).split('|')
        return (f'<div class="field"><label for="y-{k}">{esc(lab)}</label><div class="inbox"><input id="y-{k}" inputmode="numeric" value="{v}"><span>{esc(unit)}</span></div>'
                f'<div class="hint">{esc(hint)}</div></div>')
    wh = re.search(r'^window\.WH_TABLE=.*$', calc, re.M).group(0)
    fl = re.search(r'^const fl10=.*$', calc, re.M).group(0)
    b = re.sub(r'\{\{won:([^}]*)\}\}', won, YE_BODY)
    b = re.sub(r'\{\{cnt:([^}]*)\}\}', cnt, b).replace('{{checked}}', YE_META['checked']).replace('{{BLOG}}', blog_links('yearend'))
    b = b.replace('/*{{ENGINE}}*/', '\n'.join([wh, fl, js_fn('whBase'), js_fn('withholding')]))
    assert '{{' not in b
    return b


YE_CSS = """<style>
.ye{display:flex;flex-direction:column;gap:16px;word-break:keep-all}
.ye .card h1{font:400 26px/1.3 var(--f-display);letter-spacing:0}
.ye summary{cursor:pointer;font-weight:600;display:flex;justify-content:space-between;align-items:center;gap:8px;list-style:none}
.ye summary::-webkit-details-marker{display:none}
.ye .ot>summary::after{content:'+';font:400 20px/1 var(--f-body);color:var(--muted)}.ye .ot[open]>summary::after{content:'−'}
.ye .ot .sum{margin-left:auto;font:500 13px var(--f-body);color:var(--accent);text-align:right}
.ye summary:focus-visible,.ye-bar:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.ye .card>.ot+.ot{margin-top:-8px}
.ye .kr.sep:not(:empty)::after{content:' · '}
.ye .ck{display:flex;gap:10px;align-items:flex-start;font-size:14px;cursor:pointer}.ye .ck input{width:20px;height:20px;margin:1px 0 0;flex:0 0 auto;accent-color:var(--accent)}
.ye .inbox select{padding:14px 0;width:100%;text-overflow:ellipsis}
.ye .row{align-items:start}
.ye #y-ratio{grid-template-columns:repeat(3,1fr)}
.ye input::placeholder{font:400 14px var(--f-body);color:var(--muted);opacity:.75}
.ye .neg .big{color:var(--interest)}
.ye #y-result{scroll-margin-top:12px}
.ye-bar{position:sticky;bottom:max(10px,env(safe-area-inset-bottom,0px));display:flex;justify-content:space-between;align-items:baseline;gap:12px;padding:12px 18px;border:1px solid var(--accent);border-radius:12px;background:var(--surface);color:var(--ink);text-decoration:none;box-shadow:0 6px 20px rgba(15,32,27,.16);font-size:14px;z-index:20}
.ye-bar b{font-size:20px;font-weight:600;color:var(--accent)}.ye-bar.neg{border-color:var(--interest)}.ye-bar.neg b{color:var(--interest)}
.ye-bar.off{visibility:hidden}
</style>
"""
YE_CARD = f'<a class="tool" href="/yearend/"><h3>{esc(YE_META["h1"])}</h3><p>2026년 귀속 예상 환급액이나 더 낼 세금을 미리 확인합니다.</p></a>'
write('/yearend/', page_shell('ko', YE_META['title'], YE_META['desc'], '/yearend/', {'ko': '/yearend/'}, {x: '/yearend/' if x == 'ko' else base(x) for x in LANGS},
                              ye_body(), 'yearend').replace('</head>', YE_CSS + '</head>', 1))
SITEMAP.append(('/yearend/', {'ko': '/yearend/'}))

# ---------- 2. 언어별 홈 / hub per language ----------
def money(l, n):
    """calc.html의 M()과 같은 표기: ko는 3,571,587원, 그 외는 ₩3,571,587"""
    v = f'{int(n):,}'
    return v + '원' if l == 'ko' else '₩' + v


def home_sample(l):
    return HOME_SAMPLE if l == 'ko' else HOME_SAMPLE_FW


RECEIPT_ROWS = [('grossM', 'monthly', ''), ('pension', 'pension', '−'), ('health', 'health', '−'), ('care', 'care', '−'),
                ('emp', 'emp', '−'), ('itax', 'itax', '−'), ('ltax', 'ltax', '−'), ('dedTotal', 'ded', '')]


def home_receipt(l):
    """홈 첫 화면 영수증: 연봉 실수령 계산기와 같은 문구·같은 계산 결과"""
    t, s = I18N[l], home_sample(l)
    big = f'{s["net"]:,}<small>원</small>' if l == 'ko' else f'<small style="margin:0 2px 0 0">₩</small>{s["net"]:,}'
    lines = ''
    for lab, k, sign in RECEIPT_ROWS:
        c = ' class="strong"' if k == 'ded' else ''
        lines += f'<li{c}><span>{esc(t[lab])}</span><span data-hk="{k}" data-sg="{sign}">{sign}{money(l, s[k])}</span></li>'
    return f'''<div class="receipt">
<div class="rhead"><span>{esc(t["payslip"])}</span><span>{esc(t["rateTag"])}</span></div>
<div><div class="lbl">{esc(t["netEst"])}</div><div class="big" id="h-big">{big}</div></div>
<hr class="dash">
<ul class="lines">{lines}</ul>
<hr class="dash">
<p class="note" id="h-note">{esc(t["homeEx"])}</p>
</div>'''


def home_preset_data(l):
    """명세서 빠른 예시 3개: 버튼 글자·설명·계산기 링크·빌드 때 netPay로 계산한 숫자"""
    t = I18N[l]
    out = []
    for key, (args, note_key) in zip(('presetMin', 'preset3k', 'preset5k'), home_presets(l)):
        r = NUM['presets'][PRESET_ARGS.index(args)]
        if args[0] == HOME_SAMPLE_FW['args'][0]:  # 최저임금 시급 → 월급
            h = f'pm=h&hr=10700&wk=40&free={args[1]}&fam=1&kid=0&sev=0&wh=100'
        else:
            h = f'pay={args[0]}&free={args[1]}&fam=1&kid=0&sev=0&wh=100'
        out.append({'label': t[key], 'note': t[note_key], 'href': f'{base(l)}salary/#{h}', 'v': r})
    return out


def home_presets_html(l):
    t = I18N[l]
    default = 2 if l == 'ko' else 0
    btns = ''.join(f'<button type="button" class="preset" data-hp="{i}" aria-pressed="{"true" if i == default else "false"}">{esc(d["label"])}</button>'
                   for i, d in enumerate(home_preset_data(l)))
    return f'<div class="presets" id="h-presets" role="group" aria-label="{esc(t["homeEx"].split(" · ")[0])}">{btns}</div>'


def home_preset_js(l):
    info = json.dumps({'ko': l == 'ko', 'd': home_preset_data(l)}, ensure_ascii=False).replace('</', '<\\/')
    return f'''<script>(function(){{
var H={info},P=document.getElementById('h-presets');if(!P)return;
var big=document.getElementById('h-big'),note=document.getElementById('h-note'),tr=document.getElementById('h-try');
var f=function(n){{return H.ko?n.toLocaleString('en-US')+'원':'₩'+n.toLocaleString('en-US')}};
var b=function(n){{return H.ko?n.toLocaleString('en-US')+'<small>원</small>':'<small style="margin:0 2px 0 0">₩</small>'+n.toLocaleString('en-US')}};
function show(i){{var p=H.d[i];if(!p)return;
 P.querySelectorAll('[data-hp]').forEach(function(x){{x.setAttribute('aria-pressed',+x.dataset.hp===i?'true':'false')}});
 big.innerHTML=b(p.v.net);note.textContent=p.note;
 document.querySelectorAll('[data-hk]').forEach(function(x){{x.textContent=(x.dataset.sg||'')+f(p.v[x.dataset.hk])}});
 if(tr)tr.href=p.href;
}}
P.addEventListener('click',function(e){{var x=e.target.closest('[data-hp]');if(x)show(+x.dataset.hp)}});
}})();</script>'''


for l in LANGS:
    t = I18N[l]
    a = home_sample(l)['args']
    amt = 'pay=' + str(a[0]) if l == 'ko' else 'pm=h&hr=10700&wk=40'
    try_url = f'{base(l)}salary/#{amt}&free={a[1]}&fam={a[2]}&kid={a[3]}&sev={a[4]}&wh={a[5]}'
    def cards(xs, extra=''):
        return '<div class="tools">' + extra + ''.join(f'<a class="tool" href="{base(l)}{x}/"><h3>{esc(t[TOOL_H[x]])}</h3><p>{esc(t[TOOL_LEDE[x]])}</p></a>' for x in xs) + '</div>'
    tools = (f'<section class="hsec"><h2 class="sec-h">{esc(t["homeWork"])}</h2>{cards(WORK_TOOLS, YE_CARD if l == 'ko' else '')}</section>\n'
             f'<section class="hsec"><h2 class="sec-h">{esc(t["homeMoney"])}</h2>{cards([x for x in TOOLS if x not in WORK_TOOLS])}</section>')
    gs = GUIDE[l]
    gsec = f'<section class="hsec"><h2 class="sec-h">{esc(ch(l, GUIDES))}</h2>{glist(l, gs)}</section>' if gs else ''
    main = f'''<div class="home">
{lang_band(l) if l == 'ko' else ''}
<section class="hero">
<div class="hero-t"><span class="hero-badge">{esc(t["heroBadge"])}</span><h1>{esc(t["homeH"])}</h1><p class="lede">{esc(t["homeLede"])}</p><div class="hero-b"><a class="btn" href="{base(l)}salary/#pm=h&amp;open=ot">{esc(t["homeOt"])}</a><a class="btn ghost" id="h-try" href="{esc(try_url)}">{esc(t["homeTry"])}</a></div></div>
<div class="hero-r">{home_presets_html(l)}{home_receipt(l)}</div>
</section>
{tools}
{gsec}
{lang_band(l) if l != 'ko' else ''}
</div>{home_preset_js(l)}'''
    alts = {x: base(x) for x in LANGS}
    write(base(l), page_shell(l, t['metaTitle'], t['metaDesc'], base(l), alts, alts, main))
    SITEMAP.append((base(l), alts))

# ---------- 3. 가이드 / guides ----------
for l in LANGS:
    gs = GUIDE[l]
    targets = {x: base(x) + 'guide/' for x in LANGS}
    alts = targets
    main = f'<div class="crumb"><a href="{base(l)}">{esc(ch(l, HOME))}</a> › {esc(ch(l, GUIDES))}</div><h1>{esc(ch(l, ALLG))}</h1>{glist(l, gs)}'
    write(base(l) + 'guide/', page_shell(l, f'{ch(l, ALLG)} | EasyCalc', I18N[l]['metaDesc'], base(l) + 'guide/', alts, targets, main, 'guide'))
    SITEMAP.append((base(l) + 'guide/', alts))
    for g in gs:
        path = f'{base(l)}guide/{g["slug"]}/'
        body = re.sub(r'\{\{tool:(\w+)\}\}', lambda m: cta(l, m.group(1)), g['body'])
        rel = [x for x in gs if x['slug'] != g['slug'] and x.get('tool') == g.get('tool')][:3]
        if len(rel) < 2:
            rel = (rel + [x for x in gs if x['slug'] != g['slug'] and x not in rel])[:3]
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
        galts = {x: f'{base(x)}guide/{g["slug"]}/' for x in GUIDE_LANGS[g['slug']]}
        targets = {x: galts.get(x, base(x) + 'guide/') for x in LANGS}
        if g['slug'] == 'severance-and-leave':
            targets['ko'] = '/guide/severance-pay/'
        write(path, page_shell(l, f'{g["title"]} | EasyCalc', g['desc'], path, galts, targets, main, 'guide',
                               f'<script type="application/ld+json">{ld}</script>\n'))
        SITEMAP.append((path, galts))

# ---------- 4. 소개·문의·개인정보 / static pages ----------
for slug in ['about', 'contact', 'privacy']:
    alts = {x: base(x) + slug + '/' for x in LANGS if slug in PAGES[x]}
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
    if l == 'ko':
        links += f'<a href="/yearend/"><b>{esc(YE_META["h1"])}</b></a>'
    return (f'<section class="page" data-nf="{l}" lang="{HREFLANG.get(l, l)}"{"" if l == "ko" else " hidden"}><h1>{esc(NF[l][0])}</h1><p>{esc(NF[l][1])}</p>'
            f'<div><a class="btn" href="{base(l)}">{esc(ch(l, HOME))}</a></div><nav class="glist" aria-label="EasyCalc">{links}</nav></section>')


# 주소의 언어 폴더(/vi/… 등)를 보고 그 언어 안내만 보여 줌
nf_js = """<script>(function(){var l=location.pathname.split('/')[1],s=document.querySelector('[data-nf="'+l+'"]');if(!s||l==='ko')return;
document.querySelector('[data-nf="ko"]').hidden=true;s.hidden=false;document.documentElement.lang=s.lang;document.title=s.querySelector('h1').textContent+' | EasyCalc';
document.querySelector('.brand').href='/'+l+'/';var o=document.querySelector('.langsel option[lang="'+l+'"]');if(o)o.selected=true;
var F=__FOOT__[l];document.addEventListener('DOMContentLoaded',function(){document.querySelectorAll('.footlinks a').forEach(function(a,i){a.href='/'+l+a.getAttribute('href');a.textContent=F[i]})})})()</script>""".replace('__FOOT__', json.dumps({l: [ch(l, i) for i in (ABOUT, CONTACT, PRIVACY)] for l in LANGS}, ensure_ascii=False))
nf = page_shell('ko', f'{NF["ko"][0]} | EasyCalc', NF['ko'][1], '/404.html', {}, {x: base(x) for x in LANGS},
                ''.join(nf_section(l) for l in LANGS) + nf_js)
for a, b in ((f'<link rel="canonical" href="{SITE}/404.html">', '<meta name="robots" content="noindex">'), (site_js('ko', {x: base(x) for x in LANGS}), ''),
             ('</style>\n</head>', '[data-nf]{display:flex;flex-direction:column;gap:16px}[data-nf] h1,[data-nf] p{margin:0}[data-nf] .btn{display:inline-block;text-decoration:none}</style>\n</head>')):
    assert nf.count(a) == 1, a
    nf = nf.replace(a, b)
nf, n = re.subn(r'\s*<button type="button" class="navbtn".*?</nav>', '', nf, count=1, flags=re.S)  # 메뉴는 본문 목록으로 대신함
assert n == 1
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
